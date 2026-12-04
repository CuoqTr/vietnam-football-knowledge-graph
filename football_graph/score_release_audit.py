"""Score a completed independent review; never manufacture missing labels."""
import csv,json,math
from pathlib import Path

p=Path(__file__).resolve().parent/'release'
rows=list(csv.DictReader((p/'independent_audit_200.csv').open(encoding='utf-8-sig')))
if len(rows)!=200 or len({r['edge_id'] for r in rows})!=200:
    raise SystemExit('Expected 200 distinct frozen sample edges.')
if any(r['correct'] not in ('0','1') or not r['reviewer'].strip() for r in rows):
    raise SystemExit('Incomplete: every row requires correct=0/1 and a reviewer; do not infer missing labels.')
n=len(rows);k=sum(int(r['correct']) for r in rows);rate=k/n;z=1.95996398454
den=1+z*z/n;center=(rate+z*z/(2*n))/den
half=z*math.sqrt(rate*(1-rate)/n+z*z/(4*n*n))/den
result=dict(sample_size=n,correct=k,precision=rate,wilson_95=[center-half,center+half],
    sample_above_90=rate>0.9,lower_bound_above_90=center-half>0.9,
    note='Source-consistency precision on reviewed sample; not recall or proof every edge is correct.')
(p/'independent_audit_result.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result,indent=2))
