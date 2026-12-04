"""Build the Vietnamese-player/coach research network from frozen Wikipedia sources.

Keep direct personal relationships separate from career affiliations. Never infer
personal relationships from overlapping careers, or transfers from adjacent clubs.
"""
import csv
import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

from extract_relations import clean, football_box

ROOT = Path(__file__).resolve().parent
RELEASE = ROOT / 'release'
OUT = ROOT / 'topic_network'
PERSONAL = {'CALLED_UP_PLAYER', 'PROMOTED_PLAYER', 'DISCOVERED_PLAYER',
            'TRAINED_PLAYER', 'FAVORED_PLAYER'}


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def write_csv(name, rows, fields):
    with (OUT / name).open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fields, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)


def identity(*parts):
    return 'T' + hashlib.sha256('|'.join(parts).encode()).hexdigest()[:20]


def vietnamese_statement(text):
    """A source statement, not a birthplace/name/national-team inference."""
    return bool(re.search(
        r'\b(?:is|was) (?:an? |the )(?:retired |former )?Vietnamese(?: former| professional| international| football| retired| coach| manager| player)|'
        r'người Việt Nam|(?:cầu thủ|huấn luyện viên) bóng đá Việt Nam|nhập (?:quốc tịch|tịch) Việt Nam', text, re.I))


def tenure_matches(edges, coach, team, year):
    if not team or not year:
        return []
    return [e['id'] for e in edges if e['source_id'] == coach
            and e['target_id'] == team and e['relation'] == 'HEAD_COACH_OF'
            and any(a and int(a) <= int(year) and (not b or int(year) <= int(b))
                    for a, b in json.loads(e['periods']))]


def graphml(path, nodes, edges):
    ns = 'http://graphml.graphdrawing.org/xmlns'
    ET.register_namespace('', ns)
    tag = lambda s: '{' + ns + '}' + s
    root = ET.Element(tag('graphml'))
    for key, domain in [('name', 'node'), ('type', 'node'), ('research_role', 'node'),
                        ('relation', 'edge'), ('periods', 'edge'), ('source_urls', 'edge')]:
        ET.SubElement(root, tag('key'), {'id': key, 'for': domain,
                                      'attr.name': key, 'attr.type': 'string'})
    graph = ET.SubElement(root, tag('graph'), id='VietnamFootball', edgedefault='directed')
    for n in nodes:
        node = ET.SubElement(graph, tag('node'), id=n['id'])
        for k in ('name', 'type', 'research_role'):
            ET.SubElement(node, tag('data'), key=k).text = n.get(k, '')
    for e in edges:
        edge = ET.SubElement(graph, tag('edge'), id=e['id'],
                             source=e['source_id'], target=e['target_id'])
        for k in ('relation', 'periods', 'source_urls'):
            ET.SubElement(edge, tag('data'), key=k).text = e.get(k, '')
    ET.ElementTree(root).write(path, encoding='utf-8', xml_declaration=True)


def main():
    OUT.mkdir(exist_ok=True)
    nodes = {n['id']: n for n in read_csv(RELEASE / 'vn_football_nodes.csv')}
    base = read_csv(RELEASE / 'vn_football_edges.csv')
    evidence = read_csv(RELEASE / 'edge_evidence.csv')
    ev = defaultdict(list)
    for item in evidence:
        ev[item['edge_id']].append(item)
    pages = {}

    def page(key):
        if key not in pages:
            p = ROOT / 'pipeline_data/pages' / (key.replace(':', '_') + '.json')
            pages[key] = json.loads(p.read_text(encoding='utf-8'))
        return pages[key]

    core, scope = set(), []
    for n in nodes.values():
        if n['type'] != 'Person':
            continue
        statements = []
        for key in n['source_pages'].split(';'):
            p = page(key)
            text = p['wikitext']
            box = football_box(text)
            if box is not None:
                text = text.replace(str(box), '', 1)
            lead = clean(re.split(r'(?m)^==', text)[0])[:1800]
            if vietnamese_statement(lead):
                statements.append((lead, f"https://{p['lang']}.wikipedia.org/w/index.php?oldid={p['revision_id']}"))
        if statements:
            core.add(n['id'])
        scope.append(dict(person_id=n['id'], name=n['name'],
                          status='explicit_vietnamese_statement' if statements else 'outside_core_or_needs_review',
                          evidence=statements[0][0] if statements else '',
                          source_url=statements[0][1] if statements else ''))

    # The IDs below refer to source-reviewed sentences in the existing release.
    # Team levels remain literal: U19 must not silently become U20 via redirects.
    contexts = {
        'c_6601c799eabb64af9e37': ('Vietnam U23', 'wp_en_20746384'),
        'c_cad7de3345936510252a': ('Vietnam U19', ''),
        'c_bcaecc72d38479b3c650': ('Vietnam U23', 'wp_en_20746384'),
        'c_320894d7ae3d21ecd0d6': ('Vietnam U23', 'wp_en_20746384'),
        'c_febca7493c90b5da72f9': ('Vietnam senior', 'wp_en_1145542'),
        'c_2a8c1fecb53079e9724f': ('Vietnam senior (2019 AFC Asian Cup)', 'wp_en_1145542'),
        'c_eabaaf7e4e92590c5d99': ('Vietnam U23', 'wp_en_20746384'),
        'c_5587163dee4504525737': ('Vietnam U23', 'wp_en_20746384'),
        'c_9f7861635eff85d55762': ('Vietnam U23', 'wp_en_20746384'),
        'c_668b205755777eb79022': ('Vietnam U19', ''),
        'c_c0b606a40cb4722eed3e': ('Hanoi senior team', 'wp_en_23066892'),
        'c_8cdf15b7c8e907e71d8b': ('Hanoi senior team', 'wp_en_23066892'),
        'c_b8ad215cc855d6903dba': ('Cong An Hanoi senior team', 'wp_en_47183992'),
    }
    kept = []
    contextual = []
    for original in base:
        e = dict(original)
        if e['relation'] in PERSONAL:
            if e['target_id'] not in core:
                continue
            origin = next((x for x in e['source_record_ids'].split(';') if x in contexts), None)
            label, team = contexts.get(origin, ('unresolved', ''))
            # A named senior Asian Cup identifies the team through tournament context.
            contextual.append(dict(edge_id=e['id'], coach_id=e['source_id'], player_id=e['target_id'],
                                   relation=e['relation'], team_label=label, team_id=team,
                                   event_year=json.loads(e['periods'])[0][0],
                                   context_method='assistant_review_of_sentence_and_section'))
        elif e['source_id'] not in core:
            continue
        e['source_urls'] = ';'.join(sorted({x['source_url'] for x in ev[e['id']]}))
        kept.append(e)

    # Additional paragraph-level review: assert the exact snapshot text before use.
    # Unknown dates remain unknown; no year is borrowed from a coach's tenure.
    supplement = [
        ('vi:1739595', 'Sự nghiệp quốc tế / U-22 Việt Nam',
         'Tháng 6 năm 2012, Mạc Hồng Quân cùng với một cầu thủ Việt kiều khác là tiền vệ Nguyễn Thanh Giang được huấn luyện viên Mai Đức Chung phát hiện trong những ngày tập huấn tại châu Âu.',
         'Mai Đức Chung', 'Mạc Hồng Quân', 'DISCOVERED_PLAYER', '2012', 'Vietnam U22', 'wp_vi_3432599'),
        ('vi:1469868', 'Đội tuyển Việt Nam',
         'Dưới thời của huấn luyện viên Phan Thanh Hùng anh được gọi vào đội tuyển. Nhưng vì quá non kinh nghiệm nên anh chỉ được ngồi trên băng ghế dự bị.',
         'Phan Thanh Hùng', 'Nguyễn Thanh Bình (cầu thủ bóng đá, sinh 1987)', 'CALLED_UP_PLAYER', '', 'Vietnam senior', 'wp_en_1145542'),
        ('vi:1469868', 'Đội tuyển Việt Nam',
         'Dưới thời của huấn luyện viên Hoàng Văn Phúc anh cũng được gọi vào tuyển. Vì ông Phúc muốn trọng dụng nhân tố trẻ nên anh và Trần Bửu Ngọc liên tiếp thay phiên nhau phục vụ tuyển.',
         'Hoàng Văn Phúc', 'Nguyễn Thanh Bình (cầu thủ bóng đá, sinh 1987)', 'CALLED_UP_PLAYER', '', 'Vietnam senior', 'wp_en_1145542'),
        ('vi:1469868', 'Đội tuyển Việt Nam',
         'Dưới thời của huấn luyện viên Hoàng Văn Phúc anh cũng được gọi vào tuyển. Vì ông Phúc muốn trọng dụng nhân tố trẻ nên anh và Trần Bửu Ngọc liên tiếp thay phiên nhau phục vụ tuyển.',
         'Hoàng Văn Phúc', 'Nguyễn Thanh Bình (cầu thủ bóng đá, sinh 1987)', 'FAVORED_PLAYER', '', 'Vietnam senior', 'wp_en_1145542'),
        ('vi:1469868', 'Đội tuyển Việt Nam',
         'Dưới thời của huấn luyện viên Hoàng Văn Phúc anh cũng được gọi vào tuyển. Vì ông Phúc muốn trọng dụng nhân tố trẻ nên anh và Trần Bửu Ngọc liên tiếp thay phiên nhau phục vụ tuyển.',
         'Hoàng Văn Phúc', 'Trần Bửu Ngọc', 'FAVORED_PLAYER', '', 'Vietnam senior', 'wp_en_1145542'),
    ]
    byname = {n['name']: n['id'] for n in nodes.values()}
    for key, section, quote, coach, player_name, relation, year, team_label, team in supplement:
        p = page(key)
        assert quote in clean(p['wikitext']), (key, 'source quote changed')
        src, dst = byname[coach], byname[player_name]
        assert dst in core
        eid = identity(src, relation, dst)
        url = f"https://{p['lang']}.wikipedia.org/w/index.php?oldid={p['revision_id']}"
        kept.append(dict(id=eid, source_id=src, relation=relation, target_id=dst,
                         periods=json.dumps([[year, year]]), methods='assistant_paragraph_source_review',
                         source_record_ids=key, source_urls=url))
        ev[eid].append(dict(edge_id=eid, source_url=url, source_revision_id=p['revision_id'],
                            section=section, evidence=quote, start_time=year, end_time=year,
                            method='assistant_paragraph_source_review', origin=key))
        contextual.append(dict(edge_id=eid, coach_id=src, player_id=dst, relation=relation,
                               team_label=team_label, team_id=team, event_year=year,
                               context_method='assistant_paragraph_source_review'))

    # Coaches attached to direct personal relationships are contextual people.
    coaches = {e['source_id'] for e in kept if e['relation'] in PERSONAL}
    vietnam_teams = {n['id'] for n in nodes.values() if n['type'] == 'NationalTeam'
                     and ('Việt Nam' in n['name'] or n['name'].startswith('Vietnam '))}
    known = {e['id'] for e in kept}
    context_teams = vietnam_teams | {c['team_id'] for c in contextual if c['team_id']}
    for original in base:
        if (original['source_id'] in coaches and original['target_id'] in context_teams
                and original['relation'] in {'HEAD_COACH_OF', 'ASSISTANT_COACH_OF', 'YOUTH_COACH_OF'}
                and original['id'] not in known):
            e = dict(original)
            e['source_urls'] = ';'.join(sorted({x['source_url'] for x in ev[e['id']]}))
            kept.append(e)
            known.add(e['id'])

    for c in contextual:
        matches = tenure_matches(kept, c['coach_id'], c['team_id'], c['event_year'])
        c['matching_tenure_edge_ids'] = ';'.join(matches)
        c['recorded_coach_team_tenures'] = json.dumps([
            dict(edge_id=e['id'], periods=json.loads(e['periods'])) for e in kept
            if e['source_id'] == c['coach_id'] and e['target_id'] == c['team_id']
            and e['relation'] == 'HEAD_COACH_OF'], ensure_ascii=False)
        c['tenure_status'] = ('year_overlaps_recorded_head_coach_spell' if matches
                              else 'unknown_date' if not c['event_year']
                              else 'not_confirmed_by_infobox')
        c['usage_measure'] = 'qualitative_text_only' if c['relation'] == 'FAVORED_PLAYER' else ''

    # Club movement is an event involving a player, not a personal social edge.
    # A loan destination alone does not identify the lending club.
    events = []
    for e in kept:
        if e['relation'] not in {'TRANSFERRED_TO', 'LOANED_TO'}:
            continue
        for start, end in json.loads(e['periods']):
            events.append(dict(event_id=identity(e['id'], start, end), edge_id=e['id'],
                               player_id=e['source_id'], relation=e['relation'], from_club_id='',
                               to_club_id=e['target_id'], start_time=start, end_time=end,
                               from_club_status='unknown_not_inferred_from_adjacent_rows',
                               competition_scope='needs_event_season_verification',
                               source_urls=e['source_urls']))

    # Review source clubs against the SAME archived Infobox as the event evidence.
    # This enriches an explicit transfer/loan, never creates a transfer from rows.
    reviewed_from = {
        ('wp_en_46517094', 'TRANSFERRED_TO', '2024'): ('wp_en_7337671', '2023', '2024'),
        ('wp_en_51443802', 'TRANSFERRED_TO', '2021'): ('wp_en_38644368', '2015', '2021'),
        ('wp_en_38435449', 'LOANED_TO', '2020'): ('wp_en_38644368', '2015', '2021'),
    }
    for event in events:
        key = (event['player_id'], event['relation'], event['start_time'])
        if key not in reviewed_from:
            continue
        src, a, b = reviewed_from[key]
        spells = [e for e in kept if e['source_id'] == event['player_id']
                  and e['target_id'] == src and e['relation'] == 'PLAYED_FOR'
                  and [a, b] in json.loads(e['periods'])]
        assert spells, ('reviewed source spell missing', key)
        event['from_club_id'] = src
        event['from_club_status'] = 'assistant_reviewed_infobox_source_spell_not_explicit_from_phrase'
        event['source_spell_edge_id'] = spells[0]['id']
        event['source_urls'] = ';'.join(sorted(set(event['source_urls'].split(';') +
                                                 spells[0]['source_urls'].split(';'))))

    competition_reviews = json.loads((ROOT / 'reviewed_competition_context.json').read_text(encoding='utf-8'))
    for review in competition_reviews:
        matches = [event for event in events if event['player_id'] == review['player_id']
                   and event['relation'] == review['relation'] and event['start_time'] == review['event_year']
                   and event['from_club_id'] == review['from_club_id'] and event['to_club_id'] == review['to_club_id']]
        assert len(matches) == 1, ('competition review no longer matches event', review)
        matches[0].update(competition_scope='both_clubs_in_vleague1_event_season_source_club_reconstructed',
                          season=review['season'], competition_source_url=review['source_url'],
                          from_club_name_at_event=review['from_club_name_at_event'],
                          to_club_name_at_event=review['to_club_name_at_event'])

    used = {e[k] for e in kept for k in ('source_id', 'target_id')}
    # Preserve scoped people even when direct relationship evidence is unavailable.
    used |= core
    nrows = [dict(nodes[k], research_role=('vietnamese_person' if k in core else
                                         'related_coach' if k in coaches else 'career_context'))
             for k in sorted(used)]
    personal = [e for e in kept if e['relation'] in PERSONAL]
    prows = [n for n in nrows if n['type'] == 'Person']
    write_csv('nodes.csv', nrows, ['id', 'name', 'type', 'research_role', 'source_pages', 'wikipedia_urls'])
    fields = ['id', 'source_id', 'relation', 'target_id', 'periods', 'methods', 'source_record_ids', 'source_urls']
    write_csv('edges.csv', kept, fields)
    write_csv('people_nodes.csv', prows, ['id', 'name', 'research_role', 'wikipedia_urls'])
    write_csv('people_edges.csv', personal, fields)
    write_csv('scope_review.csv', scope, ['person_id', 'name', 'status', 'evidence', 'source_url'])
    write_csv('coach_player_context.csv', contextual, ['edge_id', 'coach_id', 'player_id', 'relation',
              'team_label', 'team_id', 'event_year', 'context_method', 'matching_tenure_edge_ids',
              'recorded_coach_team_tenures', 'tenure_status', 'usage_measure'])
    write_csv('movement_events.csv', events, ['event_id', 'edge_id', 'player_id', 'relation', 'from_club_id',
              'to_club_id', 'start_time', 'end_time', 'from_club_status', 'source_spell_edge_id', 'competition_scope',
              'season', 'competition_source_url', 'from_club_name_at_event', 'to_club_name_at_event', 'source_urls'])
    write_csv('competition_evidence.csv', competition_reviews, ['player_id', 'relation', 'event_year', 'season',
              'from_club_id', 'to_club_id', 'source_url', 'section', 'evidence_summary', 'reviewed_on', 'reviewer', 'qualification'])
    kept_ev = [item for e in kept for item in ev[e['id']]]
    write_csv('evidence.csv', kept_ev, ['edge_id', 'source_url', 'source_revision_id', 'section', 'evidence',
              'start_time', 'end_time', 'method', 'origin'])
    graphml(OUT / 'network.graphml', nrows, kept)
    graphml(OUT / 'people_network.graphml', prows, personal)
    assert len({e['id'] for e in kept}) == len(kept)
    assert all(e['source_id'] in used and e['target_id'] in used and ev[e['id']] for e in kept)
    assert all(nodes[e['source_id']]['type'] == nodes[e['target_id']]['type'] == 'Person' for e in personal)
    stats = dict(vietnamese_people=len(core), related_coaches=len(coaches - core),
                 total_nodes=len(nrows), career_and_personal_edges=len(kept), direct_personal_edges=len(personal),
                 direct_relation_counts=dict(Counter(e['relation'] for e in personal)),
                 movement_events=len(events), movements_with_reviewed_source_club=sum(bool(e['from_club_id']) for e in events),
                 movements_with_vleague1_season_verified=sum(bool(e.get('season')) for e in events),
                 scope='Explicit Vietnamese source descriptions plus directly related coaches; career teams are context',
                 time_scope='Inherited 2000–2025 release plus paragraph facts with explicitly unknown dates',
                 precision=None, independent_review=False,
                 limitations=['Core classification is source-statement matching, not a citizenship registry; unmatched people need review.',
                              'FAVORED_PLAYER is qualitative source wording, not minutes/starts under a coach.',
                              'Competition membership verified for two event seasons; remaining movements need season review.',
                              'TRAINED_PLAYER has no confirmed examples; do not equate academy membership with a named coach.'])
    (OUT / 'stats.json').write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
