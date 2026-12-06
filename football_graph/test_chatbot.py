import unittest

from football_graph.chatbot.llm import LLMError, OpenAICompatibleClient
from football_graph.chatbot.graph import (
    GraphRepository,
    normalize_entity_name,
    render_graph_answer,
    source_links,
)


class ChatbotPlannerTests(unittest.TestCase):
    def test_planner_accepts_supported_intent_and_trims_names(self):
        plan = OpenAICompatibleClient._parse_plan(
            '{"intent":"shared_clubs","entity":" Nguyễn A ","second_entity":"Trần B"}'
        )
        self.assertEqual(plan, {
            "intent": "shared_clubs",
            "entity": "Nguyễn A",
            "second_entity": "Trần B",
        })

    def test_planner_accepts_played_for_intent(self):
        plan = OpenAICompatibleClient._parse_plan(
            '{"intent":"played_for","entity":"Player A","second_entity":null}'
        )
        self.assertEqual(plan["intent"], "played_for")

    def test_planner_accepts_a_clarification_without_entities(self):
        self.assertEqual(
            OpenAICompatibleClient._parse_plan('{"intent":"clarify","entity":null,"second_entity":null}'),
            {"intent": "clarify", "entity": None, "second_entity": None},
        )

    def test_planner_rejects_arbitrary_or_incomplete_intents(self):
        with self.assertRaises(LLMError):
            OpenAICompatibleClient._parse_plan(
                '{"intent":"run_cypher","entity":"MATCH (n) DETACH DELETE n"}'
            )
        with self.assertRaises(LLMError):
            OpenAICompatibleClient._parse_plan(
                '{"intent":"path","entity":"Player A","second_entity":null}'
            )
        with self.assertRaises(LLMError):
            OpenAICompatibleClient._parse_plan('["not", "an", "object"]')


class SourceLinkTests(unittest.TestCase):
    def test_links_are_deduplicated_and_include_edge_evidence(self):
        links = source_links([
            {
                "kind": "relationship",
                "source": {"name": "Player A"},
                "target": {"name": "Club B"},
                "relation": "PLAYED_FOR",
                "relationship": {
                    "evidence_url": "https://vi.wikipedia.org/wiki/Football",
                    "evidence_status": "infobox_source_supported",
                },
            },
            {
                "kind": "relationship",
                "relationship": {"evidence_url": "https://vi.wikipedia.org/wiki/Football"},
            },
            {"kind": "relationship", "relationship": {"evidence_url": "javascript:alert(1)"}},
        ])
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0]["url"], "https://vi.wikipedia.org/wiki/Football")

    def test_entity_normalization_handles_accents_and_club_suffixes(self):
        self.assertEqual(normalize_entity_name("Hà Nội FC"), normalize_entity_name("Hanoi"))
        self.assertEqual(normalize_entity_name("Park Hang-seo"), normalize_entity_name("Park Hang Seo"))

    def test_exact_entity_match_wins_over_substring_matches(self):
        exact = {"node": {"id": "P1", "name": "Nguyễn A", "entity_type": "Person"}, "exact": True}
        partial = {"node": {"id": "P2", "name": "Nguyễn A B", "entity_type": "Person"}, "exact": False}
        chosen, suggestions = GraphRepository._choose([exact, partial], "Person")
        self.assertEqual(chosen, exact)
        self.assertEqual(suggestions, [])

    def test_type_filter_can_allow_multiple_graph_entity_types(self):
        club = {"node": {"entity_type": "Club"}, "exact": True}
        national_team = {"node": {"entity_type": "NationalTeam"}, "exact": True}
        chosen, suggestions = GraphRepository._choose([club, national_team], {"Club", "NationalTeam"})
        self.assertIsNone(chosen)
        self.assertEqual(len(suggestions), 2)

    def test_graph_answer_uses_only_the_returned_path(self):
        answer = render_graph_answer("path", [{
            "nodes": [{"name": "Player A"}, {"name": "Club B"}],
            "relations": ["PLAYED_FOR"],
            "edges": [{"id": "E1"}],
        }])
        self.assertEqual(answer, "Graph path (1 relationships): Player A --[PLAYED_FOR]-- Club B.")

    def test_empty_result_does_not_claim_a_person_was_not_found_for_an_edge_query(self):
        self.assertEqual(
            render_graph_answer("career", []),
            "No career relationships were found for that graph entry.",
        )


if __name__ == "__main__":
    unittest.main()
