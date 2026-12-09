"""Compare every CSV-mapped node and relationship against Neo4j without writes."""
import argparse
import csv
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from neo4j import GraphDatabase
from neo4j import READ_ACCESS

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from analyze_clean import DATASET, NODE, graph_inputs


def safe_uri(uri):
    parsed = urlsplit(uri)
    host = parsed.hostname or ""
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"
    if parsed.port:
        host = f"{host}:{parsed.port}"
    return urlunsplit((parsed.scheme, host, "", "", ""))


def json_value(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def expected_node_labels(node):
    labels = [NODE, node["entity_type"]]
    if node["has_player_role"]:
        labels.append("Player")
    if node["has_coach_role"]:
        labels.append("Coach")
    return sorted(labels)


def report_row(
    *,
    uri,
    database,
    version,
    record_type,
    source_csv,
    record_id,
    expected,
    actual,
    result,
    mismatches,
    compared_fields,
):
    actual_properties = actual["properties"] if actual else {}
    all_properties = actual.get("all_properties", actual_properties) if actual else {}
    expected_fields = set(expected or {})
    ignored = expected_fields | {"dataset"}
    extra_properties = {
        key: value for key, value in all_properties.items() if key not in ignored
    }
    return {
        "dataset": DATASET,
        "neo4j_uri": safe_uri(uri),
        "neo4j_database": database,
        "neo4j_version": version,
        "record_type": record_type,
        "id": record_id if record_id is not None else "",
        "source_csv": source_csv,
        "comparison_result": result,
        "compared_fields": json_value(compared_fields),
        "mismatched_fields": json_value(mismatches),
        "csv_values_json": json_value(expected) if expected is not None else "",
        "neo4j_values_json": json_value(actual_properties) if actual else "",
        "neo4j_extra_properties_json": json_value(extra_properties) if actual else "",
        "neo4j_labels_json": json_value(actual["labels"]) if actual and "labels" in actual else "",
        "neo4j_endpoint_source": actual.get("source", "") if actual else "",
        "neo4j_endpoint_target": actual.get("target", "") if actual else "",
        "neo4j_endpoint_source_labels_json": json_value(actual["source_labels"]) if actual and "source_labels" in actual else "",
        "neo4j_endpoint_target_labels_json": json_value(actual["target_labels"]) if actual and "target_labels" in actual else "",
        "neo4j_relationship_type": actual.get("relationship_type", "") if actual else "",
        "neo4j_element_id": actual["element_id"] if actual else "",
    }


def compare_group(
    expected_records,
    actual_records,
    *,
    uri,
    database,
    version,
    record_type,
    source_csv,
    is_node,
    expected_nodes=None,
):
    actual_by_id = defaultdict(list)
    for record in actual_records:
        actual_by_id[record["properties"].get("id")].append(record)

    rows = []
    all_ids = set(expected_records) | set(actual_by_id)
    for record_id in sorted(all_ids, key=lambda value: (value is None, str(value))):
        expected = expected_records.get(record_id)
        actuals = actual_by_id.pop(record_id, [])
        if expected is None:
            for actual in actuals:
                rows.append(report_row(
                    uri=uri, database=database, version=version,
                    record_type=record_type, source_csv=source_csv, record_id=record_id,
                    expected=None, actual=actual, result="extra_in_neo4j",
                    mismatches=["not_in_csv"], compared_fields=[],
                ))
            continue
        if not actuals:
            rows.append(report_row(
                uri=uri, database=database, version=version,
                record_type=record_type, source_csv=source_csv, record_id=record_id,
                expected=expected, actual=None, result="missing_in_neo4j",
                mismatches=["record_missing"], compared_fields=list(expected),
            ))
            continue
        if len(actuals) > 1:
            for actual in actuals:
                rows.append(report_row(
                    uri=uri, database=database, version=version,
                    record_type=record_type, source_csv=source_csv, record_id=record_id,
                    expected=expected, actual=actual, result="duplicate_in_neo4j",
                    mismatches=["duplicate_id"], compared_fields=list(expected),
                ))
            continue

        actual = actuals[0]
        actual_properties = actual["properties"]
        actual["all_properties"] = actual_properties
        mismatches = [
            f"property:{field}"
            for field, value in expected.items()
            if actual_properties.get(field) != value
        ]
        compared_fields = [f"property:{field}" for field in expected]
        if is_node:
            actual["labels"] = sorted(actual["labels"])
            expected_labels = expected_node_labels(expected)
            compared_fields.append("labels")
            if actual["labels"] != expected_labels:
                mismatches.append("labels")
            actual["properties"] = {
                **{field: actual_properties.get(field) for field in expected},
                "labels": actual["labels"],
            }
        else:
            for field, expected_value, actual_value in (
                ("endpoint_source", expected["source"], actual["source"]),
                ("endpoint_target", expected["target"], actual["target"]),
                ("relationship_type", expected["relation"], actual["relationship_type"]),
            ):
                compared_fields.append(field)
                if actual_value != expected_value:
                    mismatches.append(field)
            for field, expected_id in (
                ("source_labels", expected["source"]),
                ("target_labels", expected["target"]),
            ):
                actual[field] = sorted(actual[field])
                compared_fields.append(field)
                expected_node = expected_nodes.get(expected_id) if expected_nodes else None
                if expected_node is None or actual[field] != expected_node_labels(expected_node):
                    mismatches.append(field)
            actual["properties"] = {
                **{field: actual_properties.get(field) for field in expected},
                "physical_source": actual["source"],
                "physical_target": actual["target"],
                "relationship_type": actual["relationship_type"],
            }
        rows.append(report_row(
            uri=uri, database=database, version=version,
            record_type=record_type, source_csv=source_csv, record_id=record_id,
            expected=expected, actual=actual,
            result="field_mismatch" if mismatches else "match",
            mismatches=mismatches, compared_fields=compared_fields,
        ))
    return rows


def query_records(session, query, **parameters):
    return [record.data() for record in session.run(query, **parameters)]


def compare_endpoint(driver, uri, database, nodes, edges):
    with driver.session(database=database, default_access_mode=READ_ACCESS) as session:
        component_rows = query_records(
            session,
            "CALL dbms.components() YIELD versions, edition "
            "RETURN versions[0] AS version, edition",
        )
        if not component_rows:
            raise RuntimeError("Neo4j did not return its component version")
        version = component_rows[0]["version"]
        node_records = query_records(
            session,
            "MATCH (n {dataset:$dataset}) "
            "RETURN elementId(n) AS element_id, properties(n) AS properties, labels(n) AS labels",
            dataset=DATASET,
        )
        edge_records = query_records(
            session,
            "MATCH (a)-[r {dataset:$dataset}]->(b) "
            "RETURN elementId(r) AS element_id, properties(r) AS properties, "
            "a.id AS source, b.id AS target, labels(a) AS source_labels, "
            "labels(b) AS target_labels, type(r) AS relationship_type",
            dataset=DATASET,
        )

    rows = compare_group(
        nodes,
        node_records,
        uri=uri,
        database=database,
        version=version,
        record_type="node",
        source_csv="vn_football_nodes_clean.csv",
        is_node=True,
    )
    rows.extend(compare_group(
        edges,
        edge_records,
        uri=uri,
        database=database,
        version=version,
        record_type="relationship",
        source_csv="vn_football_edges_clean.csv",
        is_node=False,
        expected_nodes=nodes,
    ))
    return rows


def write_report(path, rows):
    fields = list(rows[0]) if rows else []
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=HERE.parent / "cleaned_2026_11_09")
    parser.add_argument("--out", type=Path, default=HERE / "neo4j_csv_comparison.csv")
    parser.add_argument("--database", default="neo4j")
    parser.add_argument(
        "--uri",
        action="append",
        dest="uris",
        help="Neo4j Bolt URI; repeat to compare more than one endpoint (default: 127.0.0.1:7687)",
    )
    args = parser.parse_args()
    uris = args.uris or ["bolt://127.0.0.1:7687"]
    nodes, edges = graph_inputs(args.input)
    auth = (
        (os.getenv("NEO4J_USER", "neo4j"), os.environ["NEO4J_PASSWORD"])
        if os.getenv("NEO4J_PASSWORD")
        else None
    )
    all_rows = []
    for uri in uris:
        with GraphDatabase.driver(uri, auth=auth, max_transaction_retry_time=0) as driver:
            driver.verify_connectivity()
            rows = compare_endpoint(driver, uri, args.database, nodes, edges)
            all_rows.extend(rows)
        counts = Counter(row["comparison_result"] for row in rows)
        print(f"{safe_uri(uri)}: {dict(counts)}")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_report(args.out, all_rows)
    if any(row["comparison_result"] != "match" for row in all_rows):
        raise SystemExit(2)
    print(f"Wrote {len(all_rows)} record comparisons to {args.out}")


if __name__ == "__main__":
    main()
