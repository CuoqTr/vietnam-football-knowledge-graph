import re
import unicodedata
from urllib.parse import urlparse

from neo4j import GraphDatabase

from .temporal import timeline_statement


DATASET = "vn_football_clean_20261109"
CAREER_RELATIONS = [
    "PLAYED_FOR",
    "LOANED_TO",
    "YOUTH_TRAINED_AT",
    "NATIONAL_TEAM_AFFILIATION",
    "NATIONAL_TEAM_MEMBER",
    "HEAD_COACH_OF",
    "ASSISTANT_COACH_OF",
    "YOUTH_COACH_OF",
]
PLAYER_RELATIONS = ["PLAYED_FOR", "LOANED_TO"]
COACH_RELATIONS = ["HEAD_COACH_OF", "ASSISTANT_COACH_OF", "YOUTH_COACH_OF"]
VIETNAM_TEAM_ALIASES = {
    "vietnam", "dtvietnam", "dtqgvietnam", "doituyenvietnam", "doituyenquocgiavietnam", "doituyenbongdavietnam",
}


def compact_node(node):
    keys = (
        "id", "name", "entity_type", "has_player_role", "has_coach_role",
        "wikipedia", "Wikipedia_URL", "node_status", "degree", "pagerank",
        "betweenness", "community",
    )
    return {key: node[key] for key in keys if key in node}


def compact_relationship(properties):
    keys = (
        "id", "evidence_status", "review_reason", "evidence_url",
        "start_time", "end_time", "time_status", "directed", "source", "target",
    )
    return {key: properties[key] for key in keys if key in properties}


def render_graph_answer(intent, evidence, visible_limit=12):
    if not evidence:
        messages = {
            "players_for_both_clubs": "Chưa có hồ sơ kèm nguồn cho thấy cùng một cầu thủ từng thi đấu cho hai CLB trong phạm vi được hỏi.",
            "path": "No path of four relationships or fewer was found between those graph entries.",
            "shared_clubs": "No shared-club records were found for those two graph entries.",
            "players_at_club": "No player or loan records were found for that club in the graph.",
            "played_for": "No club playing or loan records were found for that graph entry.",
            "coaches_for": "No coaching records were found for that team or club in the graph.",
            "career": "No career relationships were found for that graph entry.",
            "connections": "No connected relationships were found for that graph entry.",
            "entity": "No matching graph entry was found. Try a fuller name.",
        }
        return messages.get(intent, "No matching graph records were found.")

    if intent == "players_for_both_clubs":
        names = list(dict.fromkeys(item["nodes"][1]["name"] for item in evidence))
        left, _, right = evidence[0]["nodes"]
        shown = ", ".join(names[:visible_limit])
        return (
            f"Một số cầu thủ có hồ sơ thi đấu cho cả {left['name']} và {right['name']}: {shown}. "
            "Kết quả dựa trên các bản ghi Neo4j có liên kết tới Wikipedia."
        )

    if intent == "entity":
        entity = evidence[0]["entity"]
        details = [entity.get("entity_type", "Entity")]
        if entity.get("has_player_role"):
            details.append("player")
        if entity.get("has_coach_role"):
            details.append("coach")
        return f"Graph entry: {entity['name']} ({', '.join(details)})."

    if intent == "path":
        path = evidence[0]
        nodes = path["nodes"]
        parts = [nodes[0].get("name", "Unknown")]
        for relation, node in zip(path["relations"], nodes[1:]):
            parts.extend((f"--[{relation}]--", node.get("name", "Unknown")))
        return f"Graph path ({len(path['edges'])} relationships): {' '.join(parts)}."

    if intent == "shared_clubs":
        clubs = list(dict.fromkeys(item["club"]["name"] for item in evidence))
        shown = clubs[:visible_limit]
        suffix = f" Showing {len(shown)} of {len(clubs)}." if len(clubs) > visible_limit else ""
        return f"Shared club records: {', '.join(shown)}.{suffix}"

    count = len(evidence)
    noun = {
        "career": "career relationships",
        "played_for": "club playing/loan relationships",
        "players_at_club": "player/loan relationships",
        "coaches_for": "coaching relationships",
        "connections": "connected relationships",
    }.get(intent, "graph relationships")
    suffix = f" Showing the first {visible_limit}." if count > visible_limit else ""
    return f"Found {count} {noun}. The cards below show the records and their evidence status.{suffix}"


def normalize_entity_name(value):
    value = unicodedata.normalize("NFD", value.casefold())
    value = "".join(char for char in value if not unicodedata.combining(char)).replace("đ", "d")
    value = re.sub(r"[^a-z0-9]+", " ", value)
    value = re.sub(r"\b(cau lac bo(?: bong da)?|football club|f c)\b", " ", value)
    tokens = [token for token in value.split() if token not in {"fc", "clb", "football", "club"}]
    return "".join(tokens)


class GraphRepository:
    def __init__(self, uri, user, password, database):
        auth = (user, password) if password else None
        self.driver = GraphDatabase.driver(uri, auth=auth)
        self.database = database

    def close(self):
        self.driver.close()

    def verify(self):
        self.driver.verify_connectivity()

    def counts(self):
        rows = self._read(
            """
            MATCH (n:VNFootballClean {dataset: $dataset})
            WITH count(n) AS nodes
            OPTIONAL MATCH (:VNFootballClean {dataset: $dataset})-[r]->
                           (:VNFootballClean {dataset: $dataset})
            RETURN nodes, count(r) AS relationships
            """
        )
        return rows[0]

    def _read(self, query, **parameters):
        with self.driver.session(database=self.database) as session:
            return session.execute_read(
                lambda tx: list(tx.run(query, dataset=DATASET, **parameters))
            )

    def network_overview(self):
        rows = self._read(
            """
            CALL () {
                MATCH (n:VNFootballClean {dataset: $dataset})
                RETURN collect(n {.id, .name, .entity_type}) AS nodes
            }
            CALL () {
                MATCH (a:VNFootballClean {dataset: $dataset})-[r {dataset: $dataset}]->
                      (b:VNFootballClean {dataset: $dataset})
                RETURN collect(r {.id, .directed, .start_time, .end_time, .evidence_status, .evidence_url,
                                   source: a.id, target: b.id, relation: type(r)}) AS edges
            }
            RETURN nodes, edges
            """,
        )
        return rows[0]

    def node_profile(self, node_id, relation, offset, limit):
        rows = self._read(
            """
            MATCH (n:VNFootballClean {dataset: $dataset, id: $id})
            CALL (n) {
                MATCH (n)-[r {dataset: $dataset}]-(m:VNFootballClean {dataset: $dataset})
                WITH type(r) AS relation, count(DISTINCT r) AS total
                ORDER BY relation
                RETURN collect({relation: relation, total: total}) AS groups
            }
            CALL (n) {
                MATCH (n)-[r {dataset: $dataset}]-(m:VNFootballClean {dataset: $dataset})
                WHERE $relation IS NULL OR type(r) = $relation
                WITH DISTINCT r, m
                ORDER BY type(r), m.name, m.id, r.id
                SKIP $offset LIMIT $limit
                RETURN collect({node: properties(m), relation: type(r),
                                relationship: properties(r), outgoing: startNode(r).id = $id}) AS neighbors
            }
            RETURN properties(n) AS node, groups, neighbors
            """,
            id=node_id,
            relation=relation,
            offset=offset,
            limit=limit,
        )
        if not rows:
            return None
        row = rows[0]
        neighbors = []
        for neighbor in row["neighbors"]:
            relationship = neighbor["relationship"]
            direction = "outgoing" if neighbor["outgoing"] else "incoming"
            if relationship.get("directed") is False:
                direction = "undirected"
            neighbors.append({
                "node": compact_node(neighbor["node"]), "relation": neighbor["relation"],
                "direction": direction, "relationship": compact_relationship(relationship),
            })
        total = sum(group["total"] for group in row["groups"] if relation is None or group["relation"] == relation)
        return {
            "node": compact_node(row["node"]), "relation_counts": row["groups"], "neighbors": neighbors,
            "total": total, "next_offset": offset + len(neighbors) if offset + len(neighbors) < total else None,
        }

    def _find(self, name):
        rows = self._read(
            """
            MATCH (n:VNFootballClean {dataset: $dataset})
            WHERE n.id = $name
               OR toLower(n.name) = toLower($name)
               OR toLower(n.name) CONTAINS toLower($name)
            RETURN properties(n) AS node, labels(n) AS labels,
                   n.id = $name OR toLower(n.name) = toLower($name) AS exact
            ORDER BY exact DESC, n.name
            LIMIT 6
            """,
            name=name,
        )
        if any(row["exact"] for row in rows):
            return [
                {"node": compact_node(row["node"]), "labels": row["labels"], "exact": row["exact"]}
                for row in rows
            ]

        normalized_query = normalize_entity_name(name)
        if len(normalized_query) < 3:
            return [
                {"node": compact_node(row["node"]), "labels": row["labels"], "exact": row["exact"]}
                for row in rows
            ]
        all_nodes = self._read(
            """
            MATCH (n:VNFootballClean {dataset: $dataset})
            RETURN properties(n) AS node, labels(n) AS labels
            LIMIT 5000
            """
        )
        normalized_matches = []
        for row in all_nodes:
            normalized_name = normalize_entity_name(row["node"].get("name", ""))
            exact = normalized_name == normalized_query
            if exact or normalized_query in normalized_name:
                normalized_matches.append({
                    "node": compact_node(row["node"]),
                    "labels": row["labels"],
                    "exact": exact,
                })
        if normalized_matches:
            normalized_matches.sort(key=lambda item: (not item["exact"], item["node"].get("name", "").casefold()))
            return normalized_matches[:6]
        return [
            {"node": compact_node(row["node"]), "labels": row["labels"], "exact": row["exact"]}
            for row in rows
        ]

    @staticmethod
    def _choose(candidates, required_type=None):
        if required_type:
            candidates = [
                candidate for candidate in candidates
                if candidate["node"].get("entity_type") in (
                    required_type if isinstance(required_type, (set, tuple, list)) else {required_type}
                )
            ]
        exact = [candidate for candidate in candidates if candidate["exact"]]
        if len(exact) > 1:
            return None, exact[:5]
        if len(exact) == 1:
            return exact[0], []
        if len(candidates) == 1:
            return candidates[0], []
        return None, candidates[:5]

    def retrieve(self, plan):
        intent = plan["intent"]
        entity = plan["entity"]
        required_type = None
        if intent in {"career", "played_for", "shared_clubs"}:
            required_type = "Person"
        elif intent == "players_at_club":
            required_type = "Club"
        elif intent == "coaches_for":
            required_type = {"Club", "NationalTeam"}
            if normalize_entity_name(entity) in VIETNAM_TEAM_ALIASES:
                entity = "Đội tuyển bóng đá quốc gia Việt Nam"

        first_candidates = self._find(entity)
        first, options = self._choose(first_candidates, required_type)
        if not first:
            return {
                "evidence": [],
                "suggestions": [item["node"] for item in options],
                "suggestions_for": "entity" if options else None,
            }

        if intent in {"shared_clubs", "path"}:
            second_candidates = self._find(plan["second_entity"])
            second, options = self._choose(second_candidates, required_type)
            if not second:
                return {
                    "evidence": [],
                    "suggestions": [item["node"] for item in options],
                    "suggestions_for": "second_entity" if options else None,
                }
            if first["node"]["id"] == second["node"]["id"]:
                return {"evidence": [], "suggestions": [], "suggestions_for": None}
            return self._retrieve_pair(intent, first["node"], second["node"])

        if intent == "entity":
            node = first["node"]
            return {
                "evidence": [{
                    "kind": "entity",
                    "entity": node,
                    "labels": first["labels"],
                    "source_url": node.get("wikipedia") or node.get("Wikipedia_URL"),
                }],
                "suggestions": [],
                "suggestions_for": None,
            }

        if intent == "players_at_club":
            return self._retrieve_directed(
                """
                MATCH (p:VNFootballClean {dataset: $dataset})-[r]->
                      (c:VNFootballClean {dataset: $dataset, id: $id})
                WHERE p.entity_type = 'Person' AND type(r) IN $relations
                RETURN properties(p) AS source, properties(c) AS target,
                       type(r) AS relation, properties(r) AS relationship
                ORDER BY source.name
                LIMIT 40
                """,
                first["node"]["id"],
                PLAYER_RELATIONS,
            )

        if intent == "coaches_for":
            return self._retrieve_directed(
                """
                MATCH (p:VNFootballClean {dataset: $dataset})-[r]->
                      (c:VNFootballClean {dataset: $dataset, id: $id})
                WHERE p.entity_type = 'Person' AND type(r) IN $relations
                RETURN properties(p) AS source, properties(c) AS target,
                       type(r) AS relation, properties(r) AS relationship
                ORDER BY source.name
                LIMIT 40
                """,
                first["node"]["id"],
                COACH_RELATIONS,
            )

        relations = PLAYER_RELATIONS if intent == "played_for" else (
            CAREER_RELATIONS if intent == "career" else []
        )
        return self._retrieve_neighbors(first["node"]["id"], relations)

    def _retrieve_neighbors(self, node_id, relations):
        rows = self._read(
            """
            MATCH (n:VNFootballClean {dataset: $dataset, id: $id})-[r]-
                  (m:VNFootballClean {dataset: $dataset})
            WHERE size($relations) = 0 OR type(r) IN $relations
            RETURN properties(n) AS anchor, properties(m) AS other,
                   type(r) AS relation, startNode(r).id = n.id AS outgoing,
                   properties(r) AS relationship
            ORDER BY relation, other.name
            LIMIT 50
            """,
            id=node_id,
            relations=relations,
        )
        return {
            "evidence": [{
                "kind": "relationship",
                "source": compact_node(row["anchor"] if row["outgoing"] else row["other"]),
                "target": compact_node(row["other"] if row["outgoing"] else row["anchor"]),
                "relation": row["relation"],
                "relationship": compact_relationship(row["relationship"]),
            } for row in rows],
            "suggestions": [],
        }

    def _retrieve_directed(self, query, node_id, relations):
        rows = self._read(query, id=node_id, relations=relations)
        return {
            "evidence": [{
                "kind": "relationship",
                "source": compact_node(row["source"]),
                "target": compact_node(row["target"]),
                "relation": row["relation"],
                "relationship": compact_relationship(row["relationship"]),
            } for row in rows],
            "suggestions": [],
        }

    def timeline(self, question):
        ids = {}
        for name, mention, entity_type in (
            ("person", question.person, "Person"), ("club", question.club, "Club"),
        ):
            if not mention:
                continue
            chosen, options = self._choose(self._find(mention), entity_type)
            if not chosen:
                return {
                    "evidence": [], "suggestions": [item["node"] for item in options],
                    "suggestions_for": "entity" if name == "person" else "second_entity",
                    "missing_entity": True,
                }
            ids[name] = chosen["node"]["id"]
        rows = self._read(
            """
            MATCH (p:VNFootballClean {dataset:$dataset,entity_type:'Person'})-[r]->
                  (c:VNFootballClean {dataset:$dataset,entity_type:'Club'})
            WHERE r.dataset=$dataset AND type(r) IN $roles
              AND ($person IS NULL OR p.id=$person) AND ($club IS NULL OR c.id=$club)
              AND ($year IS NULL OR (toIntegerOrNull(r.start_time)<=$year AND toIntegerOrNull(r.end_time)>=$year))
            RETURN properties(p) AS source, properties(c) AS target,
                   type(r) AS relation, properties(r) AS relationship
            ORDER BY toIntegerOrNull(r.start_time) IS NULL, toIntegerOrNull(r.start_time), p.name,c.name,r.id
            LIMIT 13
            """,
            person=ids.get("person"), club=ids.get("club"), roles=list(question.roles), year=question.year,
        )
        evidence = [{
            "kind": "relationship", "source": compact_node(row["source"]), "target": compact_node(row["target"]),
            "relation": row["relation"], "relationship": compact_relationship(row["relationship"]),
        } for row in rows[:12]]
        return {"evidence": evidence, "suggestions": [], "suggestions_for": None, "truncated": len(rows) > 12}

    @staticmethod
    def render_timeline(result, year):
        if result.get("missing_entity"):
            return "Hãy chọn hoặc ghi rõ tên cầu thủ, HLV hay CLB cần tra cứu."
        if not result["evidence"]:
            if year:
                return f"Chưa có hồ sơ có đủ hai mốc thời gian bao gồm năm {year} cho câu hỏi này."
            return "Chưa có hồ sơ phù hợp với CLB và vai trò được hỏi."
        lines = [
            timeline_statement(item["source"]["name"], item["relation"], item["target"]["name"],
                               item["relationship"].get("start_time"), item["relationship"].get("end_time"))
            for item in result["evidence"]
        ]
        suffix = "\nKết quả hiển thị 12 bản ghi đầu." if result.get("truncated") else ""
        return "Theo hồ sơ trong Neo4j:\n" + "\n".join(dict.fromkeys(lines)) + suffix

    def players_for_both_clubs(self, first_id, second_id, year):
        rows = self._read(
            """
            MATCH (a:VNFootballClean {dataset: $dataset, id: $first_id, entity_type: 'Club'})
                  <-[ra:PLAYED_FOR]-(p:VNFootballClean {dataset: $dataset, entity_type: 'Person'})
                  -[rb:PLAYED_FOR]->(b:VNFootballClean {dataset: $dataset, id: $second_id, entity_type: 'Club'})
            WHERE a <> b AND all(r IN [ra, rb] WHERE r.dataset = $dataset
                AND r.evidence_status = 'infobox_source_supported'
                AND r.evidence_url =~ 'https://(vi|en)[.]wikipedia[.]org/w/index[.]php[?]oldid=[0-9]+'
                AND ($year IS NULL OR (toIntegerOrNull(r.start_time) <= $year AND toIntegerOrNull(r.end_time) >= $year)))
            WITH a, p, b, ra, rb ORDER BY ra.id, rb.id
            WITH a, p, b, head(collect([properties(ra), properties(rb)])) AS edges
            RETURN [properties(a), properties(p), properties(b)] AS nodes, edges,
                   ['PLAYED_FOR', 'PLAYED_FOR'] AS relations
            ORDER BY p.name, p.id
            LIMIT 12
            """,
            first_id=first_id, second_id=second_id, year=year,
        )
        return [self._compact_path(row) for row in rows]

    @staticmethod
    def _compact_path(row):
        return {
            "kind": "path",
            "nodes": [compact_node(node) for node in row["nodes"]],
            "edges": [compact_relationship(edge) for edge in row["edges"]],
            "relations": row["relations"],
        }

    def _retrieve_pair(self, intent, first, second):
        if intent == "shared_clubs":
            rows = self._read(
                """
                MATCH (a:VNFootballClean {dataset: $dataset, id: $first_id})
                      -[ra]->(c:VNFootballClean {dataset: $dataset})<-[rb]-
                      (b:VNFootballClean {dataset: $dataset, id: $second_id})
                WHERE c.entity_type = 'Club'
                  AND type(ra) IN $relations AND type(rb) IN $relations
                RETURN properties(a) AS first, properties(c) AS club,
                       properties(b) AS second, type(ra) AS first_relation,
                       properties(ra) AS first_edge, type(rb) AS second_relation,
                       properties(rb) AS second_edge
                LIMIT 40
                """,
                first_id=first["id"],
                second_id=second["id"],
                relations=PLAYER_RELATIONS,
            )
            evidence = [{
                "kind": "shared_club",
                "first": compact_node(row["first"]),
                "club": compact_node(row["club"]),
                "second": compact_node(row["second"]),
                "first_relation": row["first_relation"],
                "first_edge": compact_relationship(row["first_edge"]),
                "second_relation": row["second_relation"],
                "second_edge": compact_relationship(row["second_edge"]),
            } for row in rows]
        else:
            rows = self._read(
                """
                MATCH p = shortestPath(
                    (a:VNFootballClean {dataset: $dataset, id: $first_id})-[*..4]-
                    (b:VNFootballClean {dataset: $dataset, id: $second_id})
                )
                WHERE all(n IN nodes(p) WHERE n.dataset = $dataset)
                  AND all(r IN relationships(p) WHERE r.dataset = $dataset)
                RETURN [n IN nodes(p) | properties(n)] AS nodes,
                       [r IN relationships(p) | properties(r)] AS edges,
                       [r IN relationships(p) | type(r)] AS relations
                LIMIT 1
                """,
                first_id=first["id"],
                second_id=second["id"],
            )
            evidence = [self._compact_path(row) for row in rows]
        return {"evidence": evidence, "suggestions": [], "suggestions_for": None}


def source_links(evidence):
    links = []
    seen = set()
    for item in evidence:
        candidates = []
        if item.get("kind") == "entity":
            candidates.append((item.get("source_url"), item["entity"].get("name")))
        else:
            for key, value in item.items():
                if key.endswith("_edge") and isinstance(value, dict):
                    candidates.append((value.get("evidence_url"), value.get("evidence_status")))
            candidates.extend(
                (edge.get("evidence_url"), edge.get("evidence_status"))
                for edge in item.get("edges", [])
                if isinstance(edge, dict)
            )
            relationship = item.get("relationship", {})
            candidates.append((relationship.get("evidence_url"), relationship.get("evidence_status")))
            for key in ("source", "target", "club"):
                node = item.get(key)
                if isinstance(node, dict):
                    candidates.append((node.get("wikipedia") or node.get("Wikipedia_URL"), node.get("name")))
        for url, label in candidates:
            parsed = urlparse(url) if url else None
            trusted_wikipedia = (
                parsed is not None
                and parsed.scheme == "https"
                and parsed.hostname is not None
                and (parsed.hostname == "wikipedia.org" or parsed.hostname.endswith(".wikipedia.org"))
            )
            if trusted_wikipedia and url not in seen:
                seen.add(url)
                links.append({"url": url, "label": label or "Wikipedia source"})
    return links
