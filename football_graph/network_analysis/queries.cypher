// Select database neo4j. Dedicated dataset; does not touch other project graphs.
MATCH (n:VNFootball {dataset:'vn_football_original_csv'}) RETURN count(n) AS nodes;

MATCH (:VNFootball {dataset:'vn_football_original_csv'})-[r {dataset:'vn_football_original_csv'}]->(:VNFootball {dataset:'vn_football_original_csv'})
RETURN type(r) AS relation_type, r.relation_vi AS relationship, count(*) AS edges ORDER BY edges DESC;

MATCH (n:VNFootball {dataset:'vn_football_original_csv'}) RETURN n.kind AS kind,count(*) AS nodes ORDER BY nodes DESC;

// Scores were calculated using NetworkX, then imported. See REPORT.md for projections.
MATCH (n:VNFootball {dataset:'vn_football_original_csv'}) RETURN n.id,n.name,n.kind,n.pagerank ORDER BY n.pagerank DESC,n.id LIMIT 20;

MATCH (n:VNFootball {dataset:'vn_football_original_csv'}) RETURN n.id,n.name,n.betweenness,n.degree,n.kcore ORDER BY n.betweenness DESC,n.id LIMIT 20;

MATCH (n:VNFootball {dataset:'vn_football_original_csv'}) RETURN n.community AS community,count(*) AS nodes ORDER BY nodes DESC;

MATCH (n:VNFootball {dataset:'vn_football_original_csv'}) RETURN n.component AS component,count(*) AS nodes ORDER BY nodes DESC;

// Neo4j Browser graph view: one-hop neighborhood around the national team.
MATCH p=(n:VNFootball {dataset:'vn_football_original_csv',id:'DTQG00002'})-[r {dataset:'vn_football_original_csv'}]-(m:VNFootball {dataset:'vn_football_original_csv'}) RETURN p LIMIT 100;

// Native Neo4j shortest path: direction ignored; restrict all traversed relationships.
MATCH (a:VNFootball {dataset:'vn_football_original_csv',id:'CLB00038'}), (b:VNFootball {dataset:'vn_football_original_csv',id:'CLB00120'}),
      p=shortestPath((a)-[*..10]-(b))
WHERE all(r IN relationships(p) WHERE r.dataset='vn_football_original_csv')
RETURN [n IN nodes(p) | n.name] AS names,length(p) AS hops;
