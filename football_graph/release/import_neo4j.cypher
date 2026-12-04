// Copy the three release CSV files into the Neo4j import directory.

CREATE CONSTRAINT football_entity_id IF NOT EXISTS FOR (n:FootballEntity) REQUIRE n.id IS UNIQUE;

LOAD CSV WITH HEADERS FROM 'file:///vn_football_nodes.csv' AS row WITH row WHERE row.type = 'Person' MERGE (n:FootballEntity {id:row.id}) SET n:Person, n.name=row.name,n.wikipedia_urls=row.wikipedia_urls,n.scope=row.scope;

LOAD CSV WITH HEADERS FROM 'file:///vn_football_nodes.csv' AS row WITH row WHERE row.type = 'Club' MERGE (n:FootballEntity {id:row.id}) SET n:Club, n.name=row.name,n.wikipedia_urls=row.wikipedia_urls,n.scope=row.scope;

LOAD CSV WITH HEADERS FROM 'file:///vn_football_nodes.csv' AS row WITH row WHERE row.type = 'NationalTeam' MERGE (n:FootballEntity {id:row.id}) SET n:NationalTeam, n.name=row.name,n.wikipedia_urls=row.wikipedia_urls,n.scope=row.scope;

LOAD CSV WITH HEADERS FROM 'file:///vn_football_edges.csv' AS row WITH row WHERE row.relation = 'ASSISTANT_COACH_OF' MATCH (s:FootballEntity {id:row.source_id}), (t:FootballEntity {id:row.target_id}) MERGE (s)-[r:ASSISTANT_COACH_OF {id:row.id}]->(t) SET r.periods_json=row.periods,r.methods=row.methods,r.source_record_ids=row.source_record_ids;

LOAD CSV WITH HEADERS FROM 'file:///vn_football_edges.csv' AS row WITH row WHERE row.relation = 'CALLED_UP_PLAYER' MATCH (s:FootballEntity {id:row.source_id}), (t:FootballEntity {id:row.target_id}) MERGE (s)-[r:CALLED_UP_PLAYER {id:row.id}]->(t) SET r.periods_json=row.periods,r.methods=row.methods,r.source_record_ids=row.source_record_ids;

LOAD CSV WITH HEADERS FROM 'file:///vn_football_edges.csv' AS row WITH row WHERE row.relation = 'HEAD_COACH_OF' MATCH (s:FootballEntity {id:row.source_id}), (t:FootballEntity {id:row.target_id}) MERGE (s)-[r:HEAD_COACH_OF {id:row.id}]->(t) SET r.periods_json=row.periods,r.methods=row.methods,r.source_record_ids=row.source_record_ids;

LOAD CSV WITH HEADERS FROM 'file:///vn_football_edges.csv' AS row WITH row WHERE row.relation = 'LOANED_TO' MATCH (s:FootballEntity {id:row.source_id}), (t:FootballEntity {id:row.target_id}) MERGE (s)-[r:LOANED_TO {id:row.id}]->(t) SET r.periods_json=row.periods,r.methods=row.methods,r.source_record_ids=row.source_record_ids;

LOAD CSV WITH HEADERS FROM 'file:///vn_football_edges.csv' AS row WITH row WHERE row.relation = 'NATIONAL_TEAM_MEMBER' MATCH (s:FootballEntity {id:row.source_id}), (t:FootballEntity {id:row.target_id}) MERGE (s)-[r:NATIONAL_TEAM_MEMBER {id:row.id}]->(t) SET r.periods_json=row.periods,r.methods=row.methods,r.source_record_ids=row.source_record_ids;

LOAD CSV WITH HEADERS FROM 'file:///vn_football_edges.csv' AS row WITH row WHERE row.relation = 'PLAYED_FOR' MATCH (s:FootballEntity {id:row.source_id}), (t:FootballEntity {id:row.target_id}) MERGE (s)-[r:PLAYED_FOR {id:row.id}]->(t) SET r.periods_json=row.periods,r.methods=row.methods,r.source_record_ids=row.source_record_ids;

LOAD CSV WITH HEADERS FROM 'file:///vn_football_edges.csv' AS row WITH row WHERE row.relation = 'PROMOTED_PLAYER' MATCH (s:FootballEntity {id:row.source_id}), (t:FootballEntity {id:row.target_id}) MERGE (s)-[r:PROMOTED_PLAYER {id:row.id}]->(t) SET r.periods_json=row.periods,r.methods=row.methods,r.source_record_ids=row.source_record_ids;

LOAD CSV WITH HEADERS FROM 'file:///vn_football_edges.csv' AS row WITH row WHERE row.relation = 'TRANSFERRED_TO' MATCH (s:FootballEntity {id:row.source_id}), (t:FootballEntity {id:row.target_id}) MERGE (s)-[r:TRANSFERRED_TO {id:row.id}]->(t) SET r.periods_json=row.periods,r.methods=row.methods,r.source_record_ids=row.source_record_ids;

LOAD CSV WITH HEADERS FROM 'file:///vn_football_edges.csv' AS row WITH row WHERE row.relation = 'YOUTH_COACH_OF' MATCH (s:FootballEntity {id:row.source_id}), (t:FootballEntity {id:row.target_id}) MERGE (s)-[r:YOUTH_COACH_OF {id:row.id}]->(t) SET r.periods_json=row.periods,r.methods=row.methods,r.source_record_ids=row.source_record_ids;

LOAD CSV WITH HEADERS FROM 'file:///vn_football_edges.csv' AS row WITH row WHERE row.relation = 'YOUTH_TRAINED_AT' MATCH (s:FootballEntity {id:row.source_id}), (t:FootballEntity {id:row.target_id}) MERGE (s)-[r:YOUTH_TRAINED_AT {id:row.id}]->(t) SET r.periods_json=row.periods,r.methods=row.methods,r.source_record_ids=row.source_record_ids;

LOAD CSV WITH HEADERS FROM 'file:///edge_evidence.csv' AS row MATCH ()-[r]->() WHERE r.id=row.edge_id SET r.wikipedia_sources=CASE WHEN row.source_url IN coalesce(r.wikipedia_sources,[]) THEN r.wikipedia_sources ELSE coalesce(r.wikipedia_sources,[])+row.source_url END;

MATCH (n:FootballEntity) RETURN labels(n), count(n);

MATCH (:FootballEntity)-[r]->(:FootballEntity) RETURN type(r),count(r);