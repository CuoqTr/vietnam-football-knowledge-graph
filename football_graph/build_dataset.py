"""Export an evidence-bearing graph and a separate NLP review queue.
Automated accepted means schema/type checks passed, NOT manually verified truth.
"""
import csv,hashlib,json,re,sys
from collections import Counter,defaultdict
from wiki_client import DATA,ROOT,readjson,save
from extract_relations import mw,clean,titlekey,football_box
from resolve_entities import canonical

def classify(page,seeds):
    if page['disambiguation']:return 'Excluded'
    title=page['title']
    if title.startswith(('List of ','Danh sách ')):return 'Excluded'
    text=page['wikitext'];boxes=[clean(t.name).casefold().replace('_',' ') for t in mw.parse(text).filter_templates(recursive=False)]
    if any(('infobox' in b or 'thông tin' in b) and any(s in b for s in ('national football team','đội tuyển bóng đá')) for b in boxes):return 'NationalTeam'
    if any(('infobox' in b or 'thông tin' in b) and any(s in b for s in ('football club','câu lạc bộ bóng đá')) and not re.search(r'season|mùa giải',b) for b in boxes):return 'Club'
    if any(('infobox' in b and any(s in b for s in ('football biography','football player','cầu thủ bóng đá'))) or b.startswith('thông tin tiểu sử bóng đá') for b in boxes):return 'Person'
    lead=clean(text[:4000]).casefold()
    if titlekey(page['lang'],title) in seeds and re.search(r'footballer|football manager|football coach|cầu thủ|huấn luyện viên',lead):return 'Person'
    return 'UnresolvedType'

def csvwrite(name,rows,fields):
    with (DATA/'output'/name).open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');writer.writeheader();writer.writerows(rows)

def agelevel(text):
    m=re.search(r'\b(?:u[ -]?|under[ -]?|dưới\s+)(\d{2})\b',text,re.I)
    return m[1] if m else ''

def build():
    facts=readjson(DATA/'candidates.json',[]);aliases=readjson(DATA/'aliases.json',{})
    seeds=readjson(DATA/'seeds.json',{});pages={}
    for path in (DATA/'pages').glob('*.json'):
        p=readjson(path);pages[titlekey(p['lang'],p['title'])]=p
    parent={}
    def find(k):
        parent.setdefault(k,k)
        if parent[k]!=k:parent[k]=find(parent[k])
        return parent[k]
    def union(a,b):
        a,b=find(a),find(b)
        if a!=b:parent[max(a,b)]=min(a,b)
    for key,p in pages.items():
        find(key)
        for ll in p.get('langlinks',[]):
            target=canonical(titlekey(ll['lang'],ll['title']),aliases)
            if target in pages:union(key,target)
    for key in aliases:
        target=canonical(key,aliases)
        if target in pages:union(key,target)
    groups=defaultdict(list)
    for key,p in pages.items():groups[find(key)].append(p)
    nodes={};key_to_id={};typecache={}
    storedtypes=readjson(DATA/'type_cache_v1.json',{})
    for root,variants in groups.items():
        kinds=set()
        for p in variants:
            k=titlekey(p['lang'],p['title'])
            cachekey=f"{p['lang']}:{p['pageid']}:{p['revision_id']}"
            kind=storedtypes.get(cachekey)
            if kind is None:
                kind=classify(p,seeds);storedtypes[cachekey]=kind
            typecache[k]=kind
            if kind not in ('Excluded','UnresolvedType'):kinds.add(kind)
        kind=next(iter(kinds)) if len(kinds)==1 else 'UnresolvedType'
        anchor=min(variants,key=lambda p:(p['lang']!='en',p['pageid']))
        nodeid=f"wp_{anchor['lang']}_{anchor['pageid']}"
        preferred=next((p for p in variants if p['lang']=='vi'),variants[0])
        nodes[nodeid]=dict(id=nodeid,name=preferred['title'],type=kind,
            source_pages=';'.join(f"{p['lang']}:{p['pageid']}" for p in variants),
            wikipedia_urls=';'.join(f"https://{p['lang']}.wikipedia.org/w/index.php?oldid={p['revision_id']}" for p in variants),
            scope='vietnam_connected_person' if any(titlekey(p['lang'],p['title']) in seeds for p in variants) else 'career_context',
            verification_status='automated_type_check')
        for p in variants:key_to_id[titlekey(p['lang'],p['title'])]=nodeid
    save(DATA/'type_cache_v1.json',storedtypes)
    allowed={'Club':{'Club'},'NationalTeam':{'NationalTeam'},'Person':{'Person'},
        'Team':{'Club','NationalTeam'},'DevelopmentTeam':{'Club','Academy'}}
    accepted=[];review=[];evidence=[];edgegroups={}
    for f in facts:
        src=key_to_id.get(canonical(f['source_key'],aliases));dst=key_to_id.get(canonical(f['target_key'],aliases))
        row=dict(f,source_id=src or '',target_id=dst or '',decision='',reason='')
        if not src or not dst:row.update(decision='review',reason='unresolved_wikipedia_endpoint')
        elif nodes[src]['type']!='Person' or nodes[dst]['type'] not in allowed[f['target_expected_type']]:
            row.update(decision='review',reason='endpoint_type_mismatch_or_unknown')
        elif src==dst:row.update(decision='review',reason='self_edge')
        elif f['start_time'] and f['end_time'] and int(f['start_time'])>int(f['end_time']):
            row.update(decision='review',reason='invalid_source_date_interval')
        elif f['relation']=='REPRESENTED_NATIONAL_TEAM' and agelevel(clean(f['evidence'])) and agelevel(clean(f['evidence']))!=agelevel(nodes[dst]['name']):
            row.update(decision='review',reason='national_team_age_label_conflicts_with_linked_page')
        elif f['start_time'] and int(f['start_time'])>2025:
            row.update(decision='out_of_scope',reason='starts_after_2025')
        elif f['start_time'] and f['end_time'] and int(f['end_time'])<2000:
            row.update(decision='out_of_scope',reason='ends_before_2000')
        elif f['extraction_method']=='nlp_rule':
            row.update(decision='review',reason='nlp_requires_manual_validation')
        else:
            row.update(decision='automated_accepted',reason='infobox_and_endpoint_type_checks_passed')
            # Merge duplicate assertions across languages, preserve distinct time intervals.
            key=(src,f['relation'],dst,f['start_time'],f['end_time'])
            edgeid='e_'+hashlib.sha256('|'.join(key).encode()).hexdigest()[:20]
            row['edge_id']=edgeid
            if key not in edgegroups:
                edgegroups[key]=dict(id=edgeid,source_id=src,relation=f['relation'],target_id=dst,
                    start_time=f['start_time'],end_time=f['end_time'],
                    time_status='unknown' if not f['start_time'] else 'source_interval',
                    verification_status='automated_accepted_not_gold',evidence_count=0)
            edgegroups[key]['evidence_count']+=1
            evidence.append(dict(row))
            accepted.append(row)
        if row['decision']!='automated_accepted':review.append(row)
    edges=list(edgegroups.values());used={e[s] for e in edges for s in ('source_id','target_id')}
    outputnodes=[nodes[k] for k in sorted(used)]
    assert all(e['source_id'] in used and e['target_id'] in used for e in edges)
    assert len({e['id'] for e in edges})==len(edges)
    assert all(e['source_url'].startswith(('https://en.wikipedia.org/','https://vi.wikipedia.org/')) and e['evidence'] for e in evidence)
    csvwrite('nodes.csv',outputnodes,['id','name','type','source_pages','wikipedia_urls','scope','verification_status'])
    csvwrite('edges.csv',edges,['id','source_id','relation','target_id','start_time','end_time','time_status','verification_status','evidence_count'])
    evfields=['edge_id','candidate_id','source_id','target_id','relation','language','source_url','source_page_id','source_revision_id','section','evidence','extraction_method','rule_id','time_raw','decision','reason']
    csvwrite('evidence.csv',evidence,evfields)
    fields=['candidate_id','source_key','target_key','source_id','target_id','relation','start_time','end_time','language','source_url','section','evidence','rule_id','decision','reason']
    csvwrite('review_queue.csv',review,fields)
    nlp=[r for r in review if r['extraction_method']=='nlp_rule']
    csvwrite('nlp_candidates.csv',nlp,fields)
    count=Counter(e['relation'] for e in edges)
    triples={(e['source_id'],e['relation'],e['target_id']) for e in edges}
    stats=dict(source_pages=len(pages),seed_language_pages=len(seeds),
        nodes=len(outputnodes),edges=len(edges),node_types=dict(Counter(n['type'] for n in outputnodes)),
        relation_counts=dict(count),observed_relation_types=len(count),
        unique_relationship_triples=len(triples),
        nlp_candidates=len(nlp),nlp_relation_counts=dict(Counter(f['relation'] for f in nlp)),
        review_reasons=dict(Counter(r['reason'] for r in review)),
        nodes_target_met=len(outputnodes)>=2000,edges_target_met=len(triples)>=5000,
        ten_relations_target_met=len(count)>=10,precision=None,recall=None,f1=None,
        caveat='Automatic extraction, NOT >90% verified. 2000–2025 overlap; unknown dates retained and flagged. Worldwide career-context clubs included. NLP candidates are separate, not counted in graph totals.')
    save(DATA/'output/stats.json',stats)
    print(json.dumps(stats,ensure_ascii=False,indent=2),flush=True)

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8');build()
