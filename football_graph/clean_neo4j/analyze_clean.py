"""Import the cleaned graph, verify it, and export reproducible analyses."""
import argparse
import csv
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
VENDOR = HERE.parent / "analysis_vendor"
if VENDOR.is_dir():
    sys.path.insert(0, str(VENDOR))

import networkx as nx

DATASET = "vn_football_clean_20261109"
SUPPORTED = "infobox_source_supported"
NODE = "VNFootballClean"


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def write_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def graph_inputs(folder):
    nodes = {}
    for row in read_csv(folder / "vn_football_nodes_clean.csv"):
        id_ = row["Id"]
        if id_ in nodes:
            raise ValueError(f"Duplicate node {id_}")
        player, coach = (row[key] == "true" for key in ("has_player_role", "has_coach_role"))
        nodes[id_] = {
            "id": id_, "name": row["Label"], "entity_type": row["entity_type"],
            "has_player_role": player, "has_coach_role": coach,
            "wikipedia": row["Wikipedia_URL"], "node_status": row["node_status"],
            "original_node_ids": row["original_node_ids"].split(";"),
            "is_isolated": row["is_isolated"] == "true",
        }
    edges = {}
    for row in read_csv(folder / "vn_football_edges_clean.csv"):
        id_, a, b, relation = (row[k] for k in ("Id", "Source", "Target", "relation"))
        if id_ in edges or a == b or a not in nodes or b not in nodes:
            raise ValueError(f"Invalid edge {id_}")
        if not re.fullmatch(r"[A-Z][A-Z_0-9]*", relation):
            raise ValueError(f"Invalid relation type {relation}")
        directed = row["Type"] == "Directed"
        if directed != (relation != "TEAMMATE_AT_CLUB"):
            raise ValueError(f"Inconsistent edge direction {id_}")
        edges[id_] = {
            "id": id_, "source": a, "target": b, "relation": relation,
            "directed": directed, "original_relation": row["original_relation"],
            "original_edge_ids": row["original_edge_ids"].split(";"),
            "evidence_status": row["evidence_status"], "review_reason": row["review_reason"],
            "evidence_url": row["evidence_url"], "time_status": row["time_status"],
            "start_time": row["start_time"], "end_time": row["end_time"],
        }
    return nodes, edges


def import_graph(run, nodes, edges):
    run(f"CREATE CONSTRAINT vn_football_clean_id IF NOT EXISTS FOR (n:{NODE}) REQUIRE (n.dataset,n.id) IS UNIQUE")
    grouped = defaultdict(list)
    for node in nodes.values():
        kind = node["entity_type"]
        if kind not in {"Person", "Club", "NationalTeam"}:
            raise ValueError(f"Invalid node type {kind}")
        labels = [kind]
        if node["has_player_role"]:
            labels.append("Player")
        if node["has_coach_role"]:
            labels.append("Coach")
        grouped[":".join(labels)].append(node)
    for labels, rows in grouped.items():
        run(f"""UNWIND $rows AS row
             MERGE (n:{NODE} {{dataset:$dataset,id:row.id}})
             SET n += row, n:{labels}""", rows=rows)
    grouped.clear()
    for edge in edges.values():
        grouped[edge["relation"]].append(edge)
    for relation, rows in grouped.items():
        for offset in range(0, len(rows), 750):
            run(f"""UNWIND $rows AS row
                 MATCH (a:{NODE} {{dataset:$dataset,id:row.source}})
                 MATCH (b:{NODE} {{dataset:$dataset,id:row.target}})
                 MERGE (a)-[r:{relation} {{dataset:$dataset,id:row.id}}]->(b)
                 SET r += row""", rows=rows[offset:offset + 750])
    actual_nodes = {
        row["p"]["id"]: {k: row["p"][k] for k in nodes[row["p"]["id"]]}
        for row in run(f"MATCH (n:{NODE} {{dataset:$dataset}}) RETURN properties(n) AS p")
    }
    actual_edges = {}
    for row in run(f"""MATCH (a:{NODE} {{dataset:$dataset}})-[r {{dataset:$dataset}}]->(b:{NODE} {{dataset:$dataset}})
                       RETURN properties(r) AS p,a.id AS source,b.id AS target,type(r) AS relation"""):
        p = row["p"]
        id_ = p["id"]
        if id_ in actual_edges or any(p[k] != row[k] for k in ("source", "target", "relation")):
            raise RuntimeError(f"Invalid relationship in Neo4j: {id_}")
        actual_edges[id_] = {k: p[k] for k in edges[id_]}
    if actual_nodes != nodes or actual_edges != edges:
        raise RuntimeError("Neo4j data differs from the two CSVs")
    return actual_nodes, actual_edges


def ordered_groups(groups):
    return sorted(groups, key=lambda group: (-len(group), min(group)))


def analyze(nodes, edges):
    directed = nx.DiGraph()
    directed.add_nodes_from(nodes)
    for edge in edges.values():
        a, b = edge["source"], edge["target"]
        directed.add_edge(a, b)
        if not edge["directed"]:
            directed.add_edge(b, a)
    graph = directed.to_undirected()
    components = ordered_groups(nx.connected_components(graph))
    communities = ordered_groups(nx.community.louvain_communities(graph, seed=42, weight=None))
    component = {n: i + 1 for i, group in enumerate(components) for n in group}
    community = {n: i + 1 for i, group in enumerate(communities) for n in group}
    page = nx.pagerank(directed, alpha=.85, weight=None, tol=1e-12)
    between = nx.betweenness_centrality(graph, normalized=True, weight=None)
    close = nx.closeness_centrality(graph)
    core = nx.core_number(graph)
    metrics = []
    for id_, n in nodes.items():
        kind = n["entity_type"]
        if kind == "Person":
            kind = "Cầu thủ & HLV" if n["has_player_role"] and n["has_coach_role"] else (
                "Cầu thủ" if n["has_player_role"] else "HLV"
            )
        else:
            kind = {"Club": "CLB", "NationalTeam": "Đội tuyển"}[kind]
        metrics.append(dict(id=id_, name=n["name"], type=kind, wikipedia=n["wikipedia"],
                            degree=graph.degree(id_), in_degree=directed.in_degree(id_),
                            out_degree=directed.out_degree(id_), pagerank=page[id_],
                            betweenness=between[id_], closeness=close[id_], kcore=core[id_],
                            component=component[id_], community=community[id_]))
    largest = graph.subgraph(components[0])
    distance_max = distance_total = 0
    for _, distances in nx.all_pairs_shortest_path_length(largest):
        distance_max = max(distance_max, max(distances.values()))
        distance_total += sum(distances.values())
    supported = nx.Graph()
    supported.add_edges_from((e["source"], e["target"]) for e in edges.values()
                             if e["evidence_status"] == SUPPORTED)
    stats = dict(
        nodes=len(nodes), raw_edges=len(edges), directed_unique_pairs=directed.number_of_edges(),
        undirected_unique_pairs=graph.number_of_edges(), density_undirected=nx.density(graph),
        mean_degree=2 * graph.number_of_edges() / len(graph), weak_components=len(components),
        component_sizes=[len(g) for g in components], isolates=nx.number_of_isolates(graph),
        average_clustering=nx.average_clustering(graph), transitivity=nx.transitivity(graph),
        largest_component_diameter=distance_max,
        largest_component_mean_distance=distance_total / (len(largest) * (len(largest) - 1)),
        louvain_communities=len(communities), community_sizes=[len(g) for g in communities],
        modularity=nx.community.modularity(graph, communities, weight=None), max_kcore=max(core.values()),
        node_types=dict(Counter(n["type"] for n in metrics)),
        relationship_types=dict(Counter(e["relation"] for e in edges.values())),
        evidence_status=dict(Counter(e["evidence_status"] for e in edges.values())),
        supported_nodes=len(supported), supported_components=nx.number_connected_components(supported),
        supported_largest=max(map(len, nx.connected_components(supported)), default=0),
    )
    pos = nx.spring_layout(largest, seed=42, iterations=110, weight=None)
    outside = sorted(set(graph) - set(largest))
    for i, id_ in enumerate(outside):
        pos[id_] = (-.95 + 1.9 * i / max(1, len(outside) - 1), -1.02)
    return metrics, stats, pos


def export_viewer(path, metrics, stats, pos, edges):
    template_path = HERE / "viewer_template.html"
    if not template_path.exists():
        template_path = HERE.parent / "network_analysis" / template_path.name
    template = template_path.read_text(encoding="utf-8")
    template = template.replace('<button id="reset">', '<label>Bằng chứng <select id="evidence"><option value="">Tất cả</option><option value="infobox_source_supported">Khớp Infobox</option></select></label><button id="reset">')
    template = template.replace('const colors=', 'const evidenceFilter=()=>$(\'evidence\').value;\nconst colors=')
    template = template.replace('(!rel||e.relation===rel)&&ids', '(!rel||e.relation===rel)&&(!evidenceFilter()||e.evidence_status===evidenceFilter())&&ids')
    template = template.replace('if(rel){ids=', 'if(rel||evidenceFilter()){ids=')
    template = template.replace("&&(!$('relation').value||e.relation===$('relation').value)", "&&(!$('relation').value||e.relation===$('relation').value)&&(!evidenceFilter()||e.evidence_status===evidenceFilter())")
    template = template.replace(" → ${byId.get(e.target).name}: ${e.relation}", " ${e.directed?'→':'—'} ${byId.get(e.target).name}: ${e.relation} · ${e.evidence_status}")
    template = template.replace("$('reset').onclick", "$('evidence').onchange=()=>{update();if(selected)select(selected)};$('reset').onclick")
    template = template.replace("$('relation').value='';scale", "$('relation').value='';$('evidence').value='';scale")
    template = re.sub(r'<p id="fallback">.*?</p>', '<p id="fallback">Bố cục và điểm dùng toàn mạng. Bộ lọc chỉ đổi phần hiển thị. Mỗi đường trên sơ đồ biểu diễn một cặp nút, xem hướng và loại cạnh ở khung chi tiết.</p>', template)
    data = {
        "stats": {**stats, "community_sizes": [0, *stats["community_sizes"]]},
        "nodes": [{**m, "x": round(float(pos[m["id"]][0]), 5),
                   "y": round(float(-pos[m["id"]][1]), 5)} for m in metrics],
        "edges": [{k: e[k] for k in ("id", "source", "target", "relation", "directed", "evidence_status")}
                  for e in edges.values()],
    }
    template = template.replace('for(let i=0;i<data.stats.louvain_communities;i++)', 'for(let i=1;i<=data.stats.louvain_communities;i++)')
    path.write_text(template.replace("__GRAPH_DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/")), encoding="utf-8")


@contextmanager
def cypher_runner(args):
    if args.store is None:
        from neo4j import GraphDatabase

        auth = (os.getenv("NEO4J_USER", "neo4j"), os.environ["NEO4J_PASSWORD"]) if os.getenv("NEO4J_PASSWORD") else None
        with GraphDatabase.driver(args.uri, auth=auth, max_transaction_retry_time=0) as driver:
            def run(query, **parameters):
                return driver.execute_query(query, database_=args.database, dataset=DATASET, **parameters).records

            yield run
        return
    if args.neo4j_lib is None:
        raise ValueError("--store requires --neo4j-lib")
    command = [args.java, "--add-opens=java.base/java.nio=ALL-UNNAMED",
               "--add-opens=java.base/java.io=ALL-UNNAMED", "--enable-native-access=ALL-UNNAMED",
               "-cp", str(args.neo4j_lib.resolve() / "*"), "EmbeddedCypher.java"]
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True, encoding="utf-8", cwd=HERE) as process:
        def send(data):
            process.stdin.write(json.dumps(data) + "\n")
            process.stdin.flush()

        def run(query, **parameters):
            send({"query": query, "parameters": {"dataset": DATASET, **parameters}})
            line = process.stdout.readline()
            if not line:
                raise RuntimeError("Embedded Neo4j exited without a result")
            response = json.loads(line)
            if "error" in response:
                raise RuntimeError(response["error"])
            return response["records"]

        try:
            send({"store": str(args.store.resolve()), "database": args.database})
            yield run
        finally:
            process.stdin.close()
            process.wait(timeout=45)


def main():
    parser = argparse.ArgumentParser()
    default_input = HERE if (HERE / "vn_football_nodes_clean.csv").exists() else HERE.parent / "cleaned_2026_11_09"
    parser.add_argument("--input", type=Path, default=default_input)
    parser.add_argument("--out", type=Path, default=HERE)
    parser.add_argument("--uri", default="bolt://127.0.0.1:7687")
    parser.add_argument("--database", default="neo4j")
    parser.add_argument("--store", type=Path, help="Open an embedded Neo4j home directory instead of Bolt")
    parser.add_argument("--neo4j-lib", type=Path, help="Neo4j distribution lib directory for embedded mode")
    parser.add_argument("--java", default="java", help="Java 21 JDK executable for embedded mode")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    nodes, edges = graph_inputs(args.input)
    with cypher_runner(args) as run:
        print("Importing and verifying Neo4j...", flush=True)
        nodes, edges = import_graph(run, nodes, edges)
        print("Computing NetworkX algorithms from verified Neo4j records...", flush=True)
        metrics, stats, pos = analyze(nodes, edges)
        scores = [{k: m[k] for k in ("id", "degree", "in_degree", "out_degree", "pagerank", "betweenness",
                                    "closeness", "kcore", "component", "community")} for m in metrics]
        for row in scores:
            row["metrics_engine"] = f"NetworkX {nx.__version__}"
        run(f"UNWIND $rows AS row MATCH (n:{NODE} {{dataset:$dataset,id:row.id}}) SET n += row", rows=scores)
        stored = {r["id"]: r["pagerank"] for r in run(f"MATCH (n:{NODE} {{dataset:$dataset}}) RETURN n.id AS id,n.pagerank AS pagerank")}
        if stored != {m["id"]: m["pagerank"] for m in metrics}:
            raise RuntimeError("PageRank values failed database verification")
        stats["neo4j"] = dict(run("CALL dbms.components() YIELD versions, edition RETURN versions[0] AS version,edition")[0])
        stats["neo4j"]["mode"] = "embedded" if args.store else "bolt"
        stats["cypher_relationship_counts"] = {r["relation"]: r["count"] for r in run(
            f"MATCH (a:{NODE} {{dataset:$dataset}})-[r {{dataset:$dataset}}]->(b:{NODE} {{dataset:$dataset}}) RETURN type(r) AS relation,count(*) AS count")}
        assert stats["cypher_relationship_counts"] == stats["relationship_types"]
        stats["neo4j_shortest_path"] = [dict(r) for r in run(f"""
            MATCH (a:{NODE} {{dataset:$dataset,id:'P00001'}}),(b:{NODE} {{dataset:$dataset,id:'P00006'}})
            MATCH p=shortestPath((a)-[*..12]-(b))
            WHERE all(r IN relationships(p) WHERE r.dataset=$dataset)
            RETURN [n IN nodes(p) | n.name] AS nodes, [r IN relationships(p) | type(r)] AS relations,
                   length(p) AS hops""")]
        stats["algorithm_engine"] = f"NetworkX {nx.__version__}"
        stats["verified_against_csv"] = True
    metrics.sort(key=lambda m: (-m["pagerank"], m["id"]))
    write_csv(args.out / "node_metrics.csv", metrics)
    (args.out / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    export_viewer(args.out / "vn_football_network.html", metrics, stats, pos, edges)
    print(json.dumps(stats, ensure_ascii=True))


if __name__ == "__main__":
    main()
