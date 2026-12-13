import csv
import json
import logging
import os
from contextlib import asynccontextmanager
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from neo4j.exceptions import DriverError, Neo4jError

from .evidence import CorpusUnavailable, EvidenceQuestion, evidence_graph, match_two_club_question
from .graph import DATASET, GraphRepository, render_graph_answer, source_links
from .llm import LLMError, LLMPlanError, OpenAICompatibleClient
from .temporal import match_three_hop, match_timeline


logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("football-chatbot")
STATIC_DIR = Path(__file__).parent / "static"
graph_defaults = "GRAPHRAG_NEO4J_" if os.getenv("GRAPHRAG_BACKEND") == "neo4j" else "NEO4J_"
graph = GraphRepository(
    uri=os.getenv("NEO4J_URI") or os.getenv(f"{graph_defaults}URI", "bolt://127.0.0.1:" + (
        "7688" if graph_defaults == "GRAPHRAG_NEO4J_" else "7687"
    )),
    user=os.getenv("NEO4J_USER", os.getenv(f"{graph_defaults}USER", "neo4j")),
    password=os.getenv("NEO4J_PASSWORD", os.getenv(f"{graph_defaults}PASSWORD", "")),
    database=os.getenv("NEO4J_DATABASE", os.getenv(f"{graph_defaults}DATABASE", "neo4j")),
)
llm = OpenAICompatibleClient()


class HistoryMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=1000)


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=1, max_length=1000)
    history: list[HistoryMessage] = Field(default_factory=list, max_length=16)
    selected_entity_id: str | None = Field(default=None, pattern=r"^[A-Z0-9_-]{1,40}$")
    selected_second_entity_id: str | None = Field(default=None, pattern=r"^[A-Z0-9_-]{1,40}$")


@asynccontextmanager
async def lifespan(_app):
    yield
    graph.close()


app = FastAPI(title="Vietnam Football Graph Chat", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
EVIDENCE_ROUTE = "/api/v1/ask"


def evidence_error(status, code, message, request_id):
    return JSONResponse(status_code=status, content={
        "schema_version": "1.0",
        "request_id": request_id,
        "error": {"code": code, "message": message},
    })


@app.exception_handler(RequestValidationError)
async def validate_request(request: Request, exc: RequestValidationError):
    if getattr(request.scope.get("route"), "path", None) == EVIDENCE_ROUTE:
        return evidence_error(
            422, "invalid_request",
            "Câu hỏi hoặc điều kiện truy vấn không hợp lệ. Hãy kiểm tra nội dung, số hop và năm.",
            uuid4().hex,
        )
    return await request_validation_exception_handler(request, exc)


@app.post(EVIDENCE_ROUTE)
def ask_with_evidence(question: EvidenceQuestion):
    request_id = uuid4().hex
    try:
        return evidence_graph().answer(question, request_id)
    except CorpusUnavailable:
        logger.exception("Evidence corpus unavailable, request_id=%s", request_id)
        return evidence_error(
            503, "upstream_unavailable", "Corpus hoặc dịch vụ truy xuất dẫn chứng chưa sẵn sàng.", request_id,
        )
    except Exception:
        logger.exception("Evidence query failed, request_id=%s", request_id)
        return evidence_error(
            500, "internal_error", "Không thể xử lý câu hỏi dẫn chứng.", request_id,
        )


@app.get("/")
def home():
    return FileResponse(STATIC_DIR / "network.html")


@app.get("/chat")
def chatbot_page():
    return FileResponse(STATIC_DIR / "index.html")


@lru_cache(maxsize=1)
def snapshot_metrics():
    path = STATIC_DIR.parents[1] / "clean_neo4j" / "node_metrics.csv"
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = sorted(csv.DictReader(stream), key=lambda row: float(row["pagerank"]), reverse=True)
    metrics = {}
    previous_score = None
    for position, row in enumerate(rows, 1):
        score = float(row["pagerank"])
        if score != previous_score:
            rank = position
            previous_score = score
        metrics[row["id"]] = {
            "pagerank": score, "rank": rank, "community": int(row["community"]), "kcore": int(row["kcore"]),
            "degree": int(row["degree"]), "in_degree": int(row["in_degree"]), "out_degree": int(row["out_degree"]),
            "betweenness": float(row["betweenness"]), "closeness": float(row["closeness"]),
        }
    return metrics


@lru_cache(maxsize=1)
def snapshot_layout():
    path = STATIC_DIR.parents[1] / "clean_neo4j" / "vn_football_network.html"
    try:
        viewer = path.read_text(encoding="utf-8")
        start = viewer.index("const data=") + len("const data=")
        data, _ = json.JSONDecoder().raw_decode(viewer[start:])
        return {node["id"]: {"x": node["x"], "y": node["y"]} for node in data["nodes"]}
    except (OSError, ValueError, KeyError):
        logger.warning("Saved network layout could not be read")
        return {}


@app.get("/api/network/overview")
def network_overview():
    try:
        network = graph.network_overview()
    except (DriverError, Neo4jError) as exc:
        logger.exception("Neo4j network overview query failed")
        raise HTTPException(status_code=503, detail="Network overview is unavailable.") from exc
    metrics, layout = snapshot_metrics(), snapshot_layout()
    nodes = []
    for node in network["nodes"]:
        node_id = node["id"]
        scores = metrics.get(node_id, {})
        nodes.append({**node, **layout.get(node_id, {}), "pagerank": scores.get("pagerank"),
                      "community": scores.get("community")})
    return {"dataset": DATASET, "nodes": nodes, "edges": network["edges"]}


@app.get("/api/network/nodes/{node_id}")
def node_metrics(node_id: str):
    metrics = snapshot_metrics()
    if node_id not in metrics:
        raise HTTPException(status_code=404, detail="Node has no metrics in this snapshot.")
    return {"dataset": DATASET, "total_nodes": len(metrics), **{
        key: metrics[node_id][key] for key in ("pagerank", "rank", "community", "kcore")
    }}


@app.get("/api/network/nodes/{node_id}/profile")
def node_profile(
    node_id: str,
    relation: str | None = Query(default=None, pattern=r"^[A-Z_]{1,64}$"),
    offset: int = Query(default=0, ge=0, le=2_147_483_647),
    limit: int = Query(default=12, ge=1, le=30),
):
    try:
        profile = graph.node_profile(node_id, relation, offset, limit)
    except (DriverError, Neo4jError) as exc:
        logger.exception("Neo4j node profile query failed")
        raise HTTPException(status_code=503, detail="Node profile is unavailable.") from exc
    if profile is None:
        raise HTTPException(status_code=404, detail="Node does not exist in this snapshot.")
    metrics = snapshot_metrics()
    return {"dataset": DATASET, "total_nodes": len(metrics), "metrics": metrics.get(node_id), **profile}


@app.get("/api/health")
def health():
    try:
        counts = graph.counts()
    except (DriverError, Neo4jError) as exc:
        logger.exception("Neo4j health check failed")
        raise HTTPException(status_code=503, detail="Neo4j is unavailable. Check the Bolt connection and credentials.") from exc
    status = "ok" if counts["nodes"] else "missing_dataset"
    return {
        "status": status,
        "dataset": "vn_football_clean_20261109",
        "nodes": counts["nodes"],
        "relationships": counts["relationships"],
        "model": llm.model,
    }


def clarification():
    return {
        "answer": "Bạn muốn hỏi về cầu thủ, huấn luyện viên, CLB hay đội tuyển nào? "
                  "Hãy ghi rõ tên. Nếu muốn so sánh hai thực thể, hãy gửi cả hai tên.",
        "intent": "clarify", "evidence": [], "sources": [], "suggestions": [], "suggestions_for": None,
    }


def chat_two_clubs(question, match):
    result = ask_with_evidence(EvidenceQuestion(question=question))
    left_id = right_id = None
    year = None
    if isinstance(result, JSONResponse):
        if result.status_code != 503:
            return result
        left, right = (graph._choose(graph._find(match[key].strip()), "Club")[0] for key in ("first", "second"))
        if not left or not right or left["node"]["id"] == right["node"]["id"]:
            return result
        left_id, right_id = left["node"]["id"], right["node"]["id"]
        year = int(match["year"]) if match["year"] else None
        result = {}
    elif result["status"] == "insufficient_evidence" and len(result["entities"]) == 2:
        left_id, right_id = (entity["id"] for entity in result["entities"])
        year = result["scope"]["year"]

    evidence = []
    if left_id and right_id and left_id != right_id:
        evidence = graph.players_for_both_clubs(left_id, right_id, year)
        answer = render_graph_answer("players_for_both_clubs", evidence)
    else:
        answer = result["answer"]

    return {
        "answer": answer, "intent": "players_for_both_clubs",
        "evidence": evidence, "suggestions": [], "suggestions_for": None,
        "nodes": result.get("nodes", []), "edges": result.get("edges", []), "paths": result.get("paths", []),
        "sources": result.get("sources") or source_links(evidence),
    }


def evidence_chat_result(result, intent):
    return {
        "answer": result["answer"], "intent": intent, "status": result["status"],
        "warnings": result["warnings"], "evidence": [], "suggestions": [], "suggestions_for": None,
        "nodes": result["nodes"], "edges": result["edges"], "paths": result["paths"], "sources": result["sources"],
    }


def chat_timeline(question, request, timeline):
    if timeline.conflicting_years:
        return evidence_chat_result({
            "answer": "Hai điều kiện năm khác nhau. Hãy gửi lại với một năm duy nhất.",
            "status": "insufficient_evidence", "warnings": [], "nodes": [], "edges": [], "paths": [], "sources": [],
        }, "club_timeline")
    if not (request.selected_entity_id or request.selected_second_entity_id):
        proof = ask_with_evidence(EvidenceQuestion(question=question))
        if isinstance(proof, JSONResponse):
            if proof.status_code != 503:
                return proof
        elif proof["status"] == "answered":
            return evidence_chat_result(proof, "club_timeline")

    timeline = replace(
        timeline,
        person=request.selected_entity_id or timeline.person,
        club=request.selected_second_entity_id or timeline.club,
    )
    result = graph.timeline(timeline)
    evidence = result["evidence"]
    return {
        "answer": graph.render_timeline(result, timeline.year), "intent": "club_timeline",
        "status": "answered" if evidence else "needs_clarification" if result.get("missing_entity")
        else "insufficient_evidence",
        "evidence": evidence, "sources": source_links(evidence),
        "suggestions": result["suggestions"], "suggestions_for": result["suggestions_for"],
    }


@app.post("/api/chat")
def chat(request: ChatRequest):
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=422, detail="Question cannot be blank.")
    if two_clubs := match_two_club_question(question):
        try:
            return chat_two_clubs(question, two_clubs)
        except (DriverError, Neo4jError) as exc:
            raise chat_graph_unavailable(exc) from exc
    if match_three_hop(question):
        result = ask_with_evidence(EvidenceQuestion(question=question))
        return result if isinstance(result, JSONResponse) else evidence_chat_result(result, "shared_team_path")
    if timeline := match_timeline(question):
        try:
            return chat_timeline(question, request, timeline)
        except (DriverError, Neo4jError) as exc:
            raise chat_graph_unavailable(exc) from exc
    history = [item.model_dump() for item in request.history[-8:]]

    try:
        plan = llm.plan(question, history)
    except LLMPlanError as exc:
        logger.info("Chat request needs clarification: %s", exc)
        return clarification()
    except LLMError as exc:
        logger.warning("Could not plan chat request: %s", exc)
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    if plan["intent"] == "clarify":
        return clarification()
    if request.selected_entity_id:
        plan["entity"] = request.selected_entity_id
    if request.selected_second_entity_id:
        plan["second_entity"] = request.selected_second_entity_id

    try:
        result = graph.retrieve(plan)
    except (DriverError, Neo4jError) as exc:
        raise chat_graph_unavailable(exc) from exc

    evidence = result["evidence"]
    suggestions = result["suggestions"]
    if suggestions:
        answer = "I found multiple possible matches. Please specify which one you mean."
    else:
        answer = render_graph_answer(plan["intent"], evidence)

    return {
        "answer": answer,
        "intent": plan["intent"],
        "evidence": evidence,
        "sources": source_links(evidence),
        "suggestions": suggestions,
        "suggestions_for": result.get("suggestions_for"),
    }


def chat_graph_unavailable(error):
    logger.error("Neo4j chat query failed", exc_info=error)
    return HTTPException(status_code=503, detail="Không truy vấn được dữ liệu bóng đá. Hãy kiểm tra kết nối Neo4j.")
