"""Resolve linked endpoints through Wikipedia redirects/langlinks; no fuzzy-name merges."""
import sys
from wiki_client import DATA,readjson,download,save

def canonical(k,aliases):
    seen=set()
    while k in aliases and k not in seen:
        seen.add(k);k=aliases[k]
    return k

def main():
    facts=readjson(DATA/'candidates.json',[])
    aliases=readjson(DATA/'aliases.json',{})
    pages=[readjson(path) for path in (DATA/'pages').glob('*.json')]
    existing={p['lang']+':'+p['title'] for p in pages}
    # Reuse the counterpart already downloaded, based on explicit Wikipedia langlinks.
    # This is identity metadata from Wikipedia, not a fuzzy title match.
    for p in pages:
        for ll in p.get('langlinks',[]):
            counterpart=ll['lang']+':'+ll['title']
            if counterpart not in existing and counterpart not in aliases:
                aliases[counterpart]=p['lang']+':'+p['title']
    save(DATA/'aliases.json',aliases)
    keys={canonical(f[side+'_key'],aliases) for f in facts for side in ('source','target')}
    missing=sorted(keys-existing)
    for lang in ('en','vi'):
        titles=[k.split(':',1)[1] for k in missing if k.startswith(lang+':')]
        for i in range(0,len(titles),50):
            download(lang,titles[i:i+50]);print(f'Resolved endpoints {lang}: {min(i+50,len(titles))}/{len(titles)}',flush=True)
    save(DATA/'resolution_manifest.json',dict(requested_endpoint_keys=len(keys),previously_cached=len(keys&existing),requested_new=len(missing)))

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8');main()
