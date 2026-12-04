"""All-career domestic Vietnamese football graph, with revision-bound evidence.

The old assignment snapshot is never modified. No roster-only name becomes a
person, and no repeated season or bilingual article becomes an extra edge.
"""
import argparse
import csv
import hashlib
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

from wiki_client import ROOT, DATA, readjson, save
from extract_relations import clean, football_box, infobox_facts, titlekey, linked, mw
from resolve_entities import canonical
from build_dataset import classify, agelevel
from build_topic_network import vietnamese_statement, graphml

OUT=ROOT/'assignment_network_v2'
PERSONAL={'CALLED_UP_PLAYER','PROMOTED_PLAYER','DISCOVERED_PLAYER','TRAINED_PLAYER','FAVORED_PLAYER'}
NF=['id','name','type','research_role','source_pages','wikipedia_urls']
EF=['id','source_id','relation','target_id','periods','methods','source_urls','original_edge_ids','verification_status']
VF=['edge_id','source_url','source_revision_id','section','evidence','start_time','end_time','method','origin']


def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def write(name,rows,fields):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(rows)


def digest(*parts):
    return hashlib.sha256('|'.join(parts).encode()).hexdigest()[:20]


def explicit_vietnamese(lead):
    return vietnamese_statement(lead) or bool(re.search(
        r'\b(?:is|was) (?:an?|the) (?:(?:retired|former|professional)\s+)*Vietnamese(?=\s|[,.;])',lead,re.I))


def domestic_club_lead(lead):
    """Nationality of an owner alone is not the country of the club."""
    return bool(re.search(
        r'\bVietnamese\s+(?:(?:professional|association|women.s|men.s|youth|football)\s+)*(?:club|academy|team)\b|'
        r'(?:based|located|trụ sở|đặt tại|đại diện|tại)[^.]{0,160}(?:\bVietnam\b|Việt Nam)',lead,re.I))


def main(include_women=False, include_foreign=False):
    OUT.mkdir(exist_ok=True)
    pages={}
    for path in sorted((DATA/'pages').glob('*.json')):
        p=readjson(path);pages[titlekey(p['lang'],p['title'])]=p
    aliases=readjson(DATA/'aliases.json',{})
    parent={}
    def find(k):
        parent.setdefault(k,k)
        if parent[k]!=k:parent[k]=find(parent[k])
        return parent[k]
    def union(a,b):
        a,b=find(a),find(b)
        if a!=b:parent[max(a,b)]=min(a,b)
    for k,p in pages.items():
        find(k)
        for ll in p.get('langlinks',[]):
            other=canonical(titlekey(ll['lang'],ll['title']),aliases)
            if other in pages:union(k,other)
    for k in aliases:
        target=canonical(k,aliases)
        if target in pages:union(k,target)
    variants=defaultdict(list)
    for k,p in pages.items():variants[find(k)].append(p)
    inv=read(ROOT/'survey/article_inventory.csv')
    clubpages={r['lang']+':'+r['pageid'] for r in inv if 'clubs' in r['groups'].split(';') and r['excluded']=='False'}
    female_keys={titlekey(r['lang'],r['canonical_title']) for r in inv if 'domestic_women' in r['groups'].split(';')}
    foreign_keys={titlekey(r['lang'],r['canonical_title']) for r in inv
                  if r['excluded']=='False' and set(r['groups'].split(';')) & {'foreign_players','foreign_coaches','league_players'}}
    seeds=readjson(DATA/'seeds.json',{})
    types=readjson(DATA/'type_cache_v1.json',{})
    reviewed_domestic=set()
    page_ids={f"{p['lang']}:{p['pageid']}":p for p in pages.values()}
    for review in readjson(ROOT/'domestic_scope_reviews.json',[]):
        p=page_ids.get(review['source_page'])
        if p and p['revision_id']==review['revision_id'] and review['evidence'] in clean(re.split(r'(?m)^==',p['wikitext'])[0]):
            if review['decision']=='include_domestic_academy':reviewed_domestic.add(review['source_page'])
    nodes={};keyids={};people=set();allowed=set();scope=[];personpages={};females=set()
    for group in variants.values():
        kinds=set()
        for p in group:
            ck=f"{p['lang']}:{p['pageid']}:{p['revision_id']}"
            if ck not in types:types[ck]=classify(p,seeds)
            if types[ck] not in {'Excluded','UnresolvedType'}:kinds.add(types[ck])
        kind=next(iter(kinds)) if len(kinds)==1 else 'UnresolvedType'
        if kind=='UnresolvedType':
            for p in group:
                if re.search(r'\{\{\s*(?:đội tuyển bóng đá nữ quốc gia(?: 2)?|infobox national football team)\s*[|\n}]',p['wikitext'],re.I):
                    kind='NationalTeam';break
        # Academy pages often have no supported club Infobox. Their own lead
        # must explicitly identify a Vietnamese football academy.
        if kind=='UnresolvedType' and not any(p.get('disambiguation') or p['title'].startswith(('List of ','Danh sách ')) for p in group):
            for p in group:
                if not re.search(r'football academy|học viện bóng đá|trung tâm đào tạo bóng đá',p['wikitext'][:5000],re.I):continue
                lead=clean(re.split(r'(?m)^==',p['wikitext'])[0])
                if re.search(r'football academy|học viện bóng đá|trung tâm đào tạo bóng đá',lead,re.I) and domestic_club_lead(lead):
                    kind='Academy';break
        anchor=min(group,key=lambda p:(p['lang']!='en',p['pageid']))
        nid=f"wp_{anchor['lang']}_{anchor['pageid']}"
        pref=next((p for p in group if p['lang']=='vi'),anchor)
        node=dict(id=nid,name=pref['title'],type=kind,research_role='',
                  source_pages=';'.join(f"{p['lang']}:{p['pageid']}" for p in group),
                  wikipedia_urls=';'.join(f"https://{p['lang']}.wikipedia.org/w/index.php?oldid={p['revision_id']}" for p in group))
        nodes[nid]=node
        for p in group:keyids[titlekey(p['lang'],p['title'])]=nid
        ok=False;reason='outside_scope_or_unresolved'
        if kind=='Person':
            vietnam=False;female=False;excluded_sport=False
            for p in group:
                box=football_box(p['wikitext'])
                body=p['wikitext'].replace(str(box),'',1) if box else p['wikitext']
                lead=clean(re.split(r'(?m)^==',body)[0])[:2000]
                vietnam=vietnam or explicit_vietnamese(lead)
                female=female or titlekey(p['lang'],p['title']) in female_keys or bool(re.search(r'female|women.s|cầu thủ (?:bóng đá )?nữ',lead,re.I))
                excluded_sport=excluded_sport or bool(re.search(r'futsal|bóng đá trong nhà|beach soccer|bóng đá bãi biển',lead,re.I))
            foreign=include_foreign and any(titlekey(p['lang'],p['title']) in foreign_keys for p in group)
            ok=(vietnam or foreign) and not excluded_sport and (include_women or not female)
            reason=('explicit_Vietnamese_biography_all_career' if vietnam else 'domestic_participant_category_all_career') if ok else 'nationality_gender_or_sport_needs_review'
            if ok:
                people.add(nid);personpages[nid]=group
                node['research_role']='vietnamese_person' if vietnam else 'foreign_domestic_participant'
                if female:females.add(nid)
        elif kind in {'Club','Academy'}:
            ok=bool(set(node['source_pages'].split(';')) & (clubpages | reviewed_domestic))
            # Also allow a club's own explicit location statement, not its name.
            if not ok:
                for p in group:
                    lead=clean(re.split(r'(?m)^==',p['wikitext'])[0])
                    if re.search(r'(?:football club|câu lạc bộ bóng đá|football academy|học viện bóng đá)',lead,re.I) and domestic_club_lead(lead):
                        ok=True
            if kind=='Academy':ok=True
            reason='domestic_club_inventory_or_explicit_lead' if ok else reason
        elif kind=='NationalTeam':
            ok=bool(re.search(r'Vietnam|Việt Nam',node['name'],re.I)) and not bool(re.search(r'women|nữ|futsal|beach|bãi biển|South Vietnam|North Vietnam|Việt Nam Cộng hòa|Việt Nam Dân chủ',node['name'],re.I))
            if include_women and re.search(r'Vietnam|Việt Nam',node['name'],re.I) and not re.search(r'futsal|beach|bãi biển|South Vietnam|North Vietnam|Cộng hòa|Dân chủ',node['name'],re.I):ok=True
            reason='Vietnam_national_team_age_level_preserved' if ok else reason
        if ok:allowed.add(nid)
        scope.append(dict(node_id=nid,name=node['name'],included=ok,reason=reason,wikipedia_urls=node['wikipedia_urls']))
    # A downloaded page's langlink can resolve its opposite-language title
    # even when that counterpart's full text has not been downloaded. Identity
    # comes from Wikipedia metadata, never from a similar-looking name.
    counterpart_ids=defaultdict(set)
    for key,p in pages.items():
        for ll in p.get('langlinks',[]):
            target=canonical(titlekey(ll['lang'],ll['title']),aliases)
            counterpart_ids[target].add(keyids[key])
    for key,ids in counterpart_ids.items():
        if key not in keyids and len(ids)==1:keyids[key]=next(iter(ids))
    save(DATA/'type_cache_v1.json',types)
    groups={};evidence=[];excluded=[]
    def add(src,rel,dst,start,end,ev,method,origin):
        key=(src,rel,dst)
        if src==dst:return
        if key not in groups:
            groups[key]=dict(id='A'+digest(*key),source_id=src,relation=rel,target_id=dst,intervals=set(),methods=set(),urls=set(),origins=set())
        g=groups[key];g['intervals'].add((start,end));g['methods'].add(method);g['origins'].add(origin)
        g['urls'].add(ev['source_url'])
        evidence.append(dict(ev,edge_id=g['id'],start_time=start,end_time=end,method=method,origin=origin))
    for i,(src,ps) in enumerate(sorted(personpages.items()),1):
        for p in ps:
            facts,issues=infobox_facts(p)
            for f in facts:
                dst=keyids.get(canonical(f['target_key'],aliases));reason=''
                rel=f['relation']
                if not dst:reason='unresolved_endpoint'
                elif dst not in allowed:reason='outside_domestic_scope'
                elif nodes[dst]['type'] not in {'Club','Academy','NationalTeam'}:reason='target_type'
                elif nodes[src]['research_role']=='foreign_domestic_participant' and nodes[dst]['type']=='NationalTeam':reason='foreign_participant_national_team_not_in_scope'
                elif f['start_time'] and f['end_time'] and int(f['start_time'])>int(f['end_time']):reason='invalid_time_interval'
                # Redirects/captions must not erase reserve teams or age levels.
                field=f['evidence'].split('\n')[-1].split('=',1)[-1]
                mentions=linked(field)
                label=mentions[0][1] if len(mentions)==1 else ''
                if not reason and nodes[dst]['type']=='NationalTeam' and agelevel(label)!=agelevel(nodes[dst]['name']):
                    # Some Wikipedia articles cover U18/U19/U20 together. Keep
                    # the age explicitly stated in the biography, not redirect age.
                    level=agelevel(label)
                    if level and re.search(r'Vietnam|Việt Nam',label,re.I):
                        female_team=bool(re.search(r'women|nữ',label,re.I))
                        literal='vn_national_'+('women_' if female_team else 'men_')+'u'+level
                        if literal not in nodes:
                            original=nodes[dst]
                            nodes[literal]=dict(id=literal,name=f"Đội tuyển bóng đá {'nữ ' if female_team else ''}U-{level} Việt Nam",type='NationalTeam',research_role='',source_pages=original['source_pages'],wikipedia_urls=original['wikipedia_urls'])
                            allowed.add(literal)
                            scope.append(dict(node_id=literal,name=nodes[literal]['name'],included=True,reason='explicit_literal_age_label_in_biography_umbrella_team_article',wikipedia_urls=nodes[literal]['wikipedia_urls']))
                        dst=literal
                    else:reason='national_team_age_mismatch'
                if not reason and re.search(r'\b(?:B|II|U[ -]?\d{2}|under[ -]?\d{2}|reserves)\b',label) and not re.search(r'\b(?:B|II|U[ -]?\d{2}|under[ -]?\d{2}|reserves)\b',nodes[dst]['name']):reason='reserve_caption_points_to_parent'
                if dst and 'Công an Thành phố Hồ Chí Minh (1975)' in nodes[dst]['name']:
                    # This is the former Cang Sai Gon/Ho Chi Minh City club,
                    # renamed in 2025, not the police team dissolved in 2002.
                    if re.search(r'Công an|Cong An|Police',label,re.I) and (not f['start_time'] or int(f['start_time'])<2025):
                        reason='historical_club_identity_needs_review'
                if reason:
                    excluded.append(dict(source_id=src,relation=rel,target_key=f['target_key'],reason=reason,source_url=f['source_url'],evidence=f['evidence']))
                    continue
                # A loan stays one affiliation relation, not duplicated PLAYED_FOR.
                # Without a source club it is a spell, not a verified movement event.
                if rel=='LOANED_TO':rel='LOAN_SPELL_AT'
                if rel=='REPRESENTED_NATIONAL_TEAM':rel='NATIONAL_TEAM_MEMBER'
                if rel=='HEAD_COACH_OF':rel='HEAD_COACH_NATIONAL_TEAM' if nodes[dst]['type']=='NationalTeam' else 'HEAD_COACH_CLUB'
                ev=dict(source_url=f['source_url'],source_revision_id=f['source_revision_id'],section=f['section'],evidence=f['evidence'])
                add(src,rel,dst,f['start_time'],f['end_time'],ev,'infobox_all_career',f['candidate_id'])
        if i%100==0:print(f'Expanded extraction: {i}/{len(personpages)} people, {len(groups)} triples',flush=True)
    club_coach_added=0
    if include_foreign:
        # A domestic club's own manager field also establishes a coach's
        # domestic participation, even when their category list is incomplete.
        for key,p in sorted(pages.items()):
            club=keyids[key]
            if club not in allowed or nodes[club]['type']!='Club':continue
            for box in mw.parse(p['wikitext']).filter_templates(recursive=False):
                if str(box.name).strip().casefold() not in {'infobox football club','hộp thông tin câu lạc bộ bóng đá','thông tin câu lạc bộ bóng đá'}:continue
                params={str(v.name).strip().casefold():str(v.value).strip() for v in box.params}
                title=params.get('mgrtitle','')
                if re.search(r'director|chủ tịch|giám đốc|president|owner',clean(title),re.I):continue
                for field in ('manager','huấn luyện viên','hlv trưởng'):
                    if field not in params:continue
                    targets=linked(params[field])
                    if len(targets)!=1:continue
                    coach=keyids.get(canonical(titlekey(p['lang'],targets[0][0]),aliases))
                    if not coach or nodes[coach]['type']!='Person':continue
                    if coach not in allowed:
                        allowed.add(coach);people.add(coach)
                        nodes[coach]['research_role']='domestic_coach_nationality_unresolved'
                        for s in scope:
                            if s['node_id']==coach:s.update(included=True,reason='explicit_domestic_club_manager_field')
                    rel='HEAD_COACH_CLUB'
                    if (coach,rel,club) in groups:continue
                    ev=dict(source_url=f"https://{p['lang']}.wikipedia.org/w/index.php?oldid={p['revision_id']}",
                            source_revision_id=p['revision_id'],section='Infobox',
                            evidence=f'| mgrtitle = {title}\n| {field} = {params[field]}')
                    add(coach,rel,club,'','',ev,'club_infobox_manager',f"{p['lang']}:{p['pageid']}")
                    club_coach_added+=1
    roster_added=0
    # Current first-team rosters are an additional affiliation source. Resolve
    # the player link to an existing biography; never turn an unlinked name into
    # a person. Skip any pair already having a senior/loan career affiliation.
    roster_heading=re.compile(r'^(?:current squad|first[- ]team squad|players|đội hình(?: hiện tại| chính| cầu thủ)?|cầu thủ hiện tại)$',re.I)
    for key,p in sorted(pages.items()):
        club=keyids[key]
        if club not in allowed or nodes[club]['type']!='Club':continue
        code=mw.parse(p['wikitext'])
        for section in code.get_sections(include_lead=False,flat=True):
            headings=section.filter_headings()
            if not headings or not roster_heading.fullmatch(clean(headings[0].title)):continue
            for t in section.filter_templates():
                if str(t.name).strip().casefold() not in {'football squad player','fs player'} or not t.has('name'):continue
                mentions=linked(str(t.get('name').value))
                if len(mentions)!=1:continue
                src=keyids.get(canonical(titlekey(p['lang'],mentions[0][0]),aliases))
                if src not in people:continue
                if any((src,r,club) in groups for r in ('PLAYED_FOR','LOAN_SPELL_AT','LOANED_TO')):continue
                # Outgoing loans and trialists must not become home affiliations.
                other=clean(str(t.get('other').value)) if t.has('other') else ''
                if re.search(r'loan(?:ed)? (?:out|to)|cho .*mượn|trial',other,re.I):continue
                rel='LOAN_SPELL_AT' if re.search(r'on loan from|mượn từ',other,re.I) else 'PLAYED_FOR'
                ev=dict(source_url=f"https://{p['lang']}.wikipedia.org/w/index.php?oldid={p['revision_id']}",
                        source_revision_id=p['revision_id'],section=clean(headings[0].title),evidence=str(t))
                add(src,rel,club,'','',ev,'linked_current_first_team_roster',f"{p['lang']}:{p['pageid']}")
                roster_added+=1
    # Preserve only previously source-reviewed direct and movement assertions.
    old=ROOT/'assignment_network'
    oldnodes={n['id']:n for n in read(old/'nodes.csv')}
    remap={}
    for k,n in oldnodes.items():
        matches={nid for nid,node in nodes.items() if set(n['source_pages'].split(';')) & set(node['source_pages'].split(';'))}
        if len(matches)==1:remap[k]=next(iter(matches))
    evindex=defaultdict(list)
    for ev in read(old/'evidence.csv'):evindex[ev['edge_id']].append(ev)
    oldmapping={}
    for e in read(old/'edges.csv'):
        if e['relation'] not in PERSONAL | {'TRANSFERRED_TO','LOANED_TO'}:continue
        src,dst=remap.get(e['source_id']),remap.get(e['target_id'])
        if not src or not dst or dst not in allowed:continue
        if e['relation'] in PERSONAL and (dst not in people or nodes[dst]['research_role']!='vietnamese_person'):continue
        if e['relation'] in PERSONAL and nodes[src]['research_role'] in {'foreign_domestic_participant','domestic_coach_nationality_unresolved'}:
            nodes[src]['research_role']='related_coach'
        if src not in allowed:
            if e['relation'] not in PERSONAL:continue
            allowed.add(src);nodes[src]['research_role']='related_coach'
            for s in scope:
                if s['node_id']==src:s.update(included=True,reason='direct_source_supported_coach_of_Vietnamese_player')
        for ev in evindex[e['id']]:
            add(src,e['relation'],dst,ev['start_time'],ev['end_time'],ev,ev['method'],e['id'])
        oldmapping[e['id']]='A'+digest(src,e['relation'],dst)
    for e in read(old/'edges.csv'):
        if e['relation'] not in {'HEAD_COACH_CLUB','HEAD_COACH_NATIONAL_TEAM','ASSISTANT_COACH_OF'}:continue
        src,dst=remap.get(e['source_id']),remap.get(e['target_id'])
        if not src or not dst or src not in allowed or dst not in allowed:continue
        if nodes[src]['research_role']!='related_coach':continue
        for ev in evindex[e['id']]:
            add(src,e['relation'],dst,ev['start_time'],ev['end_time'],ev,ev['method'],e['id'])
    result=[]
    for g in groups.values():
        result.append(dict(id=g['id'],source_id=g['source_id'],relation=g['relation'],target_id=g['target_id'],
            periods=json.dumps(sorted(g['intervals']),ensure_ascii=False),methods=';'.join(sorted(g['methods'])),
            source_urls=';'.join(sorted(g['urls'])),original_edge_ids=';'.join(sorted(g['origins'])),
            verification_status='source_supported_pending_independent_review'))
    # The same loan spell is already documented by the validated event edge.
    validated_loans={(e['source_id'],e['target_id']) for e in result if e['relation']=='LOANED_TO'}
    result=[e for e in result if not (e['relation']=='LOAN_SPELL_AT' and (e['source_id'],e['target_id']) in validated_loans)]
    edgeids={e['id'] for e in result}
    evidence=[v for v in evidence if v['edge_id'] in edgeids]
    evidence=list({json.dumps({k:str(v.get(k,'')) for k in VF},sort_keys=True):v for v in evidence}.values())
    used={e[k] for e in result for k in ('source_id','target_id')}
    nrows=[nodes[k] for k in sorted(used)]
    assert used <= allowed
    assert edgeids=={v['edge_id'] for v in evidence}
    assert len(result)==len({(e['source_id'],e['relation'],e['target_id']) for e in result})
    write('nodes.csv',nrows,NF);write('edges.csv',result,EF);write('evidence.csv',evidence,VF)
    write('scope_decisions.csv',scope,['node_id','name','included','reason','wikipedia_urls'])
    write('excluded_records.csv',excluded,['source_id','relation','target_key','reason','source_url','evidence'])
    write('people_nodes.csv',[n for n in nrows if n['type']=='Person'],NF)
    write('people_edges.csv',[e for e in result if e['relation'] in PERSONAL],EF)
    for e in read(old/'edges.csv'):
        src,dst=remap.get(e['source_id']),remap.get(e['target_id'])
        if src and dst:
            eid='A'+digest(src,e['relation'],dst)
            if eid in edgeids:oldmapping[e['id']]=eid
    events=read(old/'movement_events.csv')
    for e in events:
        e['edge_id']=oldmapping.get(e['edge_id'],'')
        e['source_spell_edge_id']=oldmapping.get(e.get('source_spell_edge_id',''),'')
        for k in ('player_id','from_club_id','to_club_id'):e[k]=remap.get(e[k],'')
    write('movement_events.csv',[e for e in events if e['edge_id'] in edgeids],list(events[0]))
    contexts=read(old/'coach_player_context.csv')
    for c in contexts:
        c['edge_id']=oldmapping.get(c['edge_id'],'')
        for k in ('coach_id','player_id','team_id'):
            if k in c:c[k]=remap.get(c[k],'')
        c['matching_tenure_edge_ids']=json.dumps([oldmapping[k] for k in json.loads(c.get('matching_tenure_edge_ids') or '[]') if k in oldmapping])
        c['recorded_coach_team_tenures']=json.dumps([dict(edge_id=e['id'],periods=json.loads(e['periods'])) for e in result if e['source_id']==c.get('coach_id') and e['target_id']==c.get('team_id') and e['relation']=='HEAD_COACH_NATIONAL_TEAM'])
    write('coach_player_context.csv',[c for c in contexts if c['edge_id'] in edgeids],list(contexts[0]))
    graphml(OUT/'network.graphml',nrows,result)
    fingerprint=hashlib.sha256(json.dumps(sorted(result,key=lambda e:e['id']),sort_keys=True).encode()).hexdigest()
    audit='review_'+fingerprint[:12]+'.csv'
    if not (OUT/audit).exists():
        sample=random.Random(20261107).sample(sorted(result,key=lambda e:e['id']),min(200,len(result)))
        write(audit,[dict(edge_id=e['id'],source_name=nodes[e['source_id']]['name'],relation=e['relation'],target_name=nodes[e['target_id']]['name'],correct='',reviewer='',notes='') for e in sample],['edge_id','source_name','relation','target_name','correct','reviewer','notes'])
    counts=Counter(e['relation'] for e in result)
    stats=dict(nodes=len(nrows),people=sum(n['type']=='Person' for n in nrows),edges=len(result),
        node_types=dict(Counter(n['type'] for n in nrows)),relation_counts=dict(counts),relation_types=len(counts),
        nodes_required=1000,edges_required=5000,relation_types_required=10,
        node_shortfall=max(0,1000-len(nrows)),edge_shortfall=max(0,5000-len(result)),
        size_pass=len(nrows)>=1000 and len(result)>=5000,
        quantitative_pass=len(nrows)>=1000 and len(result)>=5000 and len(counts)>=10,
        submission_ready=False,precision=None,source='Wikipedia EN/VI only',
        include_women=include_women,include_foreign=include_foreign,women_people=len(used & females),
        research_roles=dict(Counter(n['research_role'] for n in nrows if n['type']=='Person')),
        time_scope='all source-recorded career intervals; unknown dates remain blank',
        dataset_fingerprint=fingerprint,audit_file=audit,evidence_records=len(evidence),
        roster_added_affiliations=roster_added,
        club_infobox_added_coach_relations=club_coach_added,
        excluded_reasons=dict(Counter(e['reason'] for e in excluded)),
        limitations=['Independent identity/source review pending; technical tests do not measure precision.',
                     'Roster names without resolved biographies are discovery candidates only.',
                     'LOAN_SPELL_AT describes a loan affiliation, not a verified two-club movement.',
                     'Domestic club inventory includes multiple divisions and historical clubs; not a V.League-1-only graph.'])
    save(OUT/'stats.json',stats)
    (OUT/'README.md').write_text(make_readme(stats),encoding='utf-8')
    print(json.dumps(stats,ensure_ascii=False,indent=2),flush=True)


def make_readme(s):
    meanings={
        'PLAYED_FOR':'Cầu thủ → CLB: thuộc đội một theo lịch sử sự nghiệp/đội hình có nguồn; không khẳng định số lần ra sân.',
        'NATIONAL_TEAM_MEMBER':'Cầu thủ → đội tuyển: lịch sử đội tuyển, phân biệt cấp tuổi; không suy HLV triệu tập.',
        'YOUTH_TRAINED_AT':'Cầu thủ → CLB/học viện: lịch sử đào tạo trẻ.',
        'HEAD_COACH_CLUB':'HLV → CLB: vai trò HLV trưởng.',
        'HEAD_COACH_NATIONAL_TEAM':'HLV → đội tuyển: vai trò HLV trưởng.',
        'ASSISTANT_COACH_OF':'HLV → đội: vai trò trợ lý.',
        'YOUTH_COACH_OF':'HLV → đội: vai trò HLV đào tạo trẻ theo Infobox.',
        'LOAN_SPELL_AT':'Cầu thủ → CLB nhận mượn: giai đoạn thi đấu theo diện cho mượn; chưa xác định CLB cho mượn.',
        'LOANED_TO':'Cầu thủ → CLB nhận mượn: sự kiện có CLB đi/đến và mùa trong movement_events.csv.',
        'TRANSFERRED_TO':'Cầu thủ → CLB đến: sự kiện có CLB đi/đến và mùa trong movement_events.csv.',
        'CALLED_UP_PLAYER':'HLV → cầu thủ: văn bản nêu chính HLV triệu tập.',
        'PROMOTED_PLAYER':'HLV → cầu thủ: văn bản nêu đôn lên đội một.',
        'DISCOVERED_PLAYER':'HLV → cầu thủ: văn bản nêu phát hiện cầu thủ.',
        'FAVORED_PLAYER':'HLV → cầu thủ: mô tả sử dụng định tính kế thừa; cần kiểm định kỹ, không đại diện phút thi đấu.',
    }
    relations='\n'.join(f'| {k} | {meanings[k]} | {v} |' for k,v in s['relation_counts'].items())
    return f'''# Mạng bóng đá Việt Nam — toàn bộ sự nghiệp, mục tiêu 1.000/5.000

**Số thực tế: {s['nodes']:,} nút, {s['edges']:,} cạnh, {s['people']:,} người.**
Còn thiếu {s['node_shortfall']:,} nút và {s['edge_shortfall']:,} cạnh. Đạt số lượng: {s['size_pass']}.
Chưa kiểm định precision; `submission_ready=false`. Không tuyên bố độ chính xác >90%.

## Phạm vi

- Người Việt Nam được phần mở đầu bài tiểu sử xác nhận. Ngoại binh/HLV thuộc danh mục người hoạt động tại Việt Nam: {s['include_foreign']}; chỉ tính quan hệ CLB trong nước. HLV có bằng chứng trực tiếp tới cầu thủ Việt Nam được giữ riêng.
- Bóng đá sân 11 người; gồm các hạng đấu, CLB lịch sử và các cấp đội tuyển Việt Nam. Thu thập bóng đá nữ: {s['include_women']}.
- Toàn bộ sự nghiệp nguồn ghi nhận; bỏ giới hạn 2000–2025. Không suy ra năm kết thúc từ ngày thu thập.
- Chỉ giữ CLB và học viện trong nước; không đưa CLB nước ngoài trong sự nghiệp của bất kỳ ai vào tăng nút.
- Nút là người, CLB và đội tuyển; chỉ tính nút có cạnh. Cạnh duy nhất theo nguồn–quan hệ–đích, không nhân theo mùa hoặc ngôn ngữ.
- Định danh qua page_id, chuyển hướng và langlink Wikipedia; không gộp theo tên gần giống. Người trong danh sách đội hình chưa có tiểu sử xác định vẫn là ứng viên.
- Đội hình chính hiện tại chỉ bổ sung quan hệ CLB khi liên kết cầu thủ giải quyết được tới tiểu sử đã định danh, và cặp người–CLB chưa có quan hệ thi đấu/cho mượn. Không suy năm từ ngày tải. `PLAYED_FOR` là lịch sử thuộc đội một theo nguồn, không khẳng định có lần ra sân chính thức. Lượt này thêm {s['roster_added_affiliations']} quan hệ theo cách đó.
- Trường HLV của Infobox CLB trong nước bổ sung {s['club_infobox_added_coach_relations']} quan hệ HLV trưởng còn thiếu; không gán nhiệm kỳ từ ngày tải. Quốc tịch HLV chưa rõ được ghi riêng, không tự gán là người Việt Nam hoặc nước ngoài.
- Giữ nguyên bản cũ `../assignment_network/`; bản này không sửa hai CSV gốc.

## Quan hệ

| Quan hệ | Ý nghĩa | Số cạnh |
|---|---|---:|
{relations}

`LOAN_SPELL_AT`: giai đoạn thi đấu cho CLB nhận mượn theo Infobox, chưa khẳng định CLB cho mượn. Không nhân đôi thành `PLAYED_FOR`.
`LOANED_TO`/`TRANSFERRED_TO` kế thừa sự kiện có hai CLB và mùa đã đối chiếu từ bản cũ. Không suy chuyển nhượng từ hai dòng sự nghiệp liền nhau.
Quan hệ HLV–cầu thủ cần bằng chứng trực tiếp; không suy từ trùng nhiệm kỳ. Các quan hệ cũ vẫn chờ kiểm định độc lập.

## Dữ liệu và tái tạo

- `nodes.csv`, `edges.csv`, `network.graphml`: mạng chính, mở GraphML bằng Gephi.
- `evidence.csv`: bằng chứng và URL `oldid` cho từng cạnh.
- `scope_decisions.csv`, `excluded_records.csv`: quyết định phạm vi và bản ghi chưa được nhận.
- `people_nodes.csv`, `people_edges.csv`: lớp người và quan hệ trực tiếp.
- `stats.json`: số lượng, điều kiện đạt và fingerprint.
- `{s['audit_file']}`: mẫu 200 cạnh để kiểm định độc lập, chưa gán nhãn.

Chạy tại thư mục dự án:

```powershell
python football_graph/collect_expanded_scope.py --online{' --women' if s['include_women'] else ''}{' --foreign' if s['include_foreign'] else ''}
python football_graph/rebuild_expanded_network.py{' --women' if s['include_women'] else ''}{' --foreign' if s['include_foreign'] else ''}
python -m unittest discover -s football_graph -p "test_*.py"
```

Không dùng số nút/cạnh để suy precision. Chỉ công bố >90% sau khi có mẫu đánh giá có nhãn và phương pháp lấy mẫu.
'''


if __name__=='__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    p=argparse.ArgumentParser();p.add_argument('--women',action='store_true');p.add_argument('--foreign',action='store_true');args=p.parse_args()
    main(args.women,args.foreign)
