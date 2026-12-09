"""Calculate per-status Wilson confidence intervals from reviewed samples."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path

if __package__:
    from .wilson import wilson_interval
else:
    from wilson import wilson_interval


HERE = Path(__file__).resolve().parent
SAMPLE_FILES = {
    "node": "vn_football_nodes_verdict_sample.csv",
    "relationship": "vn_football_edges_verdict_sample.csv",
}


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def score_samples(sample_dir, output_path):
    plan = read_csv(sample_dir / "verdict_sampling_plan.csv")
    reviewed = {}
    for record_type, filename in SAMPLE_FILES.items():
        rows = read_csv(sample_dir / filename)
        if not rows:
            raise ValueError(f"No sampled records found in {filename}")
        grouped = defaultdict(list)
        for row_number, row in enumerate(rows, start=2):
            verdict = row.get("Human_Verdict", "")
            if verdict not in {"0", "1"}:
                raise ValueError(
                    f"{filename}:{row_number}: Human_Verdict must be 0 or 1"
                )
            status_field = "node_status" if record_type == "node" else "evidence_status"
            if status_field not in row:
                raise ValueError(f"{filename}: missing stratum field {status_field}")
            grouped[row[status_field]].append(verdict)
        reviewed[record_type] = grouped

    planned_strata = {
        (row["record_type"], row["status"])
        for row in plan
    }
    for record_type, statuses in reviewed.items():
        unplanned = set(statuses) - {
            status for planned_type, status in planned_strata
            if planned_type == record_type
        }
        if unplanned:
            raise ValueError(f"Unplanned {record_type} status values: {sorted(unplanned)}")

    report = []
    for stratum in plan:
        record_type = stratum["record_type"]
        status = stratum["status"]
        values = reviewed[record_type].get(status, [])
        expected_count = int(stratum["sample_size"])
        if len(values) != expected_count:
            raise ValueError(
                f"{record_type} status {status!r}: plan has {expected_count} rows, "
                f"found {len(values)}"
            )
        successes = values.count("1")
        lower, upper = wilson_interval(
            successes,
            len(values),
            float(stratum["confidence_level"]),
        )
        report.append({
            "record_type": record_type,
            "stratum_field": stratum["stratum_field"],
            "status": status,
            "population_size": stratum["population_size"],
            "sample_size": len(values),
            "sampling_method": stratum["sampling_method"],
            "correct_count": successes,
            "incorrect_count": len(values) - successes,
            "observed_correct_rate": successes / len(values),
            "confidence_level": stratum["confidence_level"],
            "wilson_lower": lower,
            "wilson_upper": upper,
        })

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(report[0]))
        writer.writeheader()
        writer.writerows(report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=HERE / "verdict_sample",
        help="Directory containing reviewed samples and verdict_sampling_plan.csv",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=HERE / "verdict_sample" / "wilson_95_summary.csv",
        help="Output CSV for per-status Wilson intervals",
    )
    args = parser.parse_args()
    report = score_samples(args.input_dir, args.out)
    print(f"Wrote Wilson intervals for {len(report)} status strata to {args.out}")


if __name__ == "__main__":
    main()
