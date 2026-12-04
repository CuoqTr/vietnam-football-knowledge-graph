"""Collect linked roster biographies and missing domestic seeds; resumable Wikipedia only."""
import argparse
import csv
import json
import re
from collections import Counter
from wiki_client import ROOT, DATA, download, readjson, save
from extract_relations import titlekey
from resolve_entities import canonical


def plan(include_women=False, include_foreign=False):
    aliases = readjson(DATA/'aliases.json', {})
    pages = [readjson(p) for p in (DATA/'pages').glob('*.json')]
    existing = {titlekey(p['lang'], p['title']) for p in pages}
    # A langlink proves an existing bilingual identity, so do not request it twice.
    for p in pages:
        existing.update(titlekey(ll['lang'], ll['title']) for ll in p.get('langlinks', []))
    wanted = {}
    with (ROOT/'survey/article_inventory.csv').open(encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            groups = set(r['groups'].split(';'))
            if r['excluded']=='True':
                continue
            if (groups & {'domestic_men', 'domestic_coaches', 'clubs'}
                or (include_women and 'domestic_women' in groups)
                or (include_foreign and groups & {'foreign_players','foreign_coaches','league_players'})):
                if not include_women and 'domestic_women' in groups:
                    continue
                wanted[titlekey(r['lang'], r['canonical_title'])] = 'domestic_category'
    with (ROOT/'assignment_network/roster_candidates.csv').open(encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            if r['vietnam_flag']=='True' and r['linked_title']:
                wanted[titlekey(r['language'], r['linked_title'])] = 'linked_Vietnam_roster'
    exclusions=ROOT/'assignment_network_v2/excluded_records.csv'
    if exclusions.exists():
        with exclusions.open(encoding='utf-8-sig') as f:
            for r in csv.DictReader(f):
                if r['reason']=='unresolved_endpoint' and re.search(
                    r'Vietnam|Việt Nam|Câu lạc bộ|Đội bóng đá|Hà Nội|Hanoi|Ho Chi Minh|Hồ Chí Minh|Gia Định|Ninh Thuận|Thái Nguyên|Thanh Hóa|PVF|NutiFood',r['target_key'],re.I):
                    wanted[r['target_key']]='domestic_endpoint_discovery'
    # Remember redlinks/missing pages already confirmed by the API, avoiding
    # endless requests to titles that cannot produce source biographies.
    missing=set(readjson(DATA/'expanded_missing_titles.json',[]))
    pending = {k:v for k,v in wanted.items() if canonical(k, aliases) not in existing and k not in missing}
    save(DATA/'expanded_collection_plan.json', dict(include_women=include_women,include_foreign=include_foreign,
         requested=len(wanted), cached=sum(canonical(k,aliases) in existing for k in wanted),
         missing_title_candidates=sorted(missing),pending=pending))
    return pending


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--women', action='store_true')
    p.add_argument('--foreign', action='store_true')
    p.add_argument('--online', action='store_true')
    args=p.parse_args()
    pending=plan(args.women,args.foreign)
    print(json.dumps(dict(pending=len(pending), reasons=dict(Counter(pending.values())))), flush=True)
    if not args.online:
        return
    for lang in ('en','vi'):
        titles=[k.split(':',1)[1] for k in pending if k.startswith(lang+':')]
        for i in range(0,len(titles),40):
            batch=titles[i:i+40]
            records=download(lang,batch)
            aliases=readjson(DATA/'aliases.json',{})
            returned={titlekey(lang,p['title']) for p in records.values()}
            missing=set(readjson(DATA/'expanded_missing_titles.json',[]))
            missing.update(titlekey(lang,t) for t in batch if canonical(titlekey(lang,t),aliases) not in returned)
            save(DATA/'expanded_missing_titles.json',sorted(missing))
            print(f'Collected expanded {lang}: {min(i+40,len(titles))}/{len(titles)}',flush=True)
    plan(args.women,args.foreign)


if __name__=='__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    main()
