"""Guard against scope inflation and invented relationships, not accuracy claims."""
import json
import unittest
import xml.etree.ElementTree as ET

from build_topic_network import OUT, read_csv, tenure_matches, vietnamese_statement


class TopicNetworkTests(unittest.TestCase):
    def test_nationality_is_not_inferred_from_league_or_birthplace(self):
        self.assertFalse(vietnamese_statement('He is a Nigerian footballer in a Vietnamese professional league.'))
        self.assertFalse(vietnamese_statement('Born in Vietnam, he is a French footballer.'))
        self.assertFalse(vietnamese_statement('He is a Vietnamese-American footballer.'))
        self.assertTrue(vietnamese_statement('He is a retired Vietnamese footballer.'))
        self.assertTrue(vietnamese_statement('He was a Vietnamese football player and manager.'))
        self.assertTrue(vietnamese_statement('cầu thủ người Nigeria nhập quốc tịch Việt Nam'))

    def test_overlap_needs_same_coach_team_and_known_year(self):
        edges = [dict(id='office', source_id='coach', target_id='U23', relation='HEAD_COACH_OF', periods='[["2017", "2023"]]')]
        self.assertEqual(tenure_matches(edges, 'coach', 'senior', '2020'), [])
        self.assertEqual(tenure_matches(edges, 'coach', 'U23', ''), [])
        self.assertEqual(tenure_matches(edges, 'coach', 'U23', '2016'), [])
        self.assertEqual(tenure_matches(edges, 'coach', 'U23', '2020'), ['office'])

    def test_export_referential_integrity_and_evidence(self):
        nodes = {n['id']: n for n in read_csv(OUT / 'nodes.csv')}
        edges = read_csv(OUT / 'edges.csv')
        evidence = read_csv(OUT / 'evidence.csv')
        self.assertEqual(len(edges), len({e['id'] for e in edges}))
        self.assertEqual({e['id'] for e in edges}, {e['edge_id'] for e in evidence})
        for e in edges:
            self.assertIn(e['source_id'], nodes)
            self.assertIn(e['target_id'], nodes)
            self.assertNotEqual(e['source_id'], e['target_id'])
        for name in ['network.graphml', 'people_network.graphml']:
            graph = ET.parse(OUT / name)
            ns = {'g': 'http://graphml.graphdrawing.org/xmlns'}
            ids = {n.attrib['id'] for n in graph.findall('.//g:node', ns)}
            for edge in graph.findall('.//g:edge', ns):
                self.assertIn(edge.attrib['source'], ids)
                self.assertIn(edge.attrib['target'], ids)

    def test_person_edges_have_no_club_or_career_projection(self):
        nodes = {n['id']: n for n in read_csv(OUT / 'nodes.csv')}
        for e in read_csv(OUT / 'people_edges.csv'):
            self.assertEqual(nodes[e['source_id']]['type'], 'Person')
            self.assertEqual(nodes[e['target_id']]['research_role'], 'vietnamese_person')
            self.assertNotIn(e['relation'], {'TEAMMATE', 'TRANSFERRED_TO', 'PLAYED_FOR'})

    def test_vleague_events_have_two_clubs_and_season_evidence(self):
        for e in read_csv(OUT / 'movement_events.csv'):
            if e['season']:
                self.assertTrue(e['from_club_id'] and e['to_club_id'])
                self.assertTrue(e['source_spell_edge_id'])
                self.assertTrue(e['competition_source_url'].startswith('https://en.wikipedia.org/'))
                self.assertIn('reconstructed', e['competition_scope'])


if __name__ == '__main__':
    unittest.main()
