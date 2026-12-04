"""Find Wikipedia roster candidates without turning ambiguous names into nodes."""
import csv,json,re,sys
from collections import Counter
from pathlib import Path
from extract_relations import mw,clean

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'assignment_network'

def main():
    inv=list(csv.DictReader((ROOT/'survey/article_inventory.csv').open(encoding='utf-8-sig')))
    keys={r['lang']+'_'+r['pageid'] for r in inv if 'clubs' in r['groups'].split(';')}
    rows=[]
    for key in sorted(keys):
        path=ROOT/'pipeline_data/pages'/(key+'.json')
        if not path.exists():continue
        p=json.loads(path.read_text(encoding='utf-8'));text=p['wikitext']
        for match in re.finditer(r'\{\{(?:football squad player|fs player)\b',text,re.I):
            depth=0;end=None
            for token in re.finditer(r'\{\{|\}\}',text[match.start():]):
                depth+=1 if token[0]=='{{' else -1
                if depth==0:end=match.start()+token.end();break
            if end is None:continue
            raw=text[match.start():end]
            t=mw.parse(raw).filter_templates(recursive=False)[0]
            if not t.has('name'):continue
            name=str(t.get('name').value).strip()
            links=mw.parse(name).filter_wikilinks()
            linked=str(links[0].title).strip() if len(links)==1 else ''
            nat=str(t.get('nat').value).strip() if t.has('nat') else ''
            nat2=str(t.get('nat2').value).strip() if t.has('nat2') else ''
            vietnam=bool({nat.casefold(),nat2.casefold()} & {'vie','vietnam','việt nam','vn','vnm'})
            rows.append(dict(name=clean(name),linked_title=linked,language=p['lang'],club_page=p['title'],
                        nationality_field=nat,nationality_field2=nat2,vietnam_flag=vietnam,
                        source_url=f"https://{p['lang']}.wikipedia.org/w/index.php?oldid={p['revision_id']}",
                        evidence=raw,status='needs_identity_time_and_membership_review'))
    with (OUT/'roster_candidates.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    summary=dict(roster_rows=len(rows),vietnam_flag_rows=sum(r['vietnam_flag'] for r in rows),
        distinct_raw_vietnam_names=len({r['name'] for r in rows if r['vietnam_flag']}),
        distinct_linked_vietnam_keys=len({(r['language'],r['linked_title']) for r in rows if r['vietnam_flag'] and r['linked_title']}),
        vietnam_unlinked_rows=sum(r['vietnam_flag'] and not r['linked_title'] for r in rows),
        note='Counts are discovery candidates, not unique validated people. Do not sum with graph nodes; no year inferred from retrieval date.')
    (OUT/'roster_survey.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2))

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8');main()
