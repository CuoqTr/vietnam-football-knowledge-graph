"""Exercise the Phase 5 endpoints and verify every hop against its source."""

import argparse
import json

from jsonschema import Draft202012Validator, FormatChecker

from check_phase4 import ROOT, check as check_phase4, request_json


FULL_CORPUS_ID = "vnfootball_rag_v1_full"
COACH = "Chu Đình Nghiêm dẫn dắt CLB Hà Nội từ năm nào đến năm nào?"
PLAYER = "Nguyễn Văn Quyết thi đấu cho Viettel từ năm nào đến năm nào?"
TEAM = "Những cầu thủ nào từng thuộc cùng một cấp đội tuyển với một cầu thủ từng thi đấu cho Hải Phòng?"
MISSING = "Nguyễn Tiến Linh từng thi đấu cho các CLB nào, từ năm nào đến năm nào?"


def validate_paths(response):
    nodes = {node["id"]: node for node in response["nodes"]}
    edges = {edge["id"]: edge for edge in response["edges"]}
    sources = {source["id"]: source for source in response["sources"]}
    for path in response["paths"]:
        assert len(path["node_ids"]) == path["hops"] + 1
        assert len(set(path["node_ids"])) == len(path["node_ids"])
        assert len(path["steps"]) == path["hops"]
        path_sources = set()
        for i, step in enumerate(path["steps"]):
            edge = edges[step["edge_id"]]
            endpoints = [edge["source"], edge["target"]]
            assert endpoints[0] in nodes and endpoints[1] in nodes
            if step["traversal"] == "reverse":
                endpoints.reverse()
            assert endpoints == path["node_ids"][i:i + 2]
            assert edge["source_ids"] and all(sources[source]["text"] for source in edge["source_ids"])
            path_sources.update(edge["source_ids"])
        assert path_sources == set(path["source_ids"])


def check(url, corpus_id="vnfootball_rag_v1_phase5"):
    initial = check_phase4(url, corpus_id)
    contract = json.loads((ROOT / "contracts/qa_v1.schema.json").read_text(encoding="utf-8"))
    validator = Draft202012Validator({"$defs": contract["$defs"], "$ref": "#/$defs/response"},
                                     format_checker=FormatChecker())
    strict_cases = [
        ("player", {"question": PLAYER, "max_hops": 1}, {"E002268"}, "2008–2010"),
        ("coach", {"question": COACH, "max_hops": 1}, {"E000238"}, "2016–2021"),
        ("year", {"question": "Năm 2018, ai từng làm HLV trưởng cho CLB Hà Nội?"}, {"E000238"}, "2016–2021"),
        ("outside_year", {"question": COACH, "year": 2015}, set(), ""),
        ("open_end", {"question": "Nguyễn Văn Quyết thi đấu cho Hà Nội từ năm nào?"}, {"E002269"},
         "chưa rõ năm kết thúc"),
        ("open_end_year", {"question": "Nguyễn Văn Quyết thi đấu cho Hà Nội năm 2024?"}, set(), ""),
        ("three_hop", {"question": TEAM}, {"E003253", "E003255", "E002132"}, "U-19"),
        ("three_hop_limited", {"question": TEAM, "max_hops": 2}, set(), ""),
        ("three_hop_year", {"question": TEAM, "year": 2015}, set(), ""),
        ("missing", {"question": MISSING}, set(), ""),
    ]
    if corpus_id == FULL_CORPUS_ID:
        strict_cases.extend([
            ("alfred_riedl", {"question": "Năm 2008, ai từng làm HLV trưởng Hải Phòng?"}, {"E000022"}, "2008–2009"),
            ("vuong_tien_dung", {"question": "Vương Tiến Dũng dẫn dắt Thanh Hóa từ năm nào?"},
             {"E003584"}, "2003–2004"),
            ("vu_tien_thanh", {"question": "Vũ Tiến Thành làm HLV trưởng Sài Gòn trong giai đoạn nào?"},
             {"E003520"}, "2020–2021"),
            ("hue_and_hung_yen", {"question": "Cầu thủ nào từng chơi cho cả Hưng Yên lẫn Huế?"},
             {"E003550", "E003545"}, "bắt đầu năm 2026, chưa rõ năm kết thúc"),
        ])
    results = {}
    for name, payload, edge_ids, expected in strict_cases:
        code, response = request_json(url, "/api/v1/ask", payload)
        assert code == 200, (name, code, response)
        validator.validate(response)
        assert response["scope"]["corpus_id"] == corpus_id
        assert response["status"] == ("answered" if edge_ids else "insufficient_evidence"), (name, response)
        assert {edge["id"] for edge in response["edges"]} == edge_ids, (name, response)
        if edge_ids:
            validate_paths(response)
            assert expected in response["answer"], (name, response)
        if name == "three_hop":
            path = response["paths"][0]
            assert [step["traversal"] for step in path["steps"]] == ["reverse", "forward", "reverse"]
            assert len(path["source_ids"]) == 3
        results[name] = response["status"]
    code, response = request_json(url, "/api/chat", {"question": MISSING})
    assert code == 200 and response["status"] == "answered" and "chưa xác định thời gian" in response["answer"], response
    assert response["evidence"] and not response.get("paths"), response
    results["automatic_missing_year"] = response["status"]
    code, response = request_json(url, "/api/chat", {"question": TEAM})
    assert code == 200 and response["intent"] == "shared_team_path", response
    validate_paths(response)
    results["automatic_three_hop"] = response["status"]
    return {"health": initial["health"], "phase4_regressions": len(initial["scenarios"]), "phase5": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8012")
    parser.add_argument("--corpus-id", default=FULL_CORPUS_ID)
    args = parser.parse_args()
    print(json.dumps(check(args.url, args.corpus_id), ensure_ascii=False, indent=2))
