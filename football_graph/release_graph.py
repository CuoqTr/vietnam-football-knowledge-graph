"""Build the expanded, evidence-bearing submission dataset; no synthetic nodes/edges.
Reuses Wikipedia sources already collected and explicit reviewed NLP decisions.
"""
import csv,hashlib,json,random,sys,re
from collections import defaultdict,Counter
from pathlib import Path
from wiki_client import ROOT,DATA,save,readjson
sys.stdout.reconfigure(encoding='utf-8')
OUT=ROOT/'release';OUT.mkdir(exist_ok=True)

def read(name):
    return list(csv.DictReader((DATA/'output'/name).open(encoding='utf-8-sig')))
def write(name,rows,fields):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(rows)

def main():
    nodes={n['id']:n for n in read('nodes.csv')};base=read('edges.csv')
    evindex=defaultdict(list)
    for e in read('evidence.csv'):evindex[e['edge_id']].append(e)
    groups={};evidence=[];excluded=[]
    reviewed_exclusions=readjson(ROOT/'release_review_exclusions.json',{})
    def add(src,rel,dst,start,end,ev,method,origin):
        if src not in nodes or dst not in nodes or src==dst:return
        if not start or int(start)>2025 or (end and int(end)<2000):
            excluded.append(dict(source_id=src,relation=rel,target_id=dst,reason='unknown_or_out_of_scope_time',origin=origin));return
        key=(src,rel,dst);eid='F'+hashlib.sha256('|'.join(key).encode()).hexdigest()[:18]
        issue=reviewed_exclusions.get(eid,'')
        target=nodes[dst]['name']
        if 'Công an Thành phố Hồ Chí Minh (1975)' in target:
            issue='Historical/current club identity unresolved'
        for item in ev:
            for linked,caption in re.findall(r'\[\[([^]|]+)\|([^]]+)\]\]',item['evidence']):
                reserve=r'\b(?:B|II|U[ -]?\d{2}|under[ -]?\d{2}|reserves)\b'
                if re.search(reserve,caption) and not re.search(reserve,linked) and not re.search(reserve,target):
                    issue='Reserve/youth caption linked to parent team'
        if issue:
            excluded.append(dict(source_id=src,relation=rel,target_id=dst,reason=issue,origin=origin));return
        if key not in groups:groups[key]=dict(id=eid,source_id=src,relation=rel,target_id=dst,intervals=set(),methods=set(),origins=set())
        groups[key]['intervals'].add((start,end));groups[key]['methods'].add(method);groups[key]['origins'].add(origin)
        for item in ev:
            evidence.append(dict(edge_id=eid,source_url=item['source_url'],source_revision_id=item['source_revision_id'],
                section=item['section'],evidence=item['evidence'],start_time=start,end_time=end,method=method,origin=origin))
    for e in base:
        rel='NATIONAL_TEAM_MEMBER' if e['relation']=='REPRESENTED_NATIONAL_TEAM' else e['relation']
        add(e['source_id'],rel,e['target_id'],e['start_time'],e['end_time'],evindex[e['id']],'infobox',e['id'])
    nlp={r['candidate_id']:r for r in read('nlp_candidates.csv')}
    decisions=readjson(ROOT/'reviewed_nlp_release.json',[])
    reviewlog=[]
    for decision in decisions:
        r=nlp[decision['candidate_id']]
        reviewlog.append(dict(decision,evidence=r['evidence'],source_url=r['source_url'],original_relation=r['relation']))
        if decision['decision']!='accept':continue
        assert r['reason']=='nlp_requires_manual_validation'
        rev=r['source_url'].split('oldid=')[1]
        ev=dict(source_url=r['source_url'],source_revision_id=rev,section=r['section'],evidence=r['evidence'])
        add(r['source_id'],r['relation'],r['target_id'],decision['event_year'],'',[ev],
            'nlp_rule_then_assistant_source_review',r['candidate_id'])
    rows=[]
    for g in groups.values():
        rows.append(dict(id=g['id'],source_id=g['source_id'],relation=g['relation'],target_id=g['target_id'],
            periods=json.dumps(sorted(g['intervals']),ensure_ascii=False),methods=';'.join(sorted(g['methods'])),
            source_record_ids=';'.join(sorted(g['origins']))))
    used={e[k] for e in rows for k in ('source_id','target_id')}
    nrows=[nodes[k] for k in sorted(used)]
    # Preserve evidence granularity after collapsing repeated seasons into one semantic edge.
    evidence=list({json.dumps(e,sort_keys=True,ensure_ascii=False):e for e in evidence}.values())
    write('vn_football_nodes.csv',nrows,['id','name','type','source_pages','wikipedia_urls','scope'])
    write('vn_football_edges.csv',rows,['id','source_id','relation','target_id','periods','methods','source_record_ids'])
    write('edge_evidence.csv',evidence,['edge_id','source_url','source_revision_id','section','evidence','start_time','end_time','method','origin'])
    write('excluded_records.csv',excluded,['source_id','relation','target_id','reason','origin'])
    save(OUT/'nlp_review_log.json',reviewlog)
    counts=Counter(r['relation'] for r in rows)
    assert len(used)==len(nrows) and len({r['id'] for r in rows})==len(rows)
    assert {e['edge_id'] for e in evidence}=={r['id'] for r in rows}
    stats=dict(nodes=len(nrows),edges=len(rows),node_types=dict(Counter(n['type'] for n in nrows)),
        relation_types=len(counts),relation_counts=dict(counts),evidence_records=len(evidence),
        nlp_reviewed_accepted=sum(d['decision']=='accept' for d in decisions),
        nlp_reviewed_rejected=sum(d['decision']=='reject' for d in decisions),
        min_nodes_met=len(nrows)>=2000,min_edges_met=len(rows)>=5000,min_relation_types_met=len(counts)>=10,
        source_only='Wikipedia en/vi',scope='Vietnam-connected people and worldwide career teams; known intervals overlapping 2000–2025',
        precision=None,precision_note='Requires source-consistency audit; no independent-human evaluation claim.')
    save(OUT/'stats.json',stats)
    # Freeze a uniform edge sample before reviewing labels. Never silently replace a labeled audit.
    auditpath=OUT/'edge_audit_100.json'
    if not auditpath.exists():
        byedge=defaultdict(list)
        for ev in evidence:byedge[ev['edge_id']].append(ev)
        sample=random.Random(2026110701).sample(sorted(rows,key=lambda r:r['id']),100)
        audit=[]
        for i,r in enumerate(sample,1):
            audit.append(dict(sample_number=i,edge=r,source_name=nodes[r['source_id']]['name'],target_name=nodes[r['target_id']]['name'],
                evidence=byedge[r['id']],judgment=None,reviewer='',notes=''))
        save(auditpath,audit)
    print(json.dumps(stats,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
