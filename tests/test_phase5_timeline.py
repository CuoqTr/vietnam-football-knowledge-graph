import unittest

from football_graph.chatbot.temporal import COACH_ROLES, PLAYER_ROLES, match_three_hop, match_timeline, year_span
from slm_graphrag.corpus.phase5 import linked_years


class Phase5TimelineTest(unittest.TestCase):
    def test_person_club_and_role_are_retained(self):
        player = match_timeline("Nguyễn Văn Quyết thi đấu cho Viettel từ năm nào đến năm nào?")
        self.assertEqual((player.person, player.club, player.roles), ("Nguyễn Văn Quyết", "Viettel", PLAYER_ROLES))
        coach = match_timeline("Chu Đình Nghiêm dẫn dắt CLB Hà Nội từ năm nào đến năm nào?")
        self.assertEqual((coach.person, coach.club, coach.roles), ("Chu Đình Nghiêm", "CLB Hà Nội", COACH_ROLES[:1]))

    def test_year_is_extracted_from_a_club_question(self):
        question = match_timeline("Năm 2018, ai từng làm HLV trưởng cho CLB Hà Nội?")
        self.assertEqual((question.person, question.club, question.year), (None, "CLB Hà Nội", 2018))
        self.assertTrue(match_timeline("Năm 2018, ai từng làm HLV cho CLB Hà Nội?", 2021).conflicting_years)

    def test_history_keeps_the_missing_bound(self):
        self.assertEqual(linked_years("2010–"), ("2010", ""))
        self.assertEqual(linked_years("2010"), ("2010", "2010"))
        self.assertIn("chưa rõ năm kết thúc", year_span("2010", ""))
        self.assertEqual(year_span(None, None), "chưa xác định thời gian")

    def test_club_list_and_general_queries_follow_different_routes(self):
        listing = match_timeline("Nguyễn Tiến Linh từng thi đấu cho các CLB nào, từ năm nào đến năm nào?")
        self.assertEqual((listing.person, listing.club), ("Nguyễn Tiến Linh", None))
        self.assertIsNone(match_timeline("Park Hang-seo là ai?"))

    def test_three_hop_recognizes_the_club_with_or_without_cho(self):
        prefix = "Những cầu thủ nào từng thuộc cùng một cấp đội tuyển với một cầu thủ từng thi đấu"
        for suffix, year in ((" cho Hải Phòng?", None), (" Hải Phòng", None), (" Hải Phòng năm 2022?", "2022")):
            with self.subTest(suffix=suffix):
                match = match_three_hop(prefix + suffix)
                self.assertIsNotNone(match)
                self.assertEqual(match.groupdict(), {"club": "Hải Phòng", "year": year})


if __name__ == "__main__":
    unittest.main()
