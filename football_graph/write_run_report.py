"""Validate exported CSV integrity and write a human-readable run summary."""
import csv,json
from collections import Counter
from urllib.parse import urlparse
from wiki_client import DATA,save

def rows(name):
    with (DATA/'output'/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))

def main():
    out=DATA/'output';s=json.loads((out/'stats.json').read_text(encoding='utf-8'))
    nodes=rows('nodes.csv');edges=rows('edges.csv');evidence=rows('evidence.csv');nlp=rows('nlp_candidates.csv')
    ids={n['id'] for n in nodes};eids={e['id'] for e in edges}
    assert len(ids)==len(nodes) and len(eids)==len(edges)
    assert all(e['source_id'] in ids and e['target_id'] in ids for e in edges)
    assert {e['edge_id'] for e in evidence}==eids
    assert all(urlparse(e['source_url']).hostname in ('en.wikipedia.org','vi.wikipedia.org') and e['evidence'] for e in evidence)
    assert all(not e['start_time'] or not e['end_time'] or int(e['start_time'])<=int(e['end_time']) for e in edges)
    assert len(nodes)==s['nodes'] and len(edges)==s['edges']
    ready=[r for r in nlp if r['reason']=='nlp_requires_manual_validation']
    qa=dict(csv_integrity_passed=True,nodes=len(nodes),edges=len(edges),
        nlp_total=len(nlp),nlp_resolved_in_scope=len(ready),
        nlp_resolved_relation_counts=dict(Counter(r['relation'] for r in ready)),
        unknown_date_edges=sum(e['time_status']=='unknown' for e in edges),
        semantic_accuracy_evaluated=False)
    save(out/'integrity_report.json',qa)
    lines=['# Kết quả pipeline ngày 07/11/2026','',
        '**Đã chạy đến giai đoạn NLP luật; chưa đánh giá độ chính xác thực tế.**','',
        '| Chỉ tiêu | Kết quả |','|---|---:|',
        f"| Trang hạt giống theo ngôn ngữ | {s['seed_language_pages']} |",
        f"| Tổng trang nguồn và trang xác minh đích | {s['source_pages']} |",
        f"| Nút trong graph tự động | {s['nodes']} |",
        f"| Cạnh có khoảng thời gian riêng | {s['edges']} |",
        f"| Bộ ba nguồn–quan hệ–đích khác nhau | {s['unique_relationship_triples']} |",
        f"| Loại quan hệ thực có trong graph Infobox | {s['observed_relation_types']} |",
        f"| Ứng viên NLP tổng | {len(nlp)} |",
        f"| Ứng viên NLP đã giải quyết kiểu hai đầu và không bị loại theo mốc thời gian | {len(ready)} |",
        f"| Cạnh graph chưa có năm bắt đầu | {qa['unknown_date_edges']} |",'',
        'Các ứng viên NLP chưa được cộng vào số cạnh graph. Mốc năm chưa rõ vẫn cần duyệt. Nút CLB/đội tuyển bao gồm lịch sử sự nghiệp ngoài Việt Nam. Các con số này là kết quả tự động, chưa phải chứng nhận dữ liệu đúng >90%.','',
        '## Quan hệ graph Infobox','']
    lines += [f'- {k}: {v}' for k,v in s['relation_counts'].items()]
    lines += ['', '## Quan hệ NLP đã qua kiểm tra kiểu và thời gian','']
    lines += [f'- {k}: {v}' for k,v in qa['nlp_resolved_relation_counts'].items()]
    lines += ['', '## Ví dụ ứng viên HLV–cầu thủ cần duyệt','']
    examples=[]
    for r in ready:
        if r['relation'] in ('CALLED_UP_PLAYER','PROMOTED_PLAYER','DISCOVERED_PLAYER','TRAINED_PLAYER'):
            examples.append(r)
        if len(examples)==6:break
    for r in examples:
        lines.append(f"- {r['source_key']} → {r['relation']} → {r['target_key']}. [Nguồn]({r['source_url']}).")
    lines += ['', '## Phần còn lại','',
        '- Gán nhãn độc lập và đo precision; tạo corpus câu có nhãn đầy đủ để đo recall/F1.',
        '- Duyệt quan hệ NLP và các mốc thời gian chưa rõ; chưa đạt yêu cầu 10 loại quan hệ đã xác minh.',
        '- Hoàn thiện sự kiện chuyển nhượng có CLB nguồn–đích, đội tuyển/nhiệm kỳ cho triệu tập và ngữ cảnh đào tạo trẻ.',
        '- Neo4j, thuật toán mạng và báo cáo cuối kỳ chưa thuộc lượt triển khai đến NLP này.',
        '', 'Xem PIPELINE.md ở thư mục football_graph để chạy lại và hiểu từng tệp đầu ra.']
    (out/'RUN_REPORT.md').write_text('\n'.join(lines),encoding='utf-8')
    print(json.dumps(qa,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
