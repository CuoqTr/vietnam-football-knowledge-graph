"""Synthetic regression fixtures, NOT the independent precision evaluation set."""
import unittest
from extract_relations import infobox_facts,nlp_facts,timebounds

def page(text,lang='en',name='Nguyễn Văn An'):
    return dict(lang=lang,title=name,pageid=1,revision_id=123,wikitext=text)

class ExtractTests(unittest.TestCase):
    def test_split_career_roles_and_loan(self):
        p=page('''{{Infobox football biography
|youthyears1=1999–2003|youthclubs1=[[Academy]]
|years1=2004–2006|clubs1=[[Club A]]
|years2=2005|clubs2=→ [[Club B]] (loan)
|nationalyears1=2006–|nationalteam1=[[Vietnam national football team]]
|manageryears1=2020|managerclubs1=[[Club C]] (assistant)
|manageryears2=2021|managerclubs2=[[Club D]] (goalkeeping coach)
}}''')
        edges,issues=infobox_facts(p)
        self.assertEqual([e['relation'] for e in edges],['YOUTH_TRAINED_AT','PLAYED_FOR','LOANED_TO','REPRESENTED_NATIONAL_TEAM','ASSISTANT_COACH_OF'])
        self.assertEqual(len(issues),1)
        self.assertEqual(edges[3]['end_time'],'')
    def test_no_transfer_from_adjacent_rows(self):
        e,_=infobox_facts(page('{{Infobox football biography|clubs1=[[X]]|years1=2000|clubs2=[[Y]]|years2=2001}}'))
        self.assertFalse(any(x['relation']=='TRANSFERRED_TO' for x in e))
    def test_no_plain_text_guess(self):
        e,issues=infobox_facts(page('{{Infobox football biography|clubs1=Mã FIFA}}'))
        self.assertEqual(e,[]);self.assertEqual(len(issues),1)
    def test_unrelated_opponent(self):
        e,_=nlp_facts(page('== Club career ==\nHe scored against [[Club A]].'))
        self.assertEqual(e,[])
    def test_rumour(self):
        e,_=nlp_facts(page('== Club career ==\nHe reportedly signed for [[Club A]].'))
        self.assertEqual(e,[])
    def test_negation(self):
        e,_=nlp_facts(page('== Sự nghiệp câu lạc bộ ==\nAnh không gia nhập [[Đội A]].',lang='vi'))
        self.assertEqual(e,[])
    def test_link_period_does_not_split_sentence(self):
        e,_=nlp_facts(page('== Club career ==\nHe signed for [[Example F.C.|Example]] in 2020.'))
        self.assertEqual(e[0]['target_key'],'en:Example F.C.')
    def test_passive_coach_direction(self):
        e,_=nlp_facts(page('== International career ==\nHe was called up by coach [[Coach B]] in 2020.'))
        self.assertEqual(e[0]['source_key'],'en:Coach B');self.assertEqual(e[0]['target_key'],'en:Nguyễn Văn An')
    def test_vietnamese_agent(self):
        e,_=nlp_facts(page('== Sự nghiệp quốc tế ==\nAnh được triệu tập bởi HLV [[Nguyễn Văn B]] năm 2021.',lang='vi'))
        self.assertEqual(e[0]['relation'],'CALLED_UP_PLAYER')
    def test_promotion_requires_coach(self):
        e,_=nlp_facts(page('== Club career ==\nHe was promoted to the first team of [[Club A]] in 2015.'))
        self.assertFalse(any(x['relation']=='PROMOTED_PLAYER' for x in e))
    def test_explicit_promotion(self):
        e,_=nlp_facts(page('== Club career ==\nHe was promoted to the first team by coach [[Coach B]] in 2015.'))
        self.assertEqual(e[0]['relation'],'PROMOTED_PLAYER')
    def test_coach_not_player_transfer(self):
        e,_=nlp_facts(page('== Managerial career ==\nHe joined [[Club A]] as head coach in 2015.'))
        self.assertEqual(e,[])
    def test_other_subject_not_attributed_to_page(self):
        e,_=nlp_facts(page('== Club career ==\n[[Other Player]] signed for [[Club A]] in 2015.'))
        self.assertEqual(e,[])
    def test_multiline_reference_removed(self):
        e,_=nlp_facts(page('== Club career ==\nHe joined [[Club A]] in 2015.<ref>{{cite web\n|title=He joined [[Club B]]\n}}</ref>'))
        self.assertEqual(len(e),1);self.assertNotIn('<ref',e[0]['evidence'])
    def test_unknown_date(self):
        self.assertEqual(timebounds('?'),('',''))
        self.assertEqual(timebounds('1999–01'),('1999','2001'))
    def test_contract_renewal_not_transfer(self):
        e,_=nlp_facts(page('== Club career ==\nHe signed a new contract with [[Club A]] in 2020.'))
        self.assertEqual(e,[])
    def test_draft_selection_not_national_callup(self):
        e,_=nlp_facts(page('== Club career ==\nHe was selected by [[Club A]] in the 2013 draft.'))
        self.assertEqual(e,[])
    def test_vietnamese_template_alias(self):
        e,_=infobox_facts(page('{{Thông tin tiểu sử bóng đá 2|clubs1=[[Đội A]]|years1=2001–2003}}',lang='vi'))
        self.assertEqual(e[0]['relation'],'PLAYED_FOR')
    def test_national_team_age_detection(self):
        from build_dataset import agelevel
        self.assertEqual(agelevel('Vietnam national under-23 football team'),'23')
        self.assertEqual(agelevel('Đội tuyển bóng đá U-19 Việt Nam'),'19')
        self.assertEqual(agelevel('Vietnam national football team'),'')

if __name__=='__main__':unittest.main()
