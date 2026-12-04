"""Read-only Wikipedia category census, with cached API responses and langlink dedup.
Counts discovery candidates, NOT validated graph entities. No Wikidata queries.
"""
import csv, hashlib, json, time, urllib.request, urllib.parse, sys
sys.stdout.reconfigure(encoding='utf-8')
from pathlib import Path
from collections import defaultdict

ROOT=Path(__file__).resolve().parent/'survey'
ROOT.mkdir(exist_ok=True)
CACHE=ROOT/'cache'; CACHE.mkdir(exist_ok=True)
SEEDS={
'en':{
'domestic_men':["Vietnamese men's footballers","North Vietnam men's international footballers","South Vietnam men's international footballers"],
'domestic_women':["Vietnamese women's footballers"],
'domestic_coaches':['Vietnamese football managers'],
'foreign_players':["Expatriate men's footballers in Vietnam"],
'foreign_coaches':['Expatriate football managers in Vietnam'],
'league_players':['V.League 1 players','V.League 2 players'],
'clubs':['Football clubs in Vietnam','Defunct football clubs in Vietnam',"Women's football clubs in Vietnam"],
},
'vi':{
'domestic_men':['Cầu thủ bóng đá nam Việt Nam','Cầu thủ đội tuyển bóng đá quốc gia Việt Nam'],
'domestic_women':['Cầu thủ bóng đá nữ Việt Nam'],
'domestic_coaches':['Huấn luyện viên bóng đá Việt Nam','Huấn luyện viên đội tuyển bóng đá quốc gia Việt Nam'],
'foreign_players':['Cầu thủ bóng đá nước ngoài ở Việt Nam'],
'league_players':['Cầu thủ Giải bóng đá vô địch quốc gia Việt Nam','Cầu thủ Giải bóng đá hạng nhất quốc gia Việt Nam'],
'clubs':['Câu lạc bộ bóng đá Việt Nam','Câu lạc bộ bóng đá Việt Nam đã giải thể'],
}}
def api(lang, **params):
    params.update(action='query',format='json',formatversion=2)
    url=f'https://{lang}.wikipedia.org/w/api.php?'+urllib.parse.urlencode(params)
    path=CACHE/(hashlib.sha256(url.encode()).hexdigest()+'.json')
    if path.exists(): return json.loads(path.read_text(encoding='utf-8'))
    for attempt in range(6):
        try:
            time.sleep(1.2)
            req=urllib.request.Request(url,headers={'User-Agent':'FootballGraphSurvey/0.1 (academic feasibility survey; read-only)'})
            with urllib.request.urlopen(req,timeout=40) as r: d=json.load(r)
            if 'error' in d: raise RuntimeError(d['error'])
            path.write_text(json.dumps(d,ensure_ascii=False),encoding='utf-8')
            return d
        except urllib.error.HTTPError as e:
            if e.code not in (429,502,503,504): raise
            delay=min(45,5*2**attempt)
            print(f'Retry {e.code}: {delay}s',flush=True);time.sleep(delay)
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            delay=min(30,5*2**attempt)
            print(f'Network retry: {delay}s',flush=True);time.sleep(delay)
    raise RuntimeError('API retries exhausted')

def csvwrite(name,rows):
    if not rows:return
    with (ROOT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def main():
    inventory={}; counts=[]
    for lang, groups in SEEDS.items():
        for group,cats in groups.items():
            for cat in cats:
                title=('Category:' if lang=='en' else 'Thể loại:')+cat
                cont={};pages=[];subcats=[]
                while True:
                    d=api(lang,list='categorymembers',cmtitle=title,cmlimit=500,**cont)
                    for p in d['query']['categorymembers']:
                        if p['ns']==0:pages.append(p)
                        if p['ns']==14:subcats.append(p['title'])
                    if 'continue' not in d:break
                    cont=d['continue']
                for p in pages:
                    key=(lang,p['pageid'])
                    if key not in inventory:inventory[key]=dict(lang=lang,pageid=p['pageid'],title=p['title'],groups=set())
                    inventory[key]['groups'].add(group)
                counts.append(dict(lang=lang,group=group,category=title,direct_articles=len(pages),
                    subcategories=';'.join(subcats),url=f'https://{lang}.wikipedia.org/wiki/'+urllib.parse.quote(title.replace(' ','_'))))
                print(f'{lang} {group}: {len(pages)} [{cat}]',flush=True)
    csvwrite('category_counts.csv',counts)
    # Fetch only Wikipedia redirects, disambiguation flag and the opposite-language link.
    metadata={};aliases={}
    for lang in SEEDS:
        ids=[str(pid) for l,pid in inventory if l==lang]
        for offset in range(0,len(ids),50):
            cont={}
            while True:
                d=api(lang,pageids='|'.join(ids[offset:offset+50]),prop='langlinks|pageprops',
                    ppprop='disambiguation',lllang='vi' if lang=='en' else 'en',lllimit=500,redirects=1,**cont)
                for r in d['query'].get('redirects',[]):aliases[(lang,r['from'])]=r['to']
                for p in d['query']['pages']:
                    metadata[lang,p['title']]=p
                if 'continue' not in d:break
                cont=d['continue']
            print(f'metadata {lang}: {min(offset+50,len(ids))}/{len(ids)}',flush=True)
    parent={}
    def find(k):
        parent.setdefault(k,k)
        if parent[k]!=k:parent[k]=find(parent[k])
        return parent[k]
    def union(a,b):parent[find(a)]=find(b)
    rows=[]
    for (lang,pid),v in inventory.items():
        title=v['title']; seen=set()
        while (lang,title) in aliases and title not in seen:
            seen.add(title);title=aliases[lang,title]
        p=metadata.get((lang,title),{})
        excluded=title.startswith(('List of ','Danh sách ')) or 'disambiguation' in p.get('pageprops',{})
        key=(lang,title);find(key)
        for link in p.get('langlinks',[]):union(key,(link['lang'],link['title']))
        rows.append(dict(lang=lang,pageid=pid,title=v['title'],canonical_title=title,
            groups=';'.join(sorted(v['groups'])),excluded=excluded,
            opposite_language_title=';'.join(x['title'] for x in p.get('langlinks',[])),
            url=f'https://{lang}.wikipedia.org/wiki/'+urllib.parse.quote(title.replace(' ','_'))))
    entities=defaultdict(list)
    for r in rows:
        r['entity_key']=':'.join(find((r['lang'],r['canonical_title'])))
        if not r['excluded']:entities[r['entity_key']].append(r)
    csvwrite('article_inventory.csv',rows)
    groupcounts={g:len({r['entity_key'] for r in rows if not r['excluded'] and g in r['groups'].split(';')})
        for g in {g for groups in SEEDS.values() for g in groups}}
    people={k for k,rs in entities.items() if any(any(g!='clubs' for g in r['groups'].split(';')) for r in rs)}
    core={k for k,rs in entities.items() if any(any(g.startswith('domestic') for g in r['groups'].split(';')) for r in rs)}
    result=dict(survey_date='2026-11-06',raw_unique_language_pages=len(rows),
        excluded_list_or_disambiguation_pages=sum(r['excluded'] for r in rows),
        candidate_entities_after_redirect_and_langlink_merge=len(entities),
        people_candidates=len(people),domestic_people_candidates=len(core),
        club_only_candidates=len(set(entities)-people),group_counts_non_additive=groupcounts,
        remaining_to_2000_candidates=max(0,2000-len(entities)),
        note='Selected direct categories only, not an exhaustive census. Candidate counts are not verified entities. Missing language links can leave duplicates; article types and club renamings need review. Teams/academies and people only mentioned in lists are not fully inventoried.')
    (ROOT/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=True,indent=2),flush=True)

if __name__=='__main__':main()
