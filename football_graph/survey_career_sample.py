"""Exploratory deterministic sample: count linked clubs in senior-career fields only.
These are candidate links, not verified graph entities or inferred transfers.
"""
import csv,json,random,re
from survey_scale import api,ROOT,csvwrite
rows=list(csv.DictReader((ROOT/'article_inventory.csv').open(encoding='utf-8-sig')))
pool=[r for r in rows if r['lang']=='en' and 'foreign_players' in r['groups']]
sample=random.Random(20261106).sample(sorted(pool,key=lambda x:x['title']),30)
results=[]; clubs=set(); field_count=0
for i in range(0,len(sample),10):
    batch=sample[i:i+10]
    d=api('en',pageids='|'.join(r['pageid'] for r in batch),prop='revisions',rvprop='ids|content',rvslots='main')
    for p in d['query']['pages']:
        rev=p['revisions'][0];text=rev['slots']['main']['content']
        fields=re.findall(r'^\s*\|\s*clubs\d+\s*=\s*(.*)$',text,re.M|re.I)
        targets=set()
        for field in fields:
            # Ignore comments/references; retain Wikipedia article targets, not display labels.
            field=re.sub(r'<!--.*?-->|<ref\b[^>]*>.*?</ref>', '',field,flags=re.I)
            for target in re.findall(r'\[\[([^\]|#]+)(?:[^\]]*)\]\]',field):
                if ':' not in target: targets.add(target.strip())
        clubs.update(targets);field_count+=len(fields)
        results.append(dict(title=p['title'],revision_id=rev['revid'],senior_career_rows=len(fields),
            unique_linked_clubs=len(targets),club_article_targets=';'.join(sorted(targets))))
    print(f'sample {min(i+10,len(sample))}/{len(sample)}',flush=True)
csvwrite('career_sample.csv',results)
summary=dict(sample_size=len(sample),selection_seed=20261106,
    pages_with_recognized_career_rows=sum(r['senior_career_rows']>0 for r in results),
    pages_without_recognized_career_rows=sum(r['senior_career_rows']==0 for r in results),
    senior_career_rows=field_count,unique_raw_club_link_targets=len(clubs),
    mean_career_rows=field_count/len(sample),
    caveat='Includes worldwide career clubs, NOT restricted to Vietnam. Club redirects/renamings not resolved. No projection to population; no precision claim.')
(ROOT/'career_sample_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(summary,ensure_ascii=True,indent=2))
