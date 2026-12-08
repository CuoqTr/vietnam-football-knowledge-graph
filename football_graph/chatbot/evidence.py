"""Two-club queries backed by the exact Infobox fields verified in phase 2."""

import csv
import hashlib
import json
import os
import re
import unicodedata
from collections import defaultdict
from functools import lru_cache
from itertools import islice, product
from pathlib import Path
from time import perf_counter
from typing import Literal
from urllib.parse import unquote, urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .graph import DATASET, normalize_entity_name
from .temporal import match_three_hop, match_timeline, timeline_statement, year_span


ROOT = Path(__file__).resolve().parents[2]
BASELINE = ROOT / "football_graph" / "cleaned_2026_11_09"
BASELINE_MANIFEST = ROOT / "evaluation" / "phase1" / "baseline_manifest.json"
DEFAULT_CORPUS = ROOT / "runtime" / "phase2" / "vnfootball_rag_v1"
PHASE5_CORPUS = ROOT / "runtime" / "phase5" / "vnfootball_rag_v1_phase5"
FULL_CORPUS = PHASE5_CORPUS.with_name("vnfootball_rag_v1_full")
INFOBOX_ROLES = {
    "PLAYED_FOR": ("years", "clubs", "Club"),
    "HEAD_COACH_OF": ("manageryears", "managerclubs", "Club"),
    "NATIONAL_TEAM_AFFILIATION": ("nationalyears", "nationalteam", "NationalTeam"),
}
TWO_CLUB_QUESTION = re.compile(
    r"(?:ai|(?:những )?cầu thủ nào)\s+(?:(?:đã từng|đã|từng)\s+)?"
    r"(?:thi đấu|chơi bóng|chơi)\s+cho\s+(?:cả\s+)?(?P<first>.+?)\s+"
    r"(?:và|lẫn)\s+(?P<second>.+?)(?:\s+năm\s+(?P<year>[1-9][0-9]{3}))?\s*[?.!]*",
    re.IGNORECASE,
)


class EvidenceQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=1, max_length=1000, pattern=r"\S")
    max_hops: int = Field(default=3, ge=1, le=3, strict=True)
    top_k: int = Field(default=8, ge=1, le=20, strict=True)
    evidence_policy: Literal["source_supported"] = "source_supported"
    year: int | None = Field(default=None, ge=1000, le=9999, strict=True)

    @field_validator("max_hops", "top_k", "year", mode="before")
    @classmethod
    def normalize_json_integer(cls, value):
        # JSON Schema accepts a number with no fractional part as an integer.
        return int(value) if isinstance(value, float) and value.is_integer() else value


class CorpusUnavailable(RuntimeError):
    pass


def match_two_club_question(question):
    return TWO_CLUB_QUESTION.fullmatch(unicodedata.normalize("NFC", question.strip()))


def sha256(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def json_lines(path):
    with path.open(encoding="utf-8") as file:
        yield from (json.loads(line) for line in file)


def csv_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return {row["Id"]: row for row in csv.DictReader(file)}


def exact_sources(corpus, documents, chunks, edges):
    for link in json_lines(corpus / "pilot_evidence.jsonl"):
        edge = edges[link["edge_id"]]
        document = documents[link["document_id"]]
        chunk = chunks[link["chunk_id"]]
        revision = document["revision_id"]
        language = document["language"]
        url = f"https://{language}.wikipedia.org/w/index.php?oldid={revision}"
        if (
            link["status"] != "pilot_infobox_fields_matched"
            or edge["relation"] not in INFOBOX_ROLES
            or edge["evidence_status"] != "infobox_source_supported"
            or edge["Type"] != "Directed"
            or chunk["kind"] != "infobox"
            or chunk["document_id"] != document["id"]
            or language not in {"en", "vi"}
            or not (url == link["source_url"] == chunk["source_url"] == edge["evidence_url"])
            or not (revision == link["revision_id"] == chunk["revision_id"])
        ):
            raise ValueError(f"Invalid evidence link for {edge['Id']}")
        yield edge, {
            "id": chunk["id"], "document_id": document["id"], "chunk_id": chunk["id"],
            "title": document["title"], "language": language, "revision_id": revision,
            "section": chunk["section"], "kind": "infobox", "url": url,
            "text": "\n".join(field["raw_quote"] for field in chunk["fields"]),
        }


class EvidenceGraph:
    def __init__(self, corpus_id, nodes, verified):
        self.corpus_id = corpus_id
        self.nodes = nodes
        self.clubs = defaultdict(set)
        self.people = defaultdict(set)
        self.verified = tuple(verified)
        self.by_club = defaultdict(lambda: defaultdict(list))
        self.by_subject = defaultdict(list)
        self.by_target = defaultdict(list)
        for node_id, row in nodes.items():
            if row["entity_type"] == "Club":
                article_name = unquote(urlsplit(row["Wikipedia_URL"]).path).removeprefix("/wiki/")
                for alias in (row["Label"], article_name.replace("_", " ")):
                    if normalized := normalize_entity_name(alias):
                        self.clubs[normalized].add(node_id)
            elif row["entity_type"] == "Person":
                self.people[normalize_entity_name(row["Label"])].add(node_id)
        for edge, source in self.verified:
            subject, club = edge["Source"], edge["Target"]
            role = "has_coach_role" if edge["relation"] == "HEAD_COACH_OF" else "has_player_role"
            if nodes[subject][role] != "true" or nodes[club]["entity_type"] != INFOBOX_ROLES[edge["relation"]][2]:
                raise ValueError(f"Unexpected endpoint types for {edge['Id']}")
            self.by_subject[subject].append((edge, source))
            self.by_target[club].append((edge, source))
            if edge["relation"] == "PLAYED_FOR":
                self.by_club[club][subject].append((edge, source))

    def resolve_club(self, mention):
        return self.resolve(mention, "Club")

    def resolve(self, mention, entity_type):
        names = self.clubs if entity_type == "Club" else self.people
        ids = sorted(names.get(normalize_entity_name(mention), ()))
        candidates = [
            {
                "id": node_id, "name": self.nodes[node_id]["Label"], "entity_type": entity_type,
                "context": unquote(urlsplit(self.nodes[node_id]["Wikipedia_URL"]).path)
                .removeprefix("/wiki/").replace("_", " ") or node_id,
            }
            for node_id in ids if len(ids) > 1
        ]
        return {
            "mention": mention, "entity_type": entity_type, "id": ids[0] if len(ids) == 1 else None,
            "status": "resolved" if len(ids) == 1 else "ambiguous" if ids else "unresolved",
            "candidates": candidates,
        }

    def pairs(self, left, right, year, question=None, limit=21):
        clubs_left, clubs_right = self.by_club.get(left, {}), self.by_club.get(right, {})
        for player_id in sorted(clubs_left.keys() & clubs_right.keys()):
            for first, second in product(clubs_left[player_id], clubs_right[player_id]):
                if all(self.matches_year(edge, year) for edge, _ in (first, second)):
                    yield first, second

    def node(self, node_id):
        row = self.nodes[node_id]
        labels = ["VNFootballClean", row["entity_type"]]
        labels.extend(
            label for key, label in (("has_player_role", "Player"), ("has_coach_role", "Coach"))
            if row[key] == "true"
        )
        return {
            "id": node_id, "dataset": DATASET, "name": row["Label"],
            "entity_type": row["entity_type"], "labels": labels,
        }

    @staticmethod
    def matches_year(edge, year):
        return year is None or (
            edge["start_time"].isdigit() and edge["end_time"].isdigit()
            and int(edge["start_time"]) <= year <= int(edge["end_time"])
        )

    def timeline_paths(self, person, club, roles, year, question, limit):
        records = self.by_subject[person] if person else self.by_target[club]
        for edge, source in records:
            if (club is None or edge["Target"] == club) and edge["relation"] in roles and self.matches_year(edge, year):
                yield ((edge, source),)

    def team_paths(self, club, year, question, limit):
        for players in self.by_club[club].values():
            for playing in players:
                first = playing[0]["Source"]
                for member in self.by_subject[first]:
                    if member[0]["relation"] != "NATIONAL_TEAM_AFFILIATION":
                        continue
                    for other in self.by_target[member[0]["Target"]]:
                        path = (playing, member, other)
                        if (
                            other[0]["relation"] == member[0]["relation"] and other[0]["Source"] != first
                            and all(self.matches_year(edge, year) for edge, _ in path)
                        ):
                            yield path

    def answer(self, question, request_id):
        began = perf_counter()
        scope = {
            "dataset": DATASET, "corpus_id": self.corpus_id, "max_hops": question.max_hops,
            "top_k": question.top_k, "year": question.year, "evidence_policy": question.evidence_policy,
            "completeness": "unknown", "truncated": False,
        }
        response = {
            "schema_version": "1.0", "request_id": request_id, "status": "insufficient_evidence",
            "answer": "Hãy hỏi về thời gian ở CLB, hai CLB một cầu thủ từng thi đấu, hoặc cầu thủ cùng cấp đội tuyển.",
            "entities": [], "nodes": [], "edges": [], "paths": [], "sources": [], "claims": [],
            "scope": scope, "warnings": [],
            "timings": {"total_ms": 0, "resolve_ms": None, "retrieve_ms": None, "generate_ms": None},
        }
        if match := match_two_club_question(question.question):
            self.answer_two_clubs(response, question, match)
        elif match := match_three_hop(question.question):
            self.answer_team_path(response, question, match)
        elif timeline := match_timeline(question.question, question.year):
            self.answer_timeline(response, question, timeline)
        response["timings"]["total_ms"] = round((perf_counter() - began) * 1000, 3)
        return response

    def resolve_path(self, response, mentions, year):
        began = perf_counter()
        entities = [self.resolve(mention, kind) for mention, kind in mentions if mention]
        response["entities"] = entities
        response["scope"]["year"] = year
        response["timings"]["resolve_ms"] = round((perf_counter() - began) * 1000, 3)
        if any(not item["id"] for item in entities):
            response["status"] = "needs_clarification"
            response["answer"] = "Hãy ghi rõ tên cầu thủ, HLV hoặc CLB cần tra cứu."
            return None
        return {item["entity_type"]: item["id"] for item in entities}

    def answer_timeline(self, response, question, timeline):
        if timeline.conflicting_years:
            response["answer"] = "Hai điều kiện năm khác nhau. Hãy gửi lại với một năm duy nhất."
            return
        ids = self.resolve_path(response, [(timeline.person, "Person"), (timeline.club, "Club")], timeline.year)
        if ids is not None:
            self.answer_paths(response, question, (False,), self.timeline_paths,
                              ids.get("Person"), ids.get("Club"), timeline.roles, timeline.year)

    def answer_team_path(self, response, question, match):
        year = int(match["year"]) if match["year"] else question.year
        if question.year and year != question.year:
            response["answer"] = "Hai điều kiện năm khác nhau. Hãy gửi lại với một năm duy nhất."
            return
        ids = self.resolve_path(response, [(match["club"], "Club")], year)
        if ids is not None:
            self.answer_paths(response, question, (True, False, True), self.team_paths, ids["Club"], year)

    def answer_paths(self, response, question, reversed_steps, retrieve, *args):
        if question.max_hops < len(reversed_steps):
            response["answer"] = f"Câu hỏi này cần {len(reversed_steps)} cạnh. Hãy tăng max_hops."
            return
        began = perf_counter()
        limit = question.top_k + 1
        paths = list(islice(retrieve(*args, question.question, limit), limit))
        response["timings"]["retrieve_ms"] = round((perf_counter() - began) * 1000, 3)
        if not paths:
            response["answer"] = "Chưa có đủ bằng chứng đã đối chiếu trong phạm vi được hỏi."
            return
        response["scope"].update(truncated=len(paths) > question.top_k, completeness="partial")
        response["status"] = "answered"
        response["warnings"].append("Kết quả chỉ bao gồm các cạnh đã đối chiếu từng trường Infobox.")
        if len(reversed_steps) == 3:
            response["warnings"].append("Hai cầu thủ có thể thuộc cùng cấp đội tuyển ở các thời điểm khác nhau.")
        self.populate_paths(response, paths[:question.top_k], reversed_steps)

    def answer_two_clubs(self, response, question, match):
        scope, timings = response["scope"], response["timings"]
        year_in_question = int(match["year"]) if match["year"] else None
        if year_in_question and question.year and year_in_question != question.year:
            response["answer"] = "Hai điều kiện năm khác nhau. Hãy gửi lại câu hỏi với một năm duy nhất."
            return
        scope["year"] = question.year or year_in_question

        began = perf_counter()
        left, right = (self.resolve_club(match[key].strip()) for key in ("first", "second"))
        response["entities"] = [left, right]
        timings["resolve_ms"] = round((perf_counter() - began) * 1000, 3)
        if not left["id"] or not right["id"]:
            response["status"] = "needs_clarification"
            response["answer"] = "Mình chưa xác định được hai CLB. Hãy ghi đầy đủ tên của từng CLB."
            return
        if left["id"] == right["id"]:
            response["answer"] = "Cần hai CLB khác nhau để kiểm tra đường đi qua một cầu thủ."
            return
        if question.max_hops < 2:
            response["answer"] = "Câu hỏi này cần duyệt hai cạnh. Hãy đặt max_hops ít nhất là 2."
            return

        began = perf_counter()
        limit = question.top_k + 1
        pairs = list(islice(self.pairs(left["id"], right["id"], scope["year"], question.question, limit), limit))
        timings["retrieve_ms"] = round((perf_counter() - began) * 1000, 3)
        if not pairs:
            response["answer"] = "Chưa có đủ bằng chứng đã đối chiếu để trả lời về hai CLB trong phạm vi này."
            return
        scope["truncated"] = len(pairs) > question.top_k
        scope["completeness"] = "partial"
        response["status"] = "answered"
        response["warnings"].append("Kết quả chỉ bao gồm những cạnh đã đối chiếu đến từng trường Infobox.")
        self.populate_paths(response, pairs[:question.top_k])

    def populate_paths(self, response, pairs, reversed_steps=(True, False)):
        nodes, edges, sources = {}, {}, {}
        for number, pair in enumerate(pairs, 1):
            path_id = f"path-{number}"
            endpoints = [(edge["Target"], edge["Source"]) if reverse else (edge["Source"], edge["Target"])
                         for (edge, _), reverse in zip(pair, reversed_steps, strict=True)]
            node_ids = [endpoints[0][0], *(end for _, end in endpoints)]
            for node_id in node_ids:
                if node_id not in nodes:
                    nodes[node_id] = self.node(node_id)
            edge_ids = [edge["Id"] for edge, _ in pair]
            source_ids = list(dict.fromkeys(source["id"] for _, source in pair))
            for edge, source in pair:
                sources[source["id"]] = source
                edges[edge["Id"]] = {
                    "id": edge["Id"], "dataset": DATASET, "source": edge["Source"], "target": edge["Target"],
                    "relation": edge["relation"], "directed": True, "evidence_status": edge["evidence_status"],
                    "start_year": int(edge["start_time"]) if edge["start_time"].isdigit() else None,
                    "end_year": int(edge["end_time"]) if edge["end_time"].isdigit() else None,
                    "source_ids": [source["id"]],
                }
            response["paths"].append({
                "id": path_id, "hops": len(pair), "node_ids": node_ids, "source_ids": source_ids,
                "steps": [
                    {"edge_id": edge_id, "traversal": "reverse" if reverse else "forward"}
                    for edge_id, reverse in zip(edge_ids, reversed_steps, strict=True)
                ],
            })
            text = self.describe_path(pair, node_ids, response["scope"]["year"])
            response["claims"].append({
                "id": f"claim-{number}", "text": text,
                "source_ids": source_ids, "path_ids": [path_id], "edge_ids": edge_ids,
            })
        response.update(nodes=list(nodes.values()), edges=list(edges.values()), sources=list(sources.values()))
        source_numbers = {key: index for index, key in enumerate(sources, 1)}
        response["answer"] = "Trong phạm vi nguồn đã đối chiếu, " + " ".join(
            f'{claim["text"]} [{", ".join(str(source_numbers[key]) for key in claim["source_ids"])}]'
            for claim in response["claims"]
        )

    def describe_path(self, path, node_ids, year):
        names = [self.nodes[identifier]["Label"] for identifier in node_ids]
        periods = [year_span(edge["start_time"], edge["end_time"]) for edge, _ in path]
        if len(path) == 1:
            edge = path[0][0]
            return timeline_statement(names[0], edge["relation"], names[1], edge["start_time"], edge["end_time"])
        if len(path) == 3:
            club, first, team, other = names
            return (f"{other} từng thuộc {team} ({periods[2]}). {first} cũng từng thuộc "
                    f"{team} ({periods[1]}) và thi đấu cho {club} ({periods[0]}).")
        left, player, right = names
        result = f"{player} từng thi đấu cho cả {left} ({periods[0]}) và {right} ({periods[1]})."
        return result + (f" Cả hai khoảng thời gian đều bao gồm năm {year}." if year else "")


@lru_cache(maxsize=4)
def load_evidence_graph(corpus):
    try:
        baseline = json.loads(BASELINE_MANIFEST.read_text(encoding="utf-8"))
        manifest = json.loads((corpus / "manifest.json").read_text(encoding="utf-8"))
        if baseline["dataset"] != DATASET or manifest["dataset"] != DATASET:
            raise ValueError("Corpus dataset does not match the chatbot dataset")
        if manifest["baseline_sha256"] != baseline["csv_sha256"]:
            raise ValueError("Corpus baseline does not match the phase 1 manifest")
        for filename, expected in baseline["csv_sha256"].items():
            if sha256(BASELINE / filename) != expected:
                raise ValueError(f"Baseline checksum mismatch for {filename}")
        for filename in ("documents.jsonl", "chunks.jsonl", "pilot_evidence.jsonl"):
            if sha256(corpus / filename) != manifest["files_sha256"][filename]:
                raise ValueError(f"Corpus checksum mismatch for {filename}")
        nodes = csv_rows(BASELINE / "vn_football_nodes_clean.csv")
        edges = csv_rows(BASELINE / "vn_football_edges_clean.csv")
        documents = {row["id"]: row for row in json_lines(corpus / "documents.jsonl")}
        chunk_ids = {row["chunk_id"] for row in json_lines(corpus / "pilot_evidence.jsonl")}
        chunks = {row["id"]: row for row in json_lines(corpus / "chunks.jsonl") if row["id"] in chunk_ids}
        verified = list(exact_sources(corpus, documents, chunks, edges))
        if not verified:
            raise ValueError("Corpus contains no verified pilot evidence")
        return EvidenceGraph(manifest["corpus_id"], nodes, verified)
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise CorpusUnavailable(f"Cannot load corpus at {corpus}") from error


def evidence_graph():
    corpus = os.environ.get("GRAPHRAG_CORPUS_DIR")
    if os.getenv("GRAPHRAG_BACKEND") == "neo4j":
        from .evidence_neo4j import load_neo4j_graph
        from slm_graphrag.retrieval.neo4j_store import PILOT_CORPUS

        return load_neo4j_graph(Path(corpus).resolve() if corpus else PILOT_CORPUS)
    return load_evidence_graph(Path(corpus).resolve() if corpus else DEFAULT_CORPUS)
