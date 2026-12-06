"""Use Neo4j graph paths and indexed evidence in the existing QA contract."""

import json
import logging
import os
from functools import lru_cache
from time import perf_counter
from urllib.parse import urlsplit

from neo4j.exceptions import DriverError, Neo4jError

from slm_graphrag.corpus.build import checksum
from slm_graphrag.retrieval.embedding import DEFAULT_MODEL_DIR, E5Embedder
from slm_graphrag.retrieval.neo4j_store import TEAM_PATTERN, TIMELINE_PATTERN, Neo4jEvidenceStore, connect, database_name

from .evidence import CorpusUnavailable, EvidenceGraph, load_evidence_graph
from .llm import LLMError, OpenAICompatibleClient


logger = logging.getLogger(__name__)


def select_grounded_claims(client, question, response):
    by_id = {claim["id"]: claim for claim in response["claims"]}
    context = {key: response[key] for key in ("scope", "entities", "nodes", "edges", "paths", "claims", "sources")}
    schema = {
        "type": "object", "additionalProperties": False, "required": ["claim_ids"],
        "properties": {
            "claim_ids": {
                "type": "array", "minItems": len(by_id), "maxItems": len(by_id),
                "items": {"type": "string", "enum": list(by_id)},
            },
        },
    }
    raw = client.complete(
        [
            {
                "role": "system",
                "content": (
                    "Chọn thứ tự các claim đã có trích dẫn để trả lời câu hỏi. "
                    "Trả mọi ID claim trong dữ liệu đầu vào đúng một lần. "
                    "Không thêm bất kỳ nhận định hay ID mới. Chỉ xuất JSON."
                ),
            },
            {
                "role": "user",
                "content": json.dumps({"question": question, **context}, ensure_ascii=False),
            },
        ],
        response_format={"type": "json_schema", "json_schema": {"name": "grounded_answer", "schema": schema, "strict": True}},
        max_tokens=160,
    )
    selected = json.loads(raw)
    ids = selected.get("claim_ids") if isinstance(selected, dict) else None
    if (
        not isinstance(ids, list) or not all(isinstance(item, str) for item in ids)
        or len(ids) != len(by_id) or set(ids) != set(by_id)
    ):
        raise ValueError("SLM selected an invalid set of claim IDs")
    indices = {row["id"]: index for index, row in enumerate(response["sources"], 1)}
    statements = [
        by_id[identifier]["text"] + " [" + ", ".join(str(indices[s]) for s in by_id[identifier]["source_ids"]) + "]"
        for identifier in ids
    ]
    return "Trong phạm vi nguồn đã đối chiếu, " + " ".join(statements)


class IndexedEvidenceGraph(EvidenceGraph):
    def __init__(self, corpus_id, nodes, store, embedder, generator):
        super().__init__(corpus_id, nodes, ())
        self.store = store
        self.embedder = embedder
        self.generator = generator

    def pairs(self, left, right, year, question=None, limit=21):
        ranks = self.rank(question, left, right)
        return self.store.pairs(left, right, year, ranks, limit)

    def rank(self, question, *anchors):
        names = [self.nodes[identifier]["Label"] for identifier in anchors if identifier]
        try:
            vector = self.embedder.encode("query: " + (question or " ".join(names)))
            ranks, _, _ = self.store.hybrid(vector, names)
            return ranks
        except (DriverError, Neo4jError, OSError, ValueError, RuntimeError) as error:
            raise CorpusUnavailable("Neo4j or E5 retrieval could not run") from error

    def timeline_paths(self, person, club, roles, year, question, limit):
        ranks = self.rank(question, person, club)
        return self.store.proven_paths(TIMELINE_PATTERN, year, ranks, limit, person=person, club=club, roles=list(roles))

    def team_paths(self, club, year, question, limit):
        ranks = self.rank(question, club)
        return self.store.proven_paths(TEAM_PATTERN, year, ranks, limit, club=club)

    def answer(self, question, request_id):
        start = perf_counter()
        try:
            response = super().answer(question, request_id)
        except (DriverError, Neo4jError) as error:
            raise CorpusUnavailable("Neo4j could not return the grounded graph path") from error
        if response["status"] == "answered":
            began = perf_counter()
            try:
                response["answer"] = select_grounded_claims(self.generator, question.question, response)
            except (LLMError, ValueError, KeyError):
                logger.warning("SLM answer fallback for request %s", request_id)
                response["warnings"].append("Bản diễn đạt được dựng trực tiếp từ đường đi đã kiểm tra vì SLM không khả dụng hoặc trả ID sai.")
            response["timings"]["generate_ms"] = round((perf_counter() - began) * 1000, 3)
        response["timings"]["total_ms"] = round((perf_counter() - start) * 1000, 3)
        return response


@lru_cache(maxsize=2)
def load_neo4j_graph(corpus):
    local = load_evidence_graph(corpus)
    driver = connect()
    try:
        store = Neo4jEvidenceStore(driver, database_name(), local.corpus_id)
        store.check(checksum(corpus / "manifest.json"))
        embedder = E5Embedder(os.getenv("GRAPHRAG_E5_DIR", str(DEFAULT_MODEL_DIR)))
        endpoint = os.getenv("GRAPHRAG_LLM_BASE_URL", "http://127.0.0.1:11434/v1")
        url = urlsplit(endpoint)
        if url.scheme != "http" or url.hostname not in {"localhost", "127.0.0.1", "::1"} or url.username:
            raise ValueError("GRAPHRAG_LLM_BASE_URL must use an HTTP loopback address")
        generator = OpenAICompatibleClient(
            base_url=endpoint, api_key=os.getenv("GRAPHRAG_LLM_API_KEY", "ollama"),
            model=os.getenv("GRAPHRAG_LLM_MODEL", "qwen2.5:7b"),
        )
        return IndexedEvidenceGraph(local.corpus_id, local.nodes, store, embedder, generator)
    except (DriverError, Neo4jError, OSError, ValueError, RuntimeError) as error:
        driver.close()
        raise CorpusUnavailable("Neo4j GraphRAG or its local model assets are unavailable") from error
