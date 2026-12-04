// Execute each query separately in Neo4j Browser.
MATCH (n:VNFootballClean)
RETURN n.entity_type AS entity_type, count(*) AS nodes
ORDER BY nodes DESC;

MATCH (:VNFootballClean)-[r]->(:VNFootballClean)
RETURN type(r) AS relation, r.evidence_status AS evidence_status, count(*) AS edges
ORDER BY edges DESC;

MATCH (n:VNFootballClean)
RETURN n.name AS name, n.degree AS degree, n.pagerank AS pagerank,
       n.betweenness AS betweenness, n.community AS community
ORDER BY pagerank DESC LIMIT 10;

MATCH (n:VNFootballClean)
RETURN n.community AS community, count(*) AS nodes
ORDER BY nodes DESC;

// In Neo4j each undirected teammate relationship has one physical orientation.
// Omit the arrow when traversing that relationship in either direction.
MATCH (n:VNFootballClean {id:'P00001'})-[r]-(m:VNFootballClean)
RETURN n,r,m LIMIT 60;

MATCH (a:VNFootballClean {id:'P00001'}), (b:VNFootballClean {id:'P00006'})
MATCH p=shortestPath((a)-[*..12]-(b))
WHERE all(r IN relationships(p) WHERE r.dataset='vn_football_clean_20261109')
RETURN p,length(p) AS hops;

MATCH (a:VNFootballClean)-[r:PLAYED_FOR]->(b:VNFootballClean)
WHERE r.evidence_status='infobox_source_supported'
RETURN a,r,b LIMIT 100;
