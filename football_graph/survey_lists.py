"""Supplement category survey with a Wikipedia list; keep list entries as candidates."""
import json,re,csv
from survey_scale import api,ROOT,csvwrite

title='List of foreign footballers in Vietnam'
d=api('en',titles=title,prop='revisions',rvprop='ids|content',rvslots='main')
p=d['query']['pages'][0];rev=p['revisions'][0]
text=rev['slots']['main']['content']
(ROOT/'foreign_players_list.wikitext').write_text(text,encoding='utf-8')
inventory=list(csv.DictReader((ROOT/'article_inventory.csv').open(encoding='utf-8-sig')))
known={}
for row in inventory:
    if row['lang']=='en':
        for field in ('title','canonical_title'):known[row[field].replace('_',' ')]=row['entity_key']
    elif row['opposite_language_title']:
        known[row['opposite_language_title'].replace('_',' ')]=row['entity_key']
section='';entries=[]
for line in text.splitlines():
    if line.startswith('=='):
        section=line.strip('= ').split('{{')[0].strip()
    if not section or section in ('Naturalized Vietnamese players','References','Notes'):continue
    if not line.startswith('*'):continue
    parts=re.split(r'\s+[–—-]\s+',line.lstrip('* ').strip(),maxsplit=1)
    if len(parts)!=2:continue
    person=re.sub(r'\{\{.*?\}\}', '',parts[0]).replace("'''",'').replace("''",'').strip()
    links=re.findall(r'\[\[([^]|]+)(?:\|([^]]+))?\]\]',person)
    target=links[0][0].strip() if links else ''
    label=(links[0][1] or links[0][0]) if links else re.sub(r'<[^>]+>','',person).strip()
    entries.append(dict(name=label,linked_title=target,country_section=section,
        matched_entity_key=known.get(target.replace('_',' '),'') if target else '',
        club_time_markup=parts[1],source_revision=rev['revid']))
csvwrite('foreign_list_entries.csv',entries)
unique={ (r['linked_title'] or r['name']) for r in entries}
unlinked={r['name'] for r in entries if not r['linked_title']}
unmatched={r['linked_title'] for r in entries if r['linked_title'] and not r['matched_entity_key']}
result=dict(list_revision=rev['revid'],player_bullet_rows=len(entries),
    unique_raw_player_identifiers=len(unique),unique_unlinked_names=len(unlinked),
    unique_linked_titles_not_matched_to_inventory=len(unmatched),
    matched_inventory_entities=len({r['matched_entity_key'] for r in entries if r['matched_entity_key']}),
    note='Do not add these counts to category totals. Plain names need identity checks; unmatched titles may be redirects, red links or aliases. Naturalized-player table excluded to avoid double counting. This is a list-row survey, not validated graph data.')
(ROOT/'list_summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=True,indent=2))
