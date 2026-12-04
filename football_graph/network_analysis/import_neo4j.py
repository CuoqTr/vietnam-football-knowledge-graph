"""Import verified source CSV and computed scores into a dedicated namespace."""
from pathlib import Path
import sys, os, json, argparse
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent/'analysis_vendor'))
from neo4j import GraphDatabase
from analyze import read, RELATIONS, LABELS
DATASET='vn_football_original_csv'

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--uri',default='bolt://127.0.0.1:7687');ap.add_argument('--database',default='neo4j');args=ap.parse_args()
    auth=(os.environ.get('NEO4J_USER','neo4j'),os.environ['NEO4J_PASSWORD']) if os.environ.get('NEO4J_PASSWORD') else None
    nodes=read(BASE.parent/'vn_football_nodes.csv');edges=read(BASE.parent/'vn_football_edges.csv');metrics=read(BASE/'node_metrics.csv')
    with GraphDatabase.driver(args.uri,auth=auth) as driver:
        driver.verify_connectivity()
        def run(q,**params):return driver.execute_query(q,database_=args.database,**params).records
        run('CREATE CONSTRAINT vn_source_node IF NOT EXISTS FOR (n:VNFootball) REQUIRE (n.dataset,n.id) IS UNIQUE')
        for kind,label in LABELS.items():
            rows=[{'id':n['ID'],'name':n['Họ và tên'],'kind':kind,'wikipedia':n['Link Wikipedia']} for n in nodes if n['Loại nút']==kind]
            extras=':Player:Coach' if label=='PlayerCoach' else ':'+label
            run('UNWIND $rows AS row MERGE (n:VNFootball {dataset:$dataset,id:row.id}) SET n'+extras+',n.name=row.name,n.kind=row.kind,n.wikipedia=row.wikipedia',rows=rows,dataset=DATASET)
        for relation,type_ in RELATIONS.items():
            rows=[{'id':e['ID'],'source':e['node 1'],'target':e['node 2'],'relation':relation} for e in edges if e['relationship']==relation]
            for i in range(0,len(rows),1000):
                run('UNWIND $rows AS row MATCH (s:VNFootball {dataset:$dataset,id:row.source}), (t:VNFootball {dataset:$dataset,id:row.target}) MERGE (s)-[r:'+type_+' {dataset:$dataset,id:row.id}]->(t) SET r.relation_vi=row.relation',rows=rows[i:i+1000],dataset=DATASET)
        scores=[]
        for row in metrics:
            scores.append({'id':row['id'],'properties':{k:float(row[k]) if k in ['pagerank','betweenness','closeness','degree_centrality'] else int(row[k]) for k in ['pagerank','betweenness','closeness','degree_centrality','degree','in_degree','out_degree','raw_in_degree','raw_out_degree','kcore','community','component']}})
        run('UNWIND $rows AS row MATCH (n:VNFootball {dataset:$dataset,id:row.id}) SET n += row.properties, n.algorithm_engine=$engine',rows=scores,dataset=DATASET,engine='NetworkX; see REPORT.md')
        actual_nodes=run('MATCH (n:VNFootball {dataset:$dataset}) RETURN properties(n) AS p',dataset=DATASET)
        actual_edges=run('MATCH (s:VNFootball {dataset:$dataset})-[r {dataset:$dataset}]->(t:VNFootball {dataset:$dataset}) RETURN s.id AS source,t.id AS target,r.id AS id,type(r) AS type,r.relation_vi AS relation',dataset=DATASET)
        assert len(actual_nodes)==len(nodes) and len(actual_edges)==len(edges)
        assert {r['p']['id'] for r in actual_nodes}=={n['ID'] for n in nodes}
        assert {(r['id'],r['source'],r['target'],r['type'],r['relation']) for r in actual_edges}=={(e['ID'],e['node 1'],e['node 2'],RELATIONS[e['relationship']],e['relationship']) for e in edges}
        source_nodes={n['ID']:n for n in nodes};source_metrics={r['id']:r for r in metrics}
        for record in actual_nodes:
            p=record['p'];n=source_nodes[p['id']]
            assert (p['name'],p['kind'],p['wikipedia'])==(n['Họ và tên'],n['Loại nút'],n['Link Wikipedia'])
            assert abs(p['pagerank']-float(source_metrics[p['id']]['pagerank']))<1e-12
        verification={'status':'verified','uri':args.uri,'database':args.database,'dataset':DATASET,'nodes':len(actual_nodes),'edges':len(actual_edges),'all_node_properties_match':True,'all_edge_ids_endpoints_types_match':True,'pagerank_values_match':True,'algorithm_engine':'NetworkX (scores imported; not GDS execution)', 'server':[dict(r) for r in run('CALL dbms.components() YIELD name,versions,edition RETURN name,versions,edition')]}
        (BASE/'database_verification.json').write_text(json.dumps(verification,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps(verification,ensure_ascii=False))

if __name__=='__main__':main()
