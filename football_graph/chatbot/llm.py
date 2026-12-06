import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

PLAN_INTENTS = (
    "entity", "connections", "career", "played_for", "players_at_club", "coaches_for",
    "shared_clubs", "path", "clarify",
)
PLAN_RESPONSE_FORMAT = {
    "type": "json_schema",
    "json_schema": {
        "name": "football_query_plan", "strict": True,
        "schema": {
            "type": "object", "additionalProperties": False,
            "required": ["intent", "entity", "second_entity"],
            "properties": {
                "intent": {"type": "string", "enum": list(PLAN_INTENTS)},
                "entity": {"type": ["string", "null"]},
                "second_entity": {"type": ["string", "null"]},
            },
        },
    },
}


class LLMError(RuntimeError):
    pass


class LLMPlanError(LLMError):
    """The model responded, but its result cannot be used as a query plan."""


class OpenAICompatibleClient:
    def __init__(self, *, base_url=None, api_key=None, model=None):
        self.base_url = (base_url or os.getenv("LLM_BASE_URL", "http://127.0.0.1:11434/v1")).rstrip("/")
        self.api_key = os.getenv("LLM_API_KEY", "ollama") if api_key is None else api_key
        self.model = model or os.getenv("LLM_MODEL", "qwen2.5:7b")

    def complete(self, messages, *, response_format=None, max_tokens=None):
        data = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.1,
        }
        if response_format is not None:
            data["response_format"] = response_format
        if max_tokens is not None:
            data["max_tokens"] = max_tokens
        payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
        request = Request(
            f"{self.base_url}/chat/completions",
            data=payload,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=60) as response:
                body = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:500]
            raise LLMError(f"Language model returned HTTP {exc.code}: {detail}") from exc
        except (URLError, TimeoutError) as exc:
            raise LLMError(
                f"Could not reach the language model at {self.base_url}. "
                "Start Ollama or configure LLM_BASE_URL."
            ) from exc
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise LLMError("Language model returned an invalid response.") from exc

        try:
            return body["choices"][0]["message"]["content"].strip()
        except (KeyError, IndexError, TypeError, AttributeError) as exc:
            raise LLMError("Language model response is missing message content.") from exc

    def plan(self, question, history):
        messages = [{
            "role": "system",
            "content": (
                "You are a planner for a read-only Vietnamese football knowledge graph. "
                "Return exactly one JSON object with keys intent, entity, second_entity. "
                "Allowed intents: entity, connections, career, played_for, players_at_club, coaches_for, "
                "shared_clubs, path, clarify. Use clarify with both names null for greetings, "
                "unsupported questions, or missing names that cannot be inferred from the history. "
                "entity and second_entity must be short entity names "
                "copied from the conversation, or null. Use shared_clubs when comparing two "
                "people's clubs; use path when asked how two entities are connected. "
                "Use played_for specifically when asking which clubs or teams a person played "
                "for; do not include youth training or national-team records in that answer. "
                "Use players_at_club for player lists and coaches_for for staff lists. "
                "Use career for a person's clubs or national teams. Use connections for "
                "general related entities and entity for a biographical lookup. If the "
                "question refers to a previous turn, resolve the reference from the history. "
                "For 'Ai từng làm HLV đội tuyển Việt Nam?', use coaches_for and entity "
                "'Đội tuyển bóng đá quốc gia Việt Nam'. "
                "For 'Nguyễn Tiến Linh từng thi đấu cho những CLB nào?', use played_for and entity 'Nguyễn Tiến Linh'. "
                "Do not return Cypher, explanations, or extra keys."
            ),
        }]
        messages.extend(history[-8:])
        messages.append({"role": "user", "content": question})
        try:
            raw_plan = self.complete(messages, response_format=PLAN_RESPONSE_FORMAT, max_tokens=180)
        except LLMError as exc:
            # Some compatible endpoints accept prompts but reject a response schema.
            if not isinstance(exc.__cause__, HTTPError) or exc.__cause__.code not in (400, 422):
                raise
            raw_plan = self.complete(messages, max_tokens=180)
        plan = self._parse_plan(raw_plan)
        if plan["intent"] in {"career", "connections"} and re.search(
            r"\b(?:what|which)\s+(?:clubs?|teams?)\b.*\b(?:played|play)\s+for\b",
            question,
            flags=re.IGNORECASE,
        ):
            plan["intent"] = "played_for"
        if plan["intent"] == "connections" and plan["second_entity"]:
            plan["intent"] = "path"
        return plan

    @staticmethod
    def _parse_plan(content):
        start = content.find("{")
        end = content.rfind("}")
        if start < 0 or end < start:
            raise LLMPlanError("Language model did not return a JSON query plan.")
        try:
            plan = json.loads(content[start:end + 1])
        except json.JSONDecodeError as exc:
            raise LLMPlanError("Language model returned an invalid JSON query plan.") from exc

        if not isinstance(plan, dict) or set(plan) - {"intent", "entity", "second_entity"}:
            raise LLMPlanError("Language model returned an unsupported query plan.")
        intent = plan.get("intent")
        if intent not in PLAN_INTENTS:
            raise LLMPlanError("Language model selected an unsupported query type.")
        if intent == "clarify":
            return {"intent": "clarify", "entity": None, "second_entity": None}
        entity = plan.get("entity")
        second_entity = plan.get("second_entity")
        if entity is not None and (not isinstance(entity, str) or not entity.strip()):
            raise LLMPlanError("Language model returned an invalid entity name.")
        if second_entity is not None and (not isinstance(second_entity, str) or not second_entity.strip()):
            raise LLMPlanError("Language model returned an invalid second entity name.")
        if intent in {"shared_clubs", "path"} and not second_entity:
            raise LLMPlanError("Please include both entity names in the question.")
        if not entity:
            raise LLMPlanError("Could not identify an entity in the question.")
        return {
            "intent": intent,
            "entity": entity.strip()[:160],
            "second_entity": second_entity.strip()[:160] if second_entity else None,
        }

