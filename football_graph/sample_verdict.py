"""Create reproducible, status-stratified samples for human review."""
import argparse
import csv
import random
from collections import defaultdict
from pathlib import Path

if __package__:
    from .wilson import wilson_sample_size
else:
    from wilson import wilson_sample_size


HERE = Path(__file__).resolve().parent
INPUTS = (
    ("vn_football_nodes_clean.csv", "node", "node_status"),
    ("vn_football_edges_clean.csv", "relationship", "evidence_status"),
)
VERDICT_COLUMN = "Human_Verdict"


def stratified_sample_csv(
    source,
    destination,
    record_type,
    stratum_field,
    target_sample_size,
    seed,
    confidence_level,
    margin_of_error,
    rng,
):
    with source.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if not reader.fieldnames:
            raise ValueError(f"CSV has no header: {source}")
        if stratum_field not in reader.fieldnames:
            raise ValueError(f"Missing stratum column {stratum_field}: {source}")
        if VERDICT_COLUMN in reader.fieldnames:
            raise ValueError(f"Source already contains {VERDICT_COLUMN}: {source}")
        source_fields = reader.fieldnames
        groups = defaultdict(list)
        for row in reader:
            groups[row[stratum_field]].append(row)

    fieldnames = [*source_fields, VERDICT_COLUMN]
    manifest = []
    selected_rows = []
    for status in sorted(groups, key=lambda value: (value is None, value or "")):
        population_size = len(groups[status])
        sample_size = min(target_sample_size, population_size)
        sampled = rng.sample(groups[status], sample_size)
        selected_rows.extend(sampled)
        manifest.append({
            "record_type": record_type,
            "source_csv": source.name,
            "stratum_field": stratum_field,
            "status": status if status is not None else "",
            "population_size": population_size,
            "sample_size": sample_size,
            "wilson_target_sample_size": target_sample_size,
            "confidence_level": confidence_level,
            "margin_of_error": margin_of_error,
            "seed": seed,
            "sampling_method": "census" if sample_size == population_size else "random",
        })

    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for row in selected_rows:
            writer.writerow({**row, VERDICT_COLUMN: ""})
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--confidence-level",
        type=float,
        default=0.95,
        help="Confidence level used for Wilson planning (default: 0.95)",
    )
    parser.add_argument(
        "--margin-of-error",
        type=float,
        default=0.10,
        help="Target Wilson margin of error per status, e.g. 0.10 (default: 0.10)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for reproducible samples (default: 42)",
    )
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=HERE / "cleaned_2026_11_09",
        help="Directory containing the cleaned node and edge CSVs",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=HERE / "verdict_sample",
        help="Directory for sampled CSVs and the sampling plan",
    )
    args = parser.parse_args()
    if not 0 < args.confidence_level < 1:
        parser.error("--confidence-level must be between 0 and 1")
    if not 0 < args.margin_of_error < 1:
        parser.error("--margin-of-error must be between 0 and 1")

    target_sample_size = wilson_sample_size(
        args.margin_of_error, args.confidence_level
    )
    rng = random.Random(args.seed)
    plan = []
    for filename, record_type, stratum_field in INPUTS:
        source = args.input_dir / filename
        destination = args.output_dir / filename.replace(
            "_clean.csv", "_verdict_sample.csv"
        )
        manifest = stratified_sample_csv(
            source=source,
            destination=destination,
            record_type=record_type,
            stratum_field=stratum_field,
            target_sample_size=target_sample_size,
            seed=args.seed,
            confidence_level=args.confidence_level,
            margin_of_error=args.margin_of_error,
            rng=rng,
        )
        plan.extend(manifest)
        print(f"Wrote {sum(row['sample_size'] for row in manifest)} rows to {destination}")

    plan_path = args.output_dir / "verdict_sampling_plan.csv"
    with plan_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(plan[0]))
        writer.writeheader()
        writer.writerows(plan)
    print(
        f"Wilson {args.confidence_level:.0%} plan: {target_sample_size} samples/status "
        f"for target margin ±{args.margin_of_error:.0%}; wrote {plan_path}"
    )


if __name__ == "__main__":
    main()
