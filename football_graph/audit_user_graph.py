"""Repair user CSVs without fabricating evidence or silently importing another graph."""
import csv,hashlib,json,sys,urllib.parse
from collections import defaultdict,Counter
from pathlib import Path
from wiki_client import ROOT,DATA,readjson,save
from resolve_entities import canonical
from build_dataset import classify,agelevel
from extract_relations import clean
sys.stdout.reconfigure(encoding='utf-8')
OUT=ROOT/'audit_new';OUT.mkdir(exist_ok=True)

def readcsv(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(name,rows,fields):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(rows)
def urlkey(url):
    u=urllib.parse.urlparse(url)
    if u.hostname not in ('vi.wikipedia.org','en.wikipedia.org') or not u.path.startswith('/wiki/'):return None
    title=urllib.parse.unquote(u.path[6:]).replace('_',' ')
    if ':' in title:return None
    return u.hostname.split('.')[0]+':'+title

def main():
    originals=readcsv(ROOT/'vn_football_nodes.csv');rawedges=readcsv(ROOT/'vn_football_edges.csv')
    aliases=readjson(DATA/'aliases.json',{});pages={}
    for path in (DATA/'pages').glob('*.json'):
        p=readjson(path);pages[p['lang']+':'+p['title']]=p
    for key,p in list(pages.items()):
        for ll in p.get('langlinks',[]):pages.setdefault(ll['lang']+':'+ll['title'],p)
    def identity(key):
        if not key:return None,None
        key=canonical(key,aliases);p=pages.get(key)
        if not p:return key,None
        return f"wp:{p['lang']}:{p['pageid']}",p
    facts=readjson(DATA/'candidates.json',[])
    typecache=readjson(DATA/'type_cache_v1.json',{});seeds=readjson(DATA/'seeds.json',{})
    # Index exact source-linked assertions, without interpreting chronological order as a transfer.
    factidx=defaultdict(list)
    for f in facts:
        a,_=identity(f['source_key']);b,_=identity(f['target_key'])
        if f['start_time'] and f['end_time'] and int(f['start_time'])>int(f['end_time']):continue
        factidx[a,f['relation'],b].append(f)
    nodeby={};nodeissues=[];idmap={};entitymap={};source_checks=[]
    for n in originals:
        key=urlkey(n['Link Wikipedia']);entity,page=identity(key)
        reason=''
        if not key:reason='not_main_article_wikipedia_url'
        elif page and page['disambiguation']:reason='disambiguation_page'
        if reason:
            nodeissues.append(dict(original_id=n['ID'],name=n['Họ và tên'],url=n['Link Wikipedia'],reason=reason));continue
        source_checks.append(dict(original_id=n['ID'],original_url=n['Link Wikipedia'],
            resolved_title=page['title'] if page else '',source_status='article_resolved' if page else 'not_resolved_in_available_sources',
            revision_id=page['revision_id'] if page else ''))
        # Wikipedia can redirect U19/U20 or U16/U17 to a shared article.
        # They remain different sporting teams, even when they share a page.
        groupkey=entity
        if n['Loại nút']=='Đội tuyển quốc gia':groupkey=entity+':age:'+agelevel(n['Họ và tên'])
        if groupkey in entitymap:
            keep=entitymap[groupkey];idmap[n['ID']]=keep
            nodeby[keep]['original_ids']+=';'+n['ID']
            nodeby[keep]['original_types']+=';'+n['Loại nút']
            continue
        keep=n['ID'];entitymap[groupkey]=keep;idmap[keep]=keep
        broad='Person' if n['Loại nút'] in ('Cầu thủ','Huấn luyện viên','Cầu thủ & Huấn luyện viên') else ('Club' if n['Loại nút']=='Câu lạc bộ' else 'NationalTeam')
        detected=typecache.get(f"{page['lang']}:{page['pageid']}:{page['revision_id']}") if page else None
        if page and detected is None:detected=classify(page,seeds)
        nodestatus='article_resolved_not_fact_checked' if page and detected==broad else ('needs_entity_type_review' if page else 'needs_source_resolution')
        nodeby[keep]=dict(id=keep,name=n['Họ và tên'],type=broad,original_types=n['Loại nút'],
            original_ids=keep,entity_key=entity,wikipedia_url=n['Link Wikipedia'],
            source_status=nodestatus)
    mappings={
        'Đào tạo trẻ tại CLB':'YOUTH_TRAINED_AT','Thi đấu tại CLB':'PLAYED_FOR',
        'Huấn luyện tại CLB':'HEAD_COACH_OF','Huấn luyện đội tuyển quốc gia':'HEAD_COACH_OF',
        'Trợ lý huấn luyện tại CLB':'ASSISTANT_COACH_OF','Trợ lý huấn luyện đội tuyển quốc gia':'ASSISTANT_COACH_OF',
        'Trọng dụng đội tuyển quốc gia':'FAVORED_IN_NATIONAL_TEAM','Trọng dụng tại CLB':'FAVORED_AT_CLUB',
        'Đôn lên đội 1':'PROMOTED_PLAYER','Chịu sự chỉ đạo của HLV':'COACHED_PLAYER','Đồng đội tại CLB':'TEAMMATE_AT_CLUB'}
    cleaned={};quarantine=[];changes=[];evidence=[]
    for e in rawedges:
        a=idmap.get(e['node 1']);b=idmap.get(e['node 2']);old=e['relationship']
        if not a or not b:
            quarantine.append(dict(original_edge_id=e['ID'],reason='excluded_or_missing_endpoint',source=e['node 1'],target=e['node 2'],relation=old));continue
        at=nodeby[a]['type'];bt=nodeby[b]['type'];r=mappings.get(old,'')
        if old=='Triệu tập đội tuyển quốc gia':
            if at=='NationalTeam' and bt=='Person':a,b=b,a;r='REPRESENTED_NATIONAL_TEAM'
            else:r='CALLED_UP_PLAYER'
        if old=='Chuyển nhượng giữa các CLB':r='TRANSFER_BETWEEN_CLUBS' if at=='Club' else 'TRANSFERRED_TO'
        if old=='Cho mượn giữa các CLB':r='LOAN_BETWEEN_CLUBS' if at=='Club' else 'LOANED_TO'
        if r=='TEAMMATE_AT_CLUB' and a>b:a,b=b,a
        if a==b:
            quarantine.append(dict(original_edge_id=e['ID'],reason='self_edge_after_entity_merge',source=a,target=b,relation=r));continue
        key=(a,r,b);eid='R'+hashlib.sha256('|'.join(key).encode()).hexdigest()[:16]
        if key in cleaned:
            cleaned[key]['original_edge_ids']+=';'+e['ID'];continue
        source_entity=nodeby[a]['entity_key'];target_entity=nodeby[b]['entity_key']
        candidates=factidx.get((source_entity,r,target_entity),[])
        if r=='PLAYED_FOR':candidates=candidates+factidx.get((source_entity,'LOANED_TO',target_entity),[])
        supported=[f for f in candidates if f['extraction_method']=='infobox']
        if nodeby[b]['type']=='NationalTeam':
            supported=[f for f in supported if agelevel(clean(f['evidence']))==agelevel(nodeby[b]['name'])]
        status='infobox_source_supported' if supported else (('nlp_evidence_needs_review' if any(f['extraction_method']=='nlp_rule' for f in candidates) else 'source_evidence_needs_review') if candidates else 'needs_evidence')
        reasons=[]
        if not supported:reasons.append('not_independently_verified')
        if r in ('TRANSFER_BETWEEN_CLUBS','LOAN_BETWEEN_CLUBS'):reasons.append('missing_player_event_and_time')
        if r.startswith('FAVORED_'):reasons.append('missing_operational_definition_and_usage_data')
        if r in ('TEAMMATE_AT_CLB','COACHED_PLAYER'):reasons.append('needs_shared_team_and_overlapping_dates')
        # Explicit inconsistency: source is player-only in the supplied node table.
        if r in ('CALLED_UP_PLAYER','PROMOTED_PLAYER','FAVORED_AT_CLUB','FAVORED_IN_NATIONAL_TEAM') and nodeby[a]['original_types']=='Cầu thủ':
            reasons.append('source_not_labeled_coach_possible_wrong_person');status='needs_identity_review'
        if any(nodeby[x]['source_status']!='article_resolved_not_fact_checked' for x in (a,b)):
            reasons.append('unresolved_node_source');status='needs_identity_review'
        row=dict(id=eid,source_id=a,target_id=b,relation=r,original_edge_ids=e['ID'],
            original_relation=old,status=status,issues=';'.join(reasons),
            player_id='',event_id='',context_team_id='',start_time='',end_time='',time_status='unknown',source_url='',evidence_count=0)
        matching=supported or candidates
        row['source_url']=';'.join(sorted({f['source_url'] for f in matching}))
        row['evidence_count']=len(matching)
        intervals={(f['start_time'],f['end_time']) for f in matching}
        if len(intervals)==1:
            row['start_time'],row['end_time']=next(iter(intervals))
            row['time_status']='source_interval' if row['start_time'] else 'unknown'
        elif intervals:row['time_status']='multiple_intervals_see_evidence'
        cleaned[key]=row
        changes.append(dict(original_edge_id=e['ID'],new_edge_id=eid,original_source=e['node 1'],new_source=a,
            original_target=e['node 2'],new_target=b,original_relation=old,new_relation=r))
        for f in supported or candidates:
            evidence.append(dict(edge_id=eid,source_url=f['source_url'],revision_id=f['source_revision_id'],
                section=f['section'],evidence=f['evidence'],start_time=f['start_time'],end_time=f['end_time'],method=f['extraction_method']))
    rows=list(cleaned.values());supportedrows=[r for r in rows if r['status']=='infobox_source_supported']
    active={x for r in rows for x in (r['source_id'],r['target_id'])}
    supportednodes={x for r in supportedrows for x in (r['source_id'],r['target_id'])}
    nf=['id','name','type','original_types','original_ids','entity_key','wikipedia_url','source_status']
    ef=['id','source_id','target_id','relation','original_edge_ids','original_relation','status','issues','player_id','event_id','context_team_id','start_time','end_time','time_status','source_url','evidence_count']
    write('nodes_normalized.csv',list(nodeby.values()),nf);write('edges_normalized.csv',rows,ef)
    write('nodes_source_supported.csv',[nodeby[x] for x in sorted(supportednodes)],nf)
    write('edges_source_supported.csv',supportedrows,ef)
    write('edges_need_review.csv',[r for r in rows if r not in supportedrows],ef)
    write('evidence.csv',evidence,['edge_id','source_url','revision_id','section','evidence','start_time','end_time','method'])
    write('node_issues.csv',nodeissues,['original_id','name','url','reason'])
    write('quarantined_edges.csv',quarantine,['original_edge_id','reason','source','target','relation'])
    write('change_log.csv',changes,['original_edge_id','new_edge_id','original_source','new_source','original_target','new_target','original_relation','new_relation'])
    write('source_checks.csv',source_checks,['original_id','original_url','resolved_title','source_status','revision_id'])
    write('node_mapping.csv',[dict(original_id=k,canonical_id=v) for k,v in idmap.items()],['original_id','canonical_id'])
    assert len({n['id'] for n in nodeby.values()})==len(nodeby)
    assert all(r['source_id'] in nodeby and r['target_id'] in nodeby and r['source_id']!=r['target_id'] for r in rows)
    stats=dict(input_nodes=len(originals),input_edges=len(rawedges),normalized_nodes=len(nodeby),normalized_edges=len(rows),
        active_nodes=len(active),isolated_nodes=len(set(nodeby)-active),merged_node_rows=sum(len(n['original_ids'].split(';'))-1 for n in nodeby.values()),
        excluded_node_rows=len(nodeissues),quarantined_edge_rows=len(quarantine),
        supported_nodes=len(supportednodes),supported_edges=len(supportedrows),
        statuses=dict(Counter(r['status'] for r in rows)),relations=dict(Counter(r['relation'] for r in rows)),
        supported_relations=dict(Counter(r['relation'] for r in supportedrows)),
        unresolved_node_sources=sum(n['source_status']=='needs_source_resolution' for n in nodeby.values()),
        node_type_review=sum(n['source_status']=='needs_entity_type_review' for n in nodeby.values()),
        node_target_met=len(nodeby)>=2000,precision=None,
        note='Source support is an automated exact-entity match to Wikipedia Infobox, not an independent >90% accuracy evaluation. Normalized edges include review-only records.')
    save(OUT/'audit_summary.json',stats)
    print(json.dumps(stats,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
