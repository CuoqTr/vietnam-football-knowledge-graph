"""Prepare independent manual audits; never infer factual accuracy from unit tests."""
import argparse,csv,json,random,sys
sys.stdout.reconfigure(encoding='utf-8')
from collections import Counter,defaultdict
from wiki_client import DATA,save

def rows(name):
    return list(csv.DictReader((DATA/'output'/name).open(encoding='utf-8-sig')))

def prepare():
    pools={'infobox':rows('evidence.csv'),'nlp':rows('nlp_candidates.csv')}
    audit=[]
    for method,pool in pools.items():
        # Uniform over evidence assertions, not over graph edges or relation types.
        sample=random.Random(20261107).sample(pool,min(200,len(pool)))
        for r in sample:
            audit.append(dict(candidate_id=r['candidate_id'],method=method,
                relation=r['relation'],source_id=r.get('source_id',''),target_id=r.get('target_id',''),
                source_key=r.get('source_key',''),target_key=r.get('target_key',''),
                source_url=r['source_url'],section=r['section'],evidence=r['evidence'],
                correct=None,reviewer='',notes=''))
    path=DATA/'output'/'manual_audit.json'
    if path.exists():raise SystemExit('Audit already exists: preserve labels; create a separately named holdout.')
    save(path,audit);print(f'Created {len(audit)} unlabeled audit assertions: {path}')

def score():
    path=DATA/'output'/'manual_audit.json'
    data=json.loads(path.read_text(encoding='utf-8'))
    if any(type(x['correct']) is not bool or not x['reviewer'].strip() for x in data):
        raise SystemExit('Incomplete labels: every item needs correct=true/false and an independent reviewer. No accuracy claim generated.')
    results={}
    for method in sorted({x['method'] for x in data}):
        sample=[x for x in data if x['method']==method];n=len(sample);k=sum(x['correct'] for x in sample)
        p=k/n;z=1.96;den=1+z*z/n
        centre=(p+z*z/(2*n))/den
        margin=z*((p*(1-p)/n+z*z/(4*n*n))**.5)/den
        results[method]=dict(n=n,correct=k,assertion_precision=p,wilson95=[centre-margin,centre+margin],
            by_relation={r:dict(n=sum(x['relation']==r for x in sample),correct=sum(x['correct'] for x in sample if x['relation']==r)) for r in {x['relation'] for x in sample}},
            recall=None,f1=None,note='Precision over sampled assertions only; recall requires a separately annotated sentence corpus. Do not tune on this holdout.')
    save(DATA/'output'/'evaluation.json',results);print(json.dumps(results,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=['prepare','score']);a=p.parse_args()
    prepare() if a.command=='prepare' else score()
