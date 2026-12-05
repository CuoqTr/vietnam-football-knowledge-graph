import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field
from neo4j.exceptions import DriverError

from .graph import GraphRepository, render_graph_answer, source_links
from .llm import LLMError, OpenAICompatibleClient


logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("football-chatbot")
STATIC_DIR = Path(__file__).parent / "static"
graph = GraphRepository(
    uri=os.getenv("NEO4J_URI", "bolt://127.0.0.1:7687"),
    user=os.getenv("NEO4J_USER", "neo4j"),
    password=os.getenv("NEO4J_PASSWORD", ""),
    database=os.getenv("NEO4J_DATABASE", "neo4j"),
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


@app.get("/")
def home():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health():
    try:
        counts = graph.counts()
    except DriverError as exc:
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


@app.post("/api/chat")
def chat(request: ChatRequest):
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=422, detail="Question cannot be blank.")
    history = [item.model_dump() for item in request.history[-8:]]

    try:
        plan = llm.plan(question, history)
    except LLMError as exc:
        logger.warning("Could not plan chat request: %s", exc)
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    if request.selected_entity_id:
        plan["entity"] = request.selected_entity_id
    if request.selected_second_entity_id:
        plan["second_entity"] = request.selected_second_entity_id

    try:
        result = graph.retrieve(plan)
    except DriverError as exc:
        logger.exception("Neo4j chat query failed")
        raise HTTPException(status_code=503, detail="The Neo4j query failed. Confirm the database is running and contains the cleaned football dataset.") from exc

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
