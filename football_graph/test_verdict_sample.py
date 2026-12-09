import csv
import random
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from football_graph.score_verdict_sample import score_samples
from football_graph.sample_verdict import stratified_sample_csv
from football_graph.wilson import wilson_interval, wilson_sample_size


class VerdictSampleTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)
        self.source = self.root / "source.csv"
        with self.source.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=["Id", "node_status"])
            writer.writeheader()
            writer.writerows(
                [
                    {"Id": str(index), "node_status": "common"}
                    for index in range(10)
                ]
                + [
                    {"Id": f"rare-{index}", "node_status": "rare"}
                    for index in range(2)
                ]
            )

    def read_rows(self, path):
        with path.open(encoding="utf-8-sig", newline="") as file:
            return list(csv.DictReader(file))

    def sample(self, destination, seed):
        return stratified_sample_csv(
            source=self.source,
            destination=destination,
            record_type="node",
            stratum_field="node_status",
            target_sample_size=4,
            seed=seed,
            confidence_level=0.95,
            margin_of_error=0.10,
            rng=random.Random(seed),
        )

    def test_each_stratum_is_sampled_and_small_stratum_is_censused(self):
        destination = self.root / "sample.csv"

        manifest = self.sample(destination, 17)
        rows = self.read_rows(destination)
        counts = Counter(row["node_status"] for row in rows)

        self.assertEqual(counts, {"common": 4, "rare": 2})
        self.assertTrue(all(row["Human_Verdict"] == "" for row in rows))
        self.assertEqual(
            {row["status"]: row["sampling_method"] for row in manifest},
            {"common": "random", "rare": "census"},
        )
        self.assertEqual(
            {row["status"]: row["population_size"] for row in manifest},
            {"common": 10, "rare": 2},
        )

    def test_seed_reproduces_selection(self):
        first = self.root / "first.csv"
        second = self.root / "second.csv"

        self.sample(first, 23)
        self.sample(second, 23)

        self.assertEqual(self.read_rows(first), self.read_rows(second))

    def test_wilson_sample_target_and_interval(self):
        self.assertEqual(wilson_sample_size(0.10, 0.95), 97)
        lower, upper = wilson_interval(50, 100, 0.95)
        self.assertLess(lower, 0.5)
        self.assertGreater(upper, 0.5)
        self.assertLess(upper - lower, 0.20)

    def test_scoring_outputs_per_status_wilson_intervals(self):
        sample_dir = self.root / "reviewed"
        sample_dir.mkdir()
        plan_fields = [
            "record_type", "source_csv", "stratum_field", "status",
            "population_size", "sample_size", "wilson_target_sample_size",
            "confidence_level", "margin_of_error", "seed", "sampling_method",
        ]
        plan = [
            {
                "record_type": "node",
                "source_csv": "vn_football_nodes_clean.csv",
                "stratum_field": "node_status",
                "status": "common",
                "population_size": "10",
                "sample_size": "3",
                "wilson_target_sample_size": "97",
                "confidence_level": "0.95",
                "margin_of_error": "0.1",
                "seed": "42",
                "sampling_method": "random",
            },
            {
                "record_type": "relationship",
                "source_csv": "vn_football_edges_clean.csv",
                "stratum_field": "evidence_status",
                "status": "supported",
                "population_size": "2",
                "sample_size": "2",
                "wilson_target_sample_size": "97",
                "confidence_level": "0.95",
                "margin_of_error": "0.1",
                "seed": "42",
                "sampling_method": "census",
            },
        ]
        with (sample_dir / "verdict_sampling_plan.csv").open(
            "w", encoding="utf-8", newline=""
        ) as file:
            writer = csv.DictWriter(file, fieldnames=plan_fields)
            writer.writeheader()
            writer.writerows(plan)
        samples = {
            "vn_football_nodes_verdict_sample.csv": (
                "node_status", [{"node_status": "common", "Human_Verdict": verdict}
                                for verdict in ("1", "1", "0")]
            ),
            "vn_football_edges_verdict_sample.csv": (
                "evidence_status",
                [{"evidence_status": "supported", "Human_Verdict": verdict}
                 for verdict in ("1", "0")]
            ),
        }
        for filename, (status_field, rows) in samples.items():
            with (sample_dir / filename).open("w", encoding="utf-8", newline="") as file:
                writer = csv.DictWriter(file, fieldnames=[status_field, "Human_Verdict"])
                writer.writeheader()
                writer.writerows(rows)

        report = score_samples(sample_dir, sample_dir / "summary.csv")

        self.assertEqual([row["correct_count"] for row in report], [2, 1])
        self.assertTrue(all(row["wilson_lower"] < row["wilson_upper"] for row in report))


if __name__ == "__main__":
    unittest.main()
