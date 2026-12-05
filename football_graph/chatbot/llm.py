import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class LLMError(RuntimeError):
    pass


class OpenAICompatibleClient:
    def __init__(self):
        self.base_url = os.getenv("LLM_BASE_URL", "http://127.0.0.1:11434/v1").rstrip("/")
        self.api_key = os.getenv("LLM_API_KEY", "ollama")
        self.model = os.getenv("LLM_MODEL", "qwen2.5:7b")

    def complete(self, messages):
        payload = json.dumps({
            "model": self.model,
            "messages": messages,
            "temperature": 0.1,
        }).encode("utf-8")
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
                "shared_clubs, path. entity and second_entity must be short entity names "
                "copied from the conversation, or null. Use shared_clubs when comparing two "
                "people's clubs; use path when asked how two entities are connected. "
                "Use played_for specifically when asking which clubs or teams a person played "
                "for; do not include youth training or national-team records in that answer. "
                "Use players_at_club for player lists and coaches_for for staff lists. "
                "Use career for a person's clubs or national teams. Use connections for "
                "general related entities and entity for a biographical lookup. If the "
                "question refers to a previous turn, resolve the reference from the history. "
                "Do not return Cypher, explanations, or extra keys."
            ),
        }]
        messages.extend(history[-8:])
        messages.append({"role": "user", "content": question})
        plan = self._parse_plan(self.complete(messages))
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
            raise LLMError("Language model did not return a JSON query plan.")
        try:
            plan = json.loads(content[start:end + 1])
        except json.JSONDecodeError as exc:
            raise LLMError("Language model returned an invalid JSON query plan.") from exc

        if not isinstance(plan, dict) or set(plan) - {"intent", "entity", "second_entity"}:
            raise LLMError("Language model returned an unsupported query plan.")
        allowed = {
            "entity", "connections", "career", "played_for", "players_at_club",
            "coaches_for", "shared_clubs", "path",
        }
        intent = plan.get("intent")
        if intent not in allowed:
            raise LLMError("Language model selected an unsupported query type.")
        entity = plan.get("entity")
        second_entity = plan.get("second_entity")
        if entity is not None and (not isinstance(entity, str) or not entity.strip()):
            raise LLMError("Language model returned an invalid entity name.")
        if second_entity is not None and (not isinstance(second_entity, str) or not second_entity.strip()):
            raise LLMError("Language model returned an invalid second entity name.")
        if intent in {"shared_clubs", "path"} and not second_entity:
            raise LLMError("Please include both entity names in the question.")
        if not entity:
            raise LLMError("Could not identify an entity in the question.")
        return {
            "intent": intent,
            "entity": entity.strip()[:160],
            "second_entity": second_entity.strip()[:160] if second_entity else None,
        }

