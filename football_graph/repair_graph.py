"""Repair the supplied export conservatively; stdlib only, no external data service.
Run: python repair_graph.py [path/to/knowledge_graph.txt]
Reviewed facts live in reviewed_facts.json. Unverified legacy rows never enter edges.csv.
"""
import csv
import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'output'

def norm(value):
    return ' '.join(unicodedata.normalize('NFC', value).split())

def ident(prefix, *values):
    return prefix + hashlib.sha256('\x1f'.join(values).encode()).hexdigest()[:16]

def write_csv(name, rows, fields):
    with (OUT / name).open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

def main():
    OUT.mkdir(exist_ok=True)
    original = ROOT / 'input_original.txt'
    if len(sys.argv) > 1:
        data = Path(sys.argv[1]).read_bytes()
        if original.exists() and original.read_bytes() != data:
            raise ValueError('Original snapshot already exists and differs; use a separate project.')
        original.write_bytes(data)
    text = original.read_text(encoding='utf-8-sig')
    declarations, raw_edges = [], []
    for line_no, line in enumerate(text.splitlines(), 1):
        m = re.fullmatch(r'(player|coach|club):\s*(.+)', line)
        if m:
            declarations.append((m[1], norm(m[2]), line_no))
        m = re.fullmatch(r'(.+?) --\[([^]]+)\]--> (.+)', line)
        if m:
            raw_edges.append((*map(norm, m.groups()), line_no))
    # These exact fragments are quarantined for this input only, not a general NER rule.
    fragments = set('Mã FIFA|Từ SEA|Hà Tĩ|Mỹ S|Lê Sỹ|Lê P|Cờ H|Tú Số|Sư Tử|Nữ Bộ|Hà Nộ|Cổ độ|Hồ C|Lê N|Võ H|Hà Á'.split('|'))
    grouped = defaultdict(list)
    for kind, name, line_no in declarations:
        grouped[kind, name].append(line_no)
    node_review = []
    for (kind, name), lines in grouped.items():
        node_review.append(dict(candidate_id=ident('c_',kind,name),name=name,
            claimed_type=kind, source_lines=';'.join(map(str,lines)),
            status='quarantined_fragment' if name in fragments else 'needs_identity_review',
            canonical_id='', wikipedia_url='', evidence=''))
    # Same display name is NOT enough to merge people or historical clubs.
    names = {n for _, n, _ in declarations}
    endpoints = {n for a, _, b, _ in raw_edges for n in (a,b)}
    for name in sorted(endpoints - names):
        node_review.append(dict(candidate_id=ident('missing_',name),name=name,
            claimed_type='unknown',source_lines='',status='missing_declaration',
            canonical_id='',wikipedia_url='',evidence=''))
    grouped_edges = defaultdict(list)
    for a, rel, b, line_no in raw_edges:
        grouped_edges[a,rel,b].append(line_no)
    edge_review = []
    for (a, rel, b), lines in grouped_edges.items():
        reason = ['missing_wikipedia_evidence']
        if a not in names or b not in names:
            reason.append('missing_node_declaration')
        if rel == 'COACH_TRAINED':
            reason.append('ambiguous_relation')
        if rel.startswith('TRANSFERRED_'):
            reason.append('missing_transfer_event_and_time')
        edge_review.append(dict(candidate_id=ident('ce_',a,rel,b),source_name=a,
            original_relation=rel,target_name=b,source_lines=';'.join(map(str,lines)),
            duplicate_count=len(lines)-1,status='needs_review',issues=';'.join(reason),
            proposed_relation='',source_id='',target_id='',start_time='',end_time='',
            wikipedia_url='',evidence='',reviewer='',decision=''))
    facts = json.loads((ROOT/'reviewed_facts.json').read_text(encoding='utf-8'))
    schema = json.loads((ROOT/'relation_schema.json').read_text(encoding='utf-8'))
    nodes, edges = {}, []
    for fact in facts:
        source = fact['wikipedia_url']
        assert urlparse(source).hostname in {'en.wikipedia.org','vi.wikipedia.org'}
        assert fact['evidence_summary'] and fact['source_section']
        spec = schema[fact['relation']]
        assert fact['source_type'] in spec['source_types']
        assert fact['target_type'] in spec['target_types']
        for side in ('source','target'):
            key = fact[side+'_key']
            record = dict(id=key,name=fact[side+'_name'],type=fact[side+'_type'])
            assert key not in nodes or nodes[key] == record
            nodes[key] = record
        edge = {k:fact.get(k,'') for k in ['relation','start_time','end_time',
            'wikipedia_url','revision_id','source_section','evidence_summary','notes']}
        edge.update(source_id=fact['source_key'],target_id=fact['target_key'],
            status='source_checked',extraction_method='manual_wikipedia_review',
            checked_on='2026-11-06',event_id='')
        edge['id'] = ident('e_',edge['source_id'],edge['relation'],edge['target_id'],
            edge['start_time'],edge['end_time'])
        edges.append(edge)
    assert len({e['id'] for e in edges}) == len(edges)
    assert all(e['source_id'] in nodes and e['target_id'] in nodes for e in edges)
    write_csv('nodes.csv',list(nodes.values()),['id','name','type'])
    write_csv('edges.csv',edges,['id','source_id','relation','target_id','start_time',
        'end_time','event_id','wikipedia_url','revision_id','source_section',
        'evidence_summary','extraction_method','status','checked_on','notes'])
    # Record supported legacy claims without pretending names alone resolve all identities.
    old_to_new = {'PLAYS_FOR':'PLAYED_FOR', 'PLAYED_FOR_TEAM':'REPRESENTED_NATIONAL_TEAM',
        'COACH_MANAGED':'HEAD_COACH_OF', 'CAPTAIN':'CAPTAIN_OF'}
    for row in edge_review:
        matches = [f for f in facts if f['source_name']==row['source_name']
            and f['target_name']==row['target_name']
            and f['relation']==old_to_new.get(row['original_relation'])]
        if matches:
            f = matches[0]
            row.update(status='supported_by_reviewed_fact',proposed_relation=f['relation'],
                source_id=f['source_key'],target_id=f['target_key'],
                start_time=f['start_time'],end_time=f['end_time'],
                wikipedia_url=f['wikipedia_url'],evidence=f['evidence_summary'],
                reviewer='assistant_source_check',decision='use_reviewed_edges_csv',issues='')
        if (row['source_name'],row['original_relation'],row['target_name']) == (
                'Lê Quốc Vượng','TRANSFERRED_TO','Hoàng Anh Gia Lai'):
            f = next(f for f in facts if f['source_name']=='Lê Quốc Vượng' and f['relation']=='LOANED_TO')
            row.update(status='corrected_relation',proposed_relation='LOANED_TO',
                source_id=f['source_key'],target_id=f['target_key'],start_time='2003',end_time='2003',
                wikipedia_url=f['wikipedia_url'],evidence=f['evidence_summary'],
                reviewer='assistant_source_check',decision='replace_with_loan',issues='')
        if row['source_name']=='Nguyễn Công Phượng' and row['original_relation']=='PLAYS_FOR' and row['target_name'] in {'Hà Nội','Becamex Bình Dương'}:
            row.update(status='excluded_unsupported',decision='exclude_from_reviewed_graph',
                wikipedia_url='https://en.wikipedia.org/wiki/Nguy%E1%BB%85n_C%C3%B4ng_Ph%C6%B0%E1%BB%A3ng',
                evidence='Mục Hồ Chí Minh City nêu các CLB này là đối thủ; Infobox không liệt kê là CLB sự nghiệp.',
                reviewer='assistant_source_check',issues='opponent_context_not_membership')
    write_csv('nodes_review.csv',node_review,list(node_review[0]))
    write_csv('edges_review.csv',edge_review,list(edge_review[0]))
    counts = Counter(e['relation'] for e in edges)
    stats = dict(original_node_lines=len(declarations),original_edge_lines=len(raw_edges),
        original_unique_typed_names=len(grouped),original_unique_triples=len(grouped_edges),
        original_relation_types=len({r for _,r,_,_ in raw_edges}),
        duplicate_node_lines=len(declarations)-len(grouped),
        duplicate_edge_lines=len(raw_edges)-len(grouped_edges),
        quarantined_unique_fragments=sum(n['status']=='quarantined_fragment' for n in node_review),
        missing_endpoint_names=sorted(endpoints-names),
        reviewed_nodes=len(nodes),reviewed_edges=len(edges),
        observed_relation_counts=dict(counts),defined_relation_types=len(schema),
        precision=None,recall=None,f1=None,
        evaluation_note='Source checking is not independent evaluation; no >90% claim.')
    (OUT/'stats.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf-8')
    lines=['BẢN SỬA CÓ ĐỐI CHIẾU WIKIPEDIA — TẬP MẪU',
        f'Nút: {len(nodes)} | Cạnh: {len(edges)} | Loại quan hệ thực có: {len(counts)}',
        'Chưa đạt quy mô đề tài; chưa đánh giá precision/recall độc lập.',
        'Các dòng cũ chưa xác minh nằm trong nodes_review.csv và edges_review.csv.',
        'Bằng chứng dưới đây là diễn giải, không phải trích dẫn nguyên văn.','', 'NÚT:']
    lines += [f"{n['id']} | {n['type']} | {n['name']}" for n in nodes.values()]
    lines += ['', 'CẠNH:']
    for e in edges:
        lines += [f"{nodes[e['source_id']]['name']} --[{e['relation']}]--> {nodes[e['target_id']]['name']}",
            f"  Thời gian: {e['start_time']} — {e['end_time']}",
            f"  Nguồn: {e['wikipedia_url']} | {e['source_section']}",
            f"  Bằng chứng diễn giải: {e['evidence_summary']}",f"  Ghi chú: {e['notes']}"]
    (OUT/'knowledge_graph_fixed.txt').write_text('\n'.join(lines),encoding='utf-8')
    print(json.dumps(stats,ensure_ascii=True,indent=2))

if __name__ == '__main__':
    main()
