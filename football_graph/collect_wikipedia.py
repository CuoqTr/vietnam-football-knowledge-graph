"""Collect male football seeds from the audited survey. No breadth-first world crawl."""
import argparse,csv,sys
from wiki_client import ROOT,DATA,readjson,download,save
sys.stdout.reconfigure(encoding='utf-8')

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--limit',type=int,default=0)
    parser.add_argument('--language',choices=['en','vi','both'],default='both')
    args=parser.parse_args()
    rows=list(csv.DictReader((ROOT/'survey/article_inventory.csv').open(encoding='utf-8-sig')))
    selected={}
    for row in rows:
        groups=set(row['groups'].split(';'))
        if row['excluded']=='True' or not groups.intersection({'domestic_men','domestic_coaches','foreign_players','foreign_coaches','league_players'}):continue
        if args.language!='both' and row['lang']!=args.language:continue
        selected[row['lang'],row['canonical_title']]=row
    seeds=list(selected.values())
    if args.limit:seeds=seeds[:args.limit]
    manifest=readjson(DATA/'seeds.json',{})
    for row in seeds:manifest[row['lang']+':'+row['canonical_title']]=row
    save(DATA/'seeds.json',manifest)
    existing={(p['lang'],p['title']) for path in (DATA/'pages').glob('*.json') if (p:=readjson(path))}
    for lang in ('en','vi'):
        todo=[r['canonical_title'] for r in seeds if r['lang']==lang and (lang,r['canonical_title']) not in existing]
        for i in range(0,len(todo),50):
            download(lang,todo[i:i+50]);print(f'Collected {lang}: {min(i+50,len(todo))}/{len(todo)}',flush=True)
    print(f'Seed manifest: {len(manifest)} language pages',flush=True)

if __name__=='__main__':main()
