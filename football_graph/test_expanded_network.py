"""Expanded-scope identity, counting and evidence regression checks; not precision."""
import hashlib
import json
import unittest
import xml.etree.ElementTree as ET
from rebuild_expanded_network import OUT, read, explicit_vietnamese, domestic_club_lead, PERSONAL


class ExpandedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nodes={n['id']:n for n in read(OUT/'nodes.csv')}
        cls.edges=read(OUT/'edges.csv')
        cls.evidence=read(OUT/'evidence.csv')
        cls.stats=json.loads((OUT/'stats.json').read_text(encoding='utf-8'))

    def test_nationality_accepts_women_but_not_league_or_hyphenated_identity(self):
        self.assertTrue(explicit_vietnamese("She is a Vietnamese women's footballer."))
        self.assertFalse(explicit_vietnamese('He is a Nigerian footballer in a Vietnamese league.'))
        self.assertFalse(explicit_vietnamese('He is a Vietnamese-American footballer.'))

    def test_club_country_is_not_owner_nationality(self):
        self.assertFalse(domestic_club_lead('A football club based in Attapeu, Laos. It was owned by Vietnamese Hoang Anh Gia Lai Group.'))
        self.assertTrue(domestic_club_lead('A Vietnamese professional football club based in Hanoi.'))
        self.assertTrue(domestic_club_lead('Câu lạc bộ bóng đá có trụ sở tại Hà Nội, Việt Nam.'))

    def test_unique_triples_supported_and_no_isolates(self):
        self.assertEqual(len(self.edges),len({(e['source_id'],e['relation'],e['target_id']) for e in self.edges}))
        self.assertEqual({e['id'] for e in self.edges},{e['edge_id'] for e in self.evidence})
        self.assertEqual(set(self.nodes),{e[k] for e in self.edges for k in ('source_id','target_id')})
        allowed={r['node_id'] for r in read(OUT/'scope_decisions.csv') if r['included']=='True'}
        self.assertTrue(set(self.nodes)<=allowed)
        for e in self.edges:
            self.assertNotEqual(e['source_id'],e['target_id'])
            self.assertEqual(self.nodes[e['source_id']]['type'],'Person')
            self.assertEqual(e['id'],'A'+hashlib.sha256('|'.join((e['source_id'],e['relation'],e['target_id'])).encode()).hexdigest()[:20])

    def test_source_revision_and_actual_frozen_page(self):
        from wiki_client import DATA
        cache={}
        for ev in self.evidence:
            url=ev['source_url']
            self.assertRegex(url,r'^https://(?:en|vi)\.wikipedia\.org/w/index\.php\?oldid=\d+$')
            self.assertTrue(ev['evidence'])
            self.assertEqual(url.split('oldid=')[1],ev['source_revision_id'])
        # Extraction evidence must be tied to an on-disk source revision.
        revisions=set()
        for path in (DATA/'pages').glob('*.json'):
            p=json.loads(path.read_text(encoding='utf-8'))
            revisions.add((p['lang'],str(p['revision_id'])))
        for ev in self.evidence:
            self.assertIn((ev['source_url'][8:10],ev['source_revision_id']),revisions)

    def test_foreign_people_only_domestic_clubs_and_personal_direction(self):
        for e in self.edges:
            src,dst=self.nodes[e['source_id']],self.nodes[e['target_id']]
            if src['research_role']=='foreign_domestic_participant':
                self.assertIn(dst['type'],{'Club','Academy'})
            if e['relation'] in PERSONAL:
                self.assertEqual(dst['research_role'],'vietnamese_person')

    def test_movement_and_loan_spell_do_not_double_count(self):
        ids={e['id'] for e in self.edges}
        validated={(e['source_id'],e['target_id']) for e in self.edges if e['relation']=='LOANED_TO'}
        spells={(e['source_id'],e['target_id']) for e in self.edges if e['relation']=='LOAN_SPELL_AT'}
        self.assertFalse(validated & spells)
        for event in read(OUT/'movement_events.csv'):
            self.assertIn(event['edge_id'],ids)
            self.assertIn(event['source_spell_edge_id'],ids)
            self.assertIn(event['from_club_id'],self.nodes)
            self.assertIn(event['to_club_id'],self.nodes)
            self.assertTrue(event['season'] and event['competition_source_url'])
        for c in read(OUT/'coach_player_context.csv'):
            self.assertIn(c['edge_id'],ids)
            self.assertTrue(set(json.loads(c['matching_tenure_edge_ids']))<=ids)

    def test_stats_and_graphml_match_exports(self):
        s=self.stats
        self.assertEqual(s['nodes'],len(self.nodes));self.assertEqual(s['edges'],len(self.edges))
        self.assertEqual(s['node_shortfall'],max(0,1000-len(self.nodes)))
        self.assertEqual(s['edge_shortfall'],max(0,5000-len(self.edges)))
        self.assertEqual(s['size_pass'],len(self.nodes)>=1000 and len(self.edges)>=5000)
        self.assertFalse(s['submission_ready']);self.assertIsNone(s['precision'])
        ns={'g':'http://graphml.graphdrawing.org/xmlns'}
        graph=ET.parse(OUT/'network.graphml')
        self.assertEqual({n.attrib['id'] for n in graph.findall('.//g:node',ns)},set(self.nodes))
        self.assertEqual({e.attrib['id'] for e in graph.findall('.//g:edge',ns)},{e['id'] for e in self.edges})


if __name__=='__main__':unittest.main()
