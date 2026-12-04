"""Wikipedia-only resumable client. Stores source responses, redirects and langlinks."""
import hashlib,json,time,urllib.request,urllib.parse,urllib.error
from pathlib import Path
from datetime import datetime,timezone

ROOT=Path(__file__).resolve().parent
DATA=ROOT/'pipeline_data'
for folder in ('cache','pages','output'):(DATA/folder).mkdir(parents=True,exist_ok=True)

def readjson(p,default=None):
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else default

def save(p,obj):
    temp=p.with_suffix(p.suffix+'.tmp')
    temp.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
    temp.replace(p)

def query(lang,**params):
    assert lang in ('en','vi')
    params.update(action='query',format='json',formatversion=2)
    url=f'https://{lang}.wikipedia.org/w/api.php?'+urllib.parse.urlencode(params)
    cache=DATA/'cache'/(hashlib.sha256(url.encode()).hexdigest()+'.json')
    if cache.exists():return readjson(cache)
    for attempt in range(7):
        try:
            time.sleep(2)
            req=urllib.request.Request(url,headers={'User-Agent':'VietnamFootballGraph/0.1 (academic research; Wikipedia-only; cached requests)'})
            with urllib.request.urlopen(req,timeout=35) as res:result=json.load(res)
            if 'error' in result:raise ValueError(result['error'])
            save(cache,result);return result
        except (urllib.error.URLError,TimeoutError,ConnectionError) as e:
            if isinstance(e,urllib.error.HTTPError) and e.code not in (429,500,502,503,504):raise
            delay=min(45,5*2**attempt)
            print(f'Wikipedia retry {attempt+1}, {delay}s',flush=True);time.sleep(delay)
    raise RuntimeError('Wikipedia unavailable; rerun resumes from cache')

def download(lang,titles):
    """Persist immutable-revision source text and page metadata, return alias mappings."""
    params=dict(titles='|'.join(titles),prop='revisions|langlinks|pageprops',
        rvprop='ids|timestamp|content',rvslots='main',redirects=1,
        ppprop='disambiguation',lllang='vi' if lang=='en' else 'en',lllimit=500)
    cont={}; mappings={}; records={}
    while True:
        d=query(lang,**params,**cont)
        for key in ('normalized','redirects','converted'):
            for r in d['query'].get(key,[]):mappings[r['from']]=r['to']
        for p in d['query']['pages']:
            if p.get('missing') or p.get('invalid'):continue
            if p['ns']!=0:continue
            pid=p['pageid']
            if pid not in records:records[pid]=p
            else:
                if 'revisions' in p:records[pid]['revisions']=p['revisions']
                records[pid].setdefault('langlinks',[]).extend(p.get('langlinks',[]))
        if 'continue' not in d:break
        cont=d['continue']
    for p in records.values():
        if 'revisions' not in p:continue
        rev=p['revisions'][0]
        record=dict(lang=lang,pageid=p['pageid'],title=p['title'],revision_id=rev['revid'],
            revision_timestamp=rev['timestamp'],retrieved_at=datetime.now(timezone.utc).isoformat(),
            wikitext=rev['slots']['main']['content'],langlinks=p.get('langlinks',[]),
            disambiguation='disambiguation' in p.get('pageprops',{}))
        save(DATA/'pages'/f'{lang}_{p["pageid"]}.json',record)
    aliasfile=DATA/'aliases.json'; aliases=readjson(aliasfile,{})
    aliases.update({lang+':'+a:lang+':'+b for a,b in mappings.items()});save(aliasfile,aliases)
    return records
