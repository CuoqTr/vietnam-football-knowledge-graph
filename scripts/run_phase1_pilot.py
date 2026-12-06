"""Run the development pilot against the frozen graph and local model files."""

import argparse
import csv
import hashlib
import json
import math
import os
import platform
import re
import socket
import statistics
import subprocess
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "football_graph" / "cleaned_2026_11_09"
CASES = ROOT / "evaluation" / "phase1" / "dev_cases.json"
BASELINE_MANIFEST = CASES.with_name("baseline_manifest.json")
MODEL_CHECKSUMS = {
    "qwen2.5-7b-instruct-q2_k.gguf": "a0fc885ff014d73c02dcc4ad093f110c6dd4e0e308f84efe1accf078d364a87a",
    "model_qint8_avx512_vnni.onnx": "2523551878658b305550d8759443822dbfda9ed9c8012ef2c354ba2c5b9de503",
    "tokenizer.json": "62c24cdc13d4c9952d63718d6c9fa4c287974249e16b7ade6d5a85e7bbb75626",
}
PROMPT = (
    "Trích xuất lịch sử thi đấu từ hộp thông tin cầu thủ Wikipedia. Chỉ trả một đối tượng JSON "
    "với đúng các khóa person, club, relation, start_year, end_year. "
    "person là tên cầu thủ bỏ phần phân biệt trong ngoặc của tiêu đề; club là nhãn hiển thị "
    "của liên kết wiki (phần sau dấu | nếu có). relation là PLAYED_FOR. "
    "Năm dùng số nguyên; với một năm duy nhất, start_year và end_year bằng nhau. "
    "Nếu thiếu năm, dùng null cho năm đó. Giữ nguyên tên, không dịch. Không thêm markdown."
)


def checksum(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def check_checksum(path, expected):
    actual = checksum(path)
    if actual != expected:
        raise ValueError(f"Checksum không khớp: {path}. SHA-256 thực tế: {actual}")
    return actual


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def load_cases(pages):
    expected_files = read_json(BASELINE_MANIFEST)["csv_sha256"]
    fingerprints = {
        name: check_checksum(BASELINE / name, expected) for name, expected in expected_files.items()
    }
    edges = {row["Id"]: row for row in read_rows(BASELINE / "vn_football_edges_clean.csv")}
    cases = []
    seen_revisions = set()
    for case in read_json(CASES):
        edge = edges[case["edge_id"]]
        language, page_id, revision = (case[key] for key in ("language", "page_id", "revision_id"))
        path = pages / f"{language}_{page_id}.json"
        page = read_json(path)
        oldid = f"https://{language}.wikipedia.org/w/index.php?oldid={revision}"
        if (
            str(page["pageid"]) != page_id
            or page["lang"] != language
            or str(page["revision_id"]) != revision
            or (language, revision) in seen_revisions
            or edge["evidence_url"] != oldid
            or edge["evidence_status"] != "infobox_source_supported"
            or edge["relation"] != "PLAYED_FOR"
        ):
            raise ValueError(f"Nguồn không khớp với cạnh {edge['Id']}: {path}")
        seen_revisions.add((language, revision))
        club_field = case["club_field"]
        year_field = "years" + club_field.removeprefix("clubs")
        lines = []
        for field in (year_field, club_field):
            matches = re.findall(
                rf"^[ \t]*\|[ \t]*{re.escape(field)}[ \t]*=[^\r\n]*",
                page["wikitext"],
                re.MULTILINE,
            )
            if len(matches) != 1:
                raise ValueError(f"Trường {field} không duy nhất trong {path}")
            lines.append(matches[0].strip())
        club_value = lines[1].split("=", 1)[1].strip()
        link = re.fullmatch(r"\[\[([^|\]]+)(?:\|([^\]]+))?\]\]", club_value)
        years = [int(year) for year in re.findall(r"\d{4}", lines[0].split("=", 1)[1])]
        expected_years = (int(edge["start_time"]), int(edge["end_time"]))
        if (
            not link
            or (link[2] or link[1]) != case["club"]
            or not years
            or (years[0], years[-1]) != expected_years
        ):
            raise ValueError(f"Infobox không khớp với mẫu {edge['Id']}: {path}")
        person = re.sub(r" \([^()]*\)$", "", page["title"])
        cases.append({
            "edge_id": edge["Id"],
            "input": f"Tiêu đề: {page['title']}\n" + "\n".join(lines),
            "expected": {
                "person": person,
                "club": case["club"],
                "relation": "PLAYED_FOR",
                "start_year": expected_years[0],
                "end_year": expected_years[1],
            },
        })
    if len(cases) != 20:
        raise ValueError(f"Pilot cần 20 đoạn, đã tìm thấy {len(cases)}")
    return fingerprints, cases


def latency(values):
    return {
        "median_ms": round(statistics.median(values), 2),
        "p95_ms": round(sorted(values)[math.ceil(0.95 * len(values)) - 1], 2),
    }


def gpu_memory():
    try:
        output = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=name,memory.used,memory.total", "--format=csv,noheader,nounits"],
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    return [
        {"name": name, "used_mib": int(used), "total_mib": int(total)}
        for name, used, total in csv.reader(output.splitlines(), skipinitialspace=True)
        if used.isdigit() and total.isdigit()
    ]


def peak_working_set_mib(process_id):
    if platform.system() != "Windows":
        return None
    try:
        result = subprocess.check_output(
            [
                "powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                f"(Get-Process -Id {process_id} -ErrorAction Stop).PeakWorkingSet64",
            ],
            text=True, timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return round(int(result.strip()) / (2 ** 20), 2)


def call_json(url, body=None, timeout=120):
    headers = {"Content-Type": "application/json"}
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    with urlopen(Request(url, data=data, headers=headers), timeout=timeout) as response:
        return json.load(response)


def wait_for_server(process, base_url, log_path):
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"llama-server kết thúc với mã {process.returncode}. Xem {log_path}")
        try:
            if call_json(base_url + "/health", timeout=2).get("status") == "ok":
                return
        except URLError as error:
            if isinstance(error.reason, PermissionError):
                raise
            time.sleep(0.5)
        except TimeoutError:
            time.sleep(0.5)
    raise TimeoutError(f"llama-server chưa sẵn sàng sau 120 giây. Xem {log_path}")


def run_qwen(cases, args):
    weights = args.qwen_model.resolve()
    model_sha = check_checksum(weights, MODEL_CHECKSUMS[weights.name])
    server = args.llama_server.resolve()
    build = subprocess.check_output([str(server), "--version"], stderr=subprocess.STDOUT, text=True)
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    base_url = f"http://127.0.0.1:{port}"
    log_path = args.output.with_suffix(".server.log")
    config = {
        "device": args.llama_device, "gpu_layers": args.gpu_layers,
        "context": 1024, "batch_size": 128, "max_tokens": 160,
        "temperature": 0, "seed": 42,
    }
    command = [
        str(server), "--model", str(weights), "--host", "127.0.0.1", "--port", str(port),
        "--device", config["device"], "--n-gpu-layers", str(config["gpu_layers"]),
        "--ctx-size", str(config["context"]), "--parallel", "1",
        "--batch-size", str(config["batch_size"]), "--ubatch-size", str(config["batch_size"]),
        "--threads", "4", "--no-ui",
    ]
    before_load = gpu_memory()
    rows = []
    with log_path.open("w", encoding="utf-8") as log:
        started = time.perf_counter()
        process = subprocess.Popen(
            command, stdout=log, stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        try:
            wait_for_server(process, base_url, log_path)
            load_ms = (time.perf_counter() - started) * 1000
            after_load = gpu_memory()
            for case in cases:
                case_started = time.perf_counter()
                reply = call_json(base_url + "/v1/chat/completions", {
                    "messages": [
                        {"role": "system", "content": PROMPT},
                        {"role": "user", "content": case["input"]},
                    ],
                    "stream": False,
                    "max_tokens": config["max_tokens"],
                    "temperature": config["temperature"],
                    "seed": config["seed"],
                })
                elapsed = (time.perf_counter() - case_started) * 1000
                choice = reply["choices"][0]
                content = choice["message"]["content"]
                try:
                    extracted = json.loads(content)
                except (json.JSONDecodeError, TypeError):
                    extracted = None
                expected = case["expected"]
                fields_correct = {
                    key: (
                        isinstance(extracted, dict)
                        and type(extracted.get(key)) is type(value)
                        and extracted.get(key) == value
                    )
                    for key, value in expected.items()
                }
                exact = all(fields_correct.values()) and extracted.keys() == expected.keys()
                rows.append({
                    "edge_id": case["edge_id"], "expected": expected, "raw_output": content,
                    "valid_json_object": isinstance(extracted, dict), "fields_correct": fields_correct,
                    "exact_match": exact, "finish_reason": choice["finish_reason"],
                    "elapsed_ms": round(elapsed, 2), "usage": reply.get("usage"),
                })
                print(f"Qwen {len(rows)}/{len(cases)} · {case['edge_id']} · {elapsed:.0f} ms", flush=True)
            after_batch = gpu_memory()
            peak_ram = peak_working_set_mib(process.pid)
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
    return {
        "model": "Qwen/Qwen2.5-7B-Instruct",
        "weights_revision": "bb5d59e06d9551d752d08b292a50eb208b07ab1f",
        "weights_sha256": model_sha,
        "quantization": "Q2_K",
        "runtime": build.strip(),
        "configuration": config,
        "prompt_sha256": hashlib.sha256(PROMPT.encode("utf-8")).hexdigest(),
        "load_ms": round(load_ms, 2),
        "peak_working_set_mib": peak_ram,
        "vram_samples": {"before_load": before_load, "after_load": after_load, "after_batch": after_batch},
        "valid_json_object": sum(row["valid_json_object"] for row in rows),
        "exact_match": sum(row["exact_match"] for row in rows),
        "first_request_ms": rows[0]["elapsed_ms"],
        "latency": latency([row["elapsed_ms"] for row in rows]),
        "latency_after_first_request": latency([row["elapsed_ms"] for row in rows[1:]]),
        "cases": rows,
    }


def run_e5(cases, model_dir):
    import numpy as np
    import onnxruntime as ort
    from tokenizers import Tokenizer, __version__ as tokenizers_version

    model = model_dir / "model_qint8_avx512_vnni.onnx"
    tokenizer_file = model_dir / "tokenizer.json"
    fingerprints = {
        path.name: check_checksum(path, MODEL_CHECKSUMS[path.name]) for path in (model, tokenizer_file)
    }
    started = time.perf_counter()
    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    session = ort.InferenceSession(str(model), options, providers=["CPUExecutionProvider"])
    tokenizer = Tokenizer.from_file(str(tokenizer_file))
    tokenizer.no_truncation()
    tokenizer.no_padding()
    load_ms = (time.perf_counter() - started) * 1000
    inputs = {item.name for item in session.get_inputs()}

    def embed(text):
        started = time.perf_counter()
        encoding = tokenizer.encode(text)
        if not 1 <= len(encoding.ids) <= 512:
            raise ValueError("Đầu vào E5 vượt giới hạn 512 token hoặc rỗng")
        values = {
            "input_ids": encoding.ids,
            "attention_mask": encoding.attention_mask,
            "token_type_ids": encoding.type_ids,
        }
        feed = {name: np.asarray([values[name]], dtype=np.int64) for name in inputs}
        hidden = session.run(["last_hidden_state"], feed)[0][0]
        vector = np.average(hidden, axis=0, weights=encoding.attention_mask)
        norm = np.linalg.norm(vector)
        if vector.shape != (768,) or not np.isfinite(norm) or norm == 0:
            raise ValueError(f"Vector embedding không hợp lệ: {vector.shape}, norm={norm}")
        return vector / norm, len(encoding.ids), (time.perf_counter() - started) * 1000

    passages = [embed("passage: " + case["input"]) for case in cases]
    queries = [
        embed(f"query: {case['expected']['person']} thi đấu cho {case['expected']['club']} khi nào?")
        for case in cases
    ]
    similarities = np.stack([vector for vector, _, _ in queries]) @ np.stack(
        [vector for vector, _, _ in passages]
    ).T
    matching_ranks = [
        int(np.where(np.argsort(-scores, kind="stable") == index)[0][0]) + 1
        for index, scores in enumerate(similarities)
    ]
    return {
        "model": "intfloat/multilingual-e5-base",
        "revision": "d128750597153bb5987e10b1c3493a34e5a4502a",
        "files_sha256": fingerprints,
        "runtime": f"ONNX Runtime {ort.__version__} CPU / tokenizers {tokenizers_version}",
        "configuration": {
            "pooling": "masked_mean", "normalize": "L2", "dimension": 768,
            "token_limit": 512, "threads": 4, "batch_size": 1,
            "passage_prefix": "passage: ", "query_prefix": "query: ",
        },
        "load_ms": round(load_ms, 2),
        "peak_working_set_mib": peak_working_set_mib(os.getpid()),
        "passage_count": len(passages),
        "query_count": len(queries),
        "passage_latency": latency([elapsed for _, _, elapsed in passages]),
        "query_latency": latency([elapsed for _, _, elapsed in queries]),
        "paired_query_top_1": matching_ranks.count(1),
        "paired_query_top_5": sum(rank <= 5 for rank in matching_ranks),
        "cases": [
            {"edge_id": case["edge_id"], "passage_tokens": passage[1], "query_tokens": query[1], "rank": rank}
            for case, passage, query, rank in zip(cases, passages, queries, matching_ranks, strict=True)
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pages", required=True, type=Path, help="Thư mục bản chụp Wikipedia cục bộ")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check-only", action="store_true")
    mode.add_argument("--llama-server", type=Path)
    mode.add_argument("--e5-dir", type=Path)
    parser.add_argument("--qwen-model", type=Path)
    parser.add_argument("--llama-device", default="none")
    parser.add_argument("--gpu-layers", type=int, default=0)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.llama_server and not args.qwen_model:
        parser.error("--llama-server yêu cầu --qwen-model")
    if not args.check_only and args.output is None:
        parser.error("Lượt đo mô hình yêu cầu --output")

    fingerprints, cases = load_cases(args.pages)
    report = {
        "platform": platform.platform(), "python": platform.python_version(),
        "baseline_sha256": fingerprints, "development_cases_sha256": checksum(CASES),
        "development_cases": len(cases),
    }
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.llama_server:
        report["qwen"] = run_qwen(cases, args)
    elif args.e5_dir:
        report["e5"] = run_e5(cases, args.e5_dir)
    if args.output:
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    summary = {key: value for key, value in report.items() if key not in ("qwen", "e5")}
    for model in ("qwen", "e5"):
        if model in report:
            summary[model] = {key: value for key, value in report[model].items() if key != "cases"}
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
