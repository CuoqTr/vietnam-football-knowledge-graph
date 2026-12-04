"""Strict domestic scope, explicit movement validation, and honest submission gates.

Input snapshots are preserved. Never add nodes or relation labels to meet quotas.
"""
import csv
import hashlib
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

from build_topic_network import graphml

ROOT = Path(__file__).resolve().parent
SRC = ROOT / 'topic_network'
OUT = ROOT / 'assignment_network'
PERSONAL = {'DISCOVERED_PLAYER', 'TRAINED_PLAYER', 'PROMOTED_PLAYER',
            'CALLED_UP_PLAYER', 'FAVORED_PLAYER'}

def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def write(name, rows, fields):
    with (OUT/name).open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fields, extrasaction='ignore'); w.writeheader(); w.writerows(rows)

def main():
    OUT.mkdir(exist_ok=True)
    nodes = {n['id']:n for n in read(SRC/'nodes.csv')}
    edges = read(SRC/'edges.csv')
    evidence = read(SRC/'evidence.csv')
    inventory = read(ROOT/'survey/article_inventory.csv')
    domestic_club_pages = {r['lang']+':'+r['pageid'] for r in inventory
                           if 'clubs' in r['groups'].split(';') and r['excluded']=='False'}
    scope = []
    allowed = set()
    for n in nodes.values():
        ok = False; reason = ''
        if n['type']=='Person':
            ok = n['research_role'] in ('vietnamese_person','related_coach')
            reason = n['research_role']
        elif n['type']=='NationalTeam':
            ok = bool(re.search(r'Việt Nam|Vietnam',n['name'], re.I))
            reason = 'Vietnam national team, age levels kept distinct'
        elif n['type']=='Club':
            ok = bool(set(n['source_pages'].split(';')) & domestic_club_pages)
            reason = 'Wikipedia domestic-club category inventory' if ok else 'outside_domestic_inventory_or_unresolved'
        if ok: allowed.add(n['id'])
        scope.append(dict(node_id=n['id'],name=n['name'],included=ok,reason=reason,
                          wikipedia_urls=n['wikipedia_urls']))

    events = read(SRC/'movement_events.csv')
    confirmed = [r for r in events if r['from_club_id'] in allowed and r['to_club_id'] in allowed
                 and r.get('season') and r.get('competition_source_url')
                 and r['competition_scope']=='both_clubs_in_vleague1_event_season_source_club_reconstructed']
    event_index = defaultdict(list)
    for r in confirmed: event_index[r['edge_id']].append(r)
    groups = {}; excluded = []; kept_evidence = []
    for e in edges:
        reason = ''
        if e['source_id'] not in allowed or e['target_id'] not in allowed:
            reason = 'endpoint_outside_strict_scope_or_needs_identity_review'
        elif e['relation'] in ('TRANSFERRED_TO','LOANED_TO') and e['id'] not in event_index:
            reason = 'movement_missing_source_club_or_event_season_evidence'
        if reason:
            excluded.append(dict(e,reason=reason));continue
        # Distinct factual roles, not arbitrary labels to fill the quota.
        rel=e['relation']
        if rel=='HEAD_COACH_OF':
            rel='HEAD_COACH_NATIONAL_TEAM' if nodes[e['target_id']]['type']=='NationalTeam' else 'HEAD_COACH_CLUB'
        key=(e['source_id'],rel,e['target_id'])
        if key not in groups:
            groups[key]=dict(e,relation=rel,id='A'+hashlib.sha256('|'.join(key).encode()).hexdigest()[:20],
                            original_edge_ids=[],interval_set=set())
        g=groups[key];g['original_edge_ids'].append(e['id'])
        periods = ([(r['start_time'],r['end_time']) for r in event_index[e['id']]]
                   if e['relation'] in ('TRANSFERRED_TO','LOANED_TO') else json.loads(e['periods']))
        g['interval_set'].update(tuple(x) for x in periods)

    result=[];mapping={}
    for g in groups.values():
        for old in g['original_edge_ids']:mapping[old]=g['id']
        g['periods']=json.dumps(sorted(g.pop('interval_set')),ensure_ascii=False)
        g['original_edge_ids']=';'.join(g['original_edge_ids'])
        g['verification_status']='source_supported_pending_independent_review'
        result.append(g)
    for ev in evidence:
        if ev['edge_id'] not in mapping:continue
        if ev['edge_id'] in event_index:
            accepted={(x['start_time'],x['end_time']) for x in event_index[ev['edge_id']]}
            if (ev['start_time'],ev['end_time']) not in accepted:continue
        kept_evidence.append(dict(ev,edge_id=mapping[ev['edge_id']]))
    used={e[k] for e in result for k in ('source_id','target_id')}
    nrows=[nodes[k] for k in sorted(used)]
    assert len(result)==len({(e['source_id'],e['relation'],e['target_id']) for e in result})
    assert {r['edge_id'] for r in kept_evidence}=={e['id'] for e in result}
    assert all(e['source_id']!=e['target_id'] for e in result)
    nf=['id','name','type','research_role','source_pages','wikipedia_urls']
    ef=['id','source_id','relation','target_id','periods','methods','source_urls','original_edge_ids','verification_status']
    write('nodes.csv',nrows,nf);write('edges.csv',result,ef)
    write('evidence.csv',kept_evidence,list(evidence[0]))
    write('excluded_edges.csv',excluded,list(edges[0])+['reason'])
    write('scope_decisions.csv',scope,['node_id','name','included','reason','wikipedia_urls'])
    for r in confirmed:
        r['edge_id']=mapping.get(r['edge_id'],'')
        r['source_spell_edge_id']=mapping.get(r.get('source_spell_edge_id',''),'')
    write('movement_events.csv',[r for r in confirmed if r['edge_id']],list(events[0]))
    contexts=read(SRC/'coach_player_context.csv')
    contexts=[dict(r,edge_id=mapping[r['edge_id']]) for r in contexts if r['edge_id'] in mapping]
    for r in contexts:
        previous=r.get('matching_tenure_edge_ids','')
        # The upstream context stores a JSON list; references must use new IDs.
        try: old_ids=json.loads(previous) if previous else []
        except json.JSONDecodeError: old_ids=previous.split(';')
        r['matching_tenure_edge_ids']=json.dumps([mapping[k] for k in old_ids if k in mapping])
        if old_ids and not json.loads(r['matching_tenure_edge_ids']):
            r['tenure_status']='tenure_not_in_strict_graph'
    write('coach_player_context.csv',contexts,list(read(SRC/'coach_player_context.csv')[0]))
    write('people_nodes.csv',[n for n in nrows if n['type']=='Person'],nf)
    write('people_edges.csv',[e for e in result if e['relation'] in PERSONAL],ef)
    graphml(OUT/'network.graphml',nrows,result)

    # A version-bound random sample and a census of all rare personal relations.
    fingerprint=hashlib.sha256(json.dumps([dict(e) for e in sorted(result,key=lambda x:x['id'])],sort_keys=True).encode()).hexdigest()
    auditname='review_'+fingerprint[:12]+'.csv'
    if not (OUT/auditname).exists():
        sample=random.Random(20261107).sample(sorted(result,key=lambda x:x['id']),min(200,len(result)))
        random_ids={e['id'] for e in sample}
        sample += [e for e in result if e['relation'] in PERSONAL and e['id'] not in random_ids]
        rows=[dict(edge_id=e['id'],sample_group='random' if e['id'] in random_ids else 'personal_census',
                   source_name=nodes[e['source_id']]['name'],relation=e['relation'],target_name=nodes[e['target_id']]['name'],
                   correct='',reviewer='',notes='') for e in sample]
        write(auditname,rows,list(rows[0]))
    stats=dict(nodes=len(nrows),people=sum(n['type']=='Person' for n in nrows),edges=len(result),
               relation_counts=dict(Counter(e['relation'] for e in result)),
               node_types=dict(Counter(n['type'] for n in nrows)),
               verified_season_movement_events=len(confirmed),excluded_edges=len(excluded),
               dataset_fingerprint=fingerprint,audit_file=auditname,precision=None,
               nodes_required=2000,edges_required=5000,relation_types_required=10,
               node_shortfall=max(0,2000-len(nrows)),edge_shortfall=max(0,5000-len(result)),
               quantitative_pass=len(nrows)>=2000 and len(result)>=5000 and len({e['relation'] for e in result})>=10,
               submission_ready=False,source='Wikipedia EN/VI only',
               limitations=['Incomplete cached coverage; counts are not a Wikipedia-wide upper bound.',
                            'Strict club inclusion uses a domestic category inventory, not proof of V-League participation.',
                            'Two movement source clubs reconstructed from source Infobox, not explicit from-phrases.',
                            'Human source/identity/temporal evaluation is pending.'])
    (OUT/'stats.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(stats,ensure_ascii=False,indent=2))

if __name__=='__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8');main()
