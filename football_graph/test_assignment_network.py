"""Regression invariants for strict scope; these tests do not estimate accuracy."""
import json
import unittest
from build_assignment_network import OUT,read,PERSONAL

class AssignmentTests(unittest.TestCase):
    def test_endpoints_unique_and_supported(self):
        nodes={n['id']:n for n in read(OUT/'nodes.csv')};edges=read(OUT/'edges.csv')
        self.assertEqual(len(edges),len({(e['source_id'],e['relation'],e['target_id']) for e in edges}))
        self.assertEqual({e['id'] for e in edges},{v['edge_id'] for v in read(OUT/'evidence.csv')})
        for e in edges:
            self.assertIn(e['source_id'],nodes);self.assertIn(e['target_id'],nodes)
            self.assertNotEqual(e['source_id'],e['target_id'])
    def test_scope_and_personal_direction(self):
        nodes={n['id']:n for n in read(OUT/'nodes.csv')}
        allowed={n['node_id'] for n in read(OUT/'scope_decisions.csv') if n['included']=='True'}
        self.assertTrue(set(nodes)<=allowed)
        for e in read(OUT/'edges.csv'):
            if e['relation'] in PERSONAL:
                self.assertEqual(nodes[e['source_id']]['type'],'Person')
                self.assertEqual(nodes[e['target_id']]['research_role'],'vietnamese_person')
    def test_movement_requires_both_clubs_and_event_season(self):
        events=read(OUT/'movement_events.csv');ids={e['edge_id'] for e in events}
        for e in events:
            self.assertTrue(e['from_club_id'] and e['to_club_id'] and e['season'] and e['competition_source_url'])
        for e in read(OUT/'edges.csv'):
            if e['relation'] in ('TRANSFERRED_TO','LOANED_TO'):self.assertIn(e['id'],ids)
    def test_fail_closed_on_unmet_requirements(self):
        stats=json.loads((OUT/'stats.json').read_text(encoding='utf-8'))
        self.assertFalse(stats['submission_ready'])
        self.assertIsNone(stats['precision'])
        self.assertEqual(stats['node_shortfall'],max(0,2000-stats['nodes']))
        self.assertEqual(stats['edge_shortfall'],max(0,5000-stats['edges']))

if __name__=='__main__':unittest.main()
