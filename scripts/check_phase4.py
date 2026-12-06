"""Verify the 2-hop HTTP demo against the QA contract and the pilot source."""

import argparse
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from jsonschema import Draft202012Validator, FormatChecker


ROOT = Path(__file__).resolve().parents[1]
SAMPLE = "Cầu thủ nào từng thi đấu cho cả CLB Huế và Thể Công – Viettel?"


def request_json(base_url, path, payload=None):
    data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = Request(base_url.rstrip("/") + path, data=data, headers={"Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=75) as response:
            return response.status, json.load(response)
    except HTTPError as error:
        return error.code, json.loads(error.read())


def check(base_url, corpus="vnfootball_rag_v1_pilot"):
    source = json.loads((ROOT / "contracts" / "qa_v1.schema.json").read_text(encoding="utf-8"))
    validators = {
        kind: Draft202012Validator({"$defs": source["$defs"], "$ref": f"#/$defs/{kind}"}, format_checker=FormatChecker())
        for kind in ("response", "error")
    }
    health_code, health = request_json(base_url, "/api/health")
    assert health_code == 200 and health["nodes"] == 1130 and health["relationships"] == 13380, health
    scenarios = [
        ("two_hop", {"question": SAMPLE}, 200, "answered"),
        ("reverse_clubs", {"question": "Ai từng chơi cho Viettel và Huế?"}, 200, "answered"),
        ("nonoverlapping_year", {"question": SAMPLE, "year": 2023}, 200, "insufficient_evidence"),
        ("unresolved_club", {"question": "Ai từng chơi cho Huế và CLB Không Có?"}, 200, "needs_clarification"),
        ("max_one_hop", {"question": SAMPLE, "max_hops": 1}, 200, "insufficient_evidence"),
        ("invalid_hops", {"question": SAMPLE, "max_hops": 4}, 422, "invalid_request"),
    ]
    results = {}
    for name, payload, expected_code, expected_status in scenarios:
        code, response = request_json(base_url, "/api/v1/ask", payload)
        assert code == expected_code, (name, code, response)
        validators["response" if code == 200 else "error"].validate(response)
        status = response["status"] if code == 200 else response["error"]["code"]
        assert status == expected_status, (name, response)
        if code == 200:
            assert response["scope"]["corpus_id"] == corpus, response["scope"]
        if status == "answered":
            assert "Vũ Văn Quyết" in response["answer"] and "[1, 2]" in response["answer"], response
            assert response["timings"]["generate_ms"] is not None, response
            assert [step["traversal"] for step in response["paths"][0]["steps"]] == ["reverse", "forward"]
            assert {row["id"] for row in response["edges"]} == {"E003545", "E003546"}
            assert response["paths"][0]["node_ids"] == (
                ["CLB00055", "P00451", "CLB00122"] if name == "two_hop" else ["CLB00122", "P00451", "CLB00055"]
            )
            assert len(response["sources"]) == 2
            assert {row["revision_id"] for row in response["sources"]} == {"75624361"}
            assert {row["url"] for row in response["sources"]} == {"https://vi.wikipedia.org/w/index.php?oldid=75624361"}
            assert all(row["text"] and any(key in row["text"] for key in ("clubs1", "clubs2")) for row in response["sources"])
        elif code == 200:
            assert response["sources"] == [] and response["paths"] == [], response
        results[name] = {"http": code, "status": status, "timings": response.get("timings")}
    code, legacy = request_json(base_url, "/api/chat", {"question": SAMPLE})
    assert code == 200 and legacy["intent"] == "players_for_both_clubs" and len(legacy["sources"]) == 2, legacy
    results["legacy_route"] = {"http": code, "status": legacy["intent"]}
    return {"health": health, "scenarios": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8012")
    parser.add_argument("--corpus-id", default="vnfootball_rag_v1_pilot")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = check(args.url, args.corpus_id)
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
