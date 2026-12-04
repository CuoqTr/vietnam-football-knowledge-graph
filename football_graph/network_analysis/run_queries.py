"""Execute every delivered Cypher query and save reviewable results."""
from pathlib import Path
import sys,json
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent/'analysis_vendor'))
from neo4j import GraphDatabase

def main():
    content=(BASE/'queries.cypher').read_text(encoding='utf-8')
    content='\n'.join(line for line in content.splitlines() if not line.lstrip().startswith('//'))
    results=[]
    with GraphDatabase.driver('bolt://127.0.0.1:7687',auth=None) as driver:
        for query in content.split(';'):
            if not query.strip():continue
            records=driver.execute_query(query,database_='neo4j').records
            # Path records are summarized separately; other values are scalar/list.
            rows=[]
            for record in records:
                if 'p' in record:
                    path=record['p'];rows.append({'nodes':[n['id'] for n in path.nodes],'edge_ids':[r['id'] for r in path.relationships]})
                else:rows.append(record.data())
            results.append({'query':query.strip(),'rows':rows})
    assert results[0]['rows']==[{'nodes':746}]
    assert sum(r['edges'] for r in results[1]['rows'])==9603
    assert len(results[5]['rows'])==42
    assert len(results[6]['rows'])==36
    assert results[-1]['rows'][0]['hops']>=1
    (BASE/'neo4j_query_results.json').write_text(json.dumps({'status':'passed','queries_executed':len(results),'results':results},ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'status':'passed','queries_executed':len(results),'shortest_path':results[-1]['rows']},ensure_ascii=False))

if __name__=='__main__':main()
