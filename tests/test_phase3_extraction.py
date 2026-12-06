import unittest

from pydantic import ValidationError

from slm_graphrag.extraction.grounding import EntityLinker, Extraction, ground_extraction, infobox_rule


def node(identifier, label, kind, title, status="article_resolved_not_fact_checked"):
    return {
        "Id": identifier, "Label": label, "entity_type": kind, "node_status": status,
        "Wikipedia_URL": "https://vi.wikipedia.org/wiki/" + title,
    }


class Phase3Test(unittest.TestCase):
    def setUp(self):
        self.linker = EntityLinker({
            "P1": node("P1", "Nguyễn Quang Hải", "Person", "Nguyễn_Quang_Hải_(sinh_1985)"),
            "P2": node("P2", "Nguyễn Quang Hải", "Person", "Nguyễn_Quang_Hải_(sinh_1997)"),
            "C1": node("C1", "Huế", "Club", "Câu_lạc_bộ_bóng_đá_Huế"),
            "C2": node("C2", "Hà Nội", "Club", "Hà_Nội", "needs_identity_review"),
        })
        self.case = {
            "document": {"title": "Nguyễn Quang Hải (sinh 1985)", "language": "vi"},
            "text": "years1 = 2025–\nclubs1 = → Huế (mượn)", "offset": 17,
            "chunk": {
                "kind": "infobox", "locator": "clubs1",
                "fields": [
                    {"name": "years1", "value_text": "2025–", "wikilinks": [], "raw_quote": "| years1 = 2025–"},
                    {
                        "name": "clubs1", "value_text": "→ Huế (mượn)", "raw_quote": "| clubs1 = → [[Huế]] (mượn)",
                        "wikilinks": [{"target": "Câu lạc bộ bóng đá Huế", "label": "Huế"}],
                    },
                ],
            },
        }

    def test_title_disambiguates_and_exact_aliases_do_not_guess(self):
        ambiguous = self.linker.link("Nguyễn Quang Hải", "Person", "vi")
        self.assertEqual(ambiguous["status"], "ambiguous")
        self.assertEqual(ambiguous["candidate_ids"], ["P1", "P2"])
        self.assertEqual(self.linker.link("Nguyen Quang Hai", "Person", "vi")["status"], "unresolved")
        selected = self.linker.link("Nguyễn Quang Hải", "Person", "vi", ["Nguyễn Quang Hải (sinh 1985)"])
        self.assertEqual(selected["id"], "P1")
        self.assertEqual(self.linker.link("Hà Nội", "Club", "vi")["status"], "identity_review")

    def test_grounded_loan_keeps_source_offsets_and_open_year(self):
        entities, candidates = ground_extraction(Extraction.model_validate(self.payload()), self.case, self.linker, {})
        self.assertEqual([entity["id"] for entity in entities], ["P1", "C1"])
        result = candidates[0]
        self.assertEqual(result["issues"], [])
        self.assertIsNone(result["end_year"])
        self.assertEqual(result["review_status"], "pending")
        quote = result["normalized_quote_span"]
        offset = self.case["offset"]
        self.assertEqual(self.case["text"][quote["start"] - offset:quote["end"] - offset], result["quote"])
        self.assertEqual(len(result["infobox_fields"]), 2)
        self.assertEqual(infobox_rule(self.case["chunk"])[2], (2025, None))

    def test_detects_wrong_relationship_time_and_fabricated_quote(self):
        parsed = self.payload()
        parsed["relations"][0].update(predicate="PLAYED_FOR", end_year=2025, quote="Thi đấu cho Huế")
        _, candidates = ground_extraction(Extraction.model_validate(parsed), self.case, self.linker, {})
        self.assertCountEqual(candidates[0]["issues"], [
            "quote_not_grounded", "relation_disagrees_with_infobox", "years_disagree_with_infobox",
        ])
        self.assertIsNone(candidates[0]["normalized_quote_span"])
        parsed["relations"][0]["predicate"] = "RIVAL_OF"
        with self.assertRaises(ValidationError):
            Extraction.model_validate(parsed)

    def test_trial_prose_cannot_be_marked_structurally_clean(self):
        parsed = self.payload()
        parsed["relations"][0].update(predicate="PLAYED_FOR", quote="Nguyễn Quang Hải thử việc tại Huế")
        case = {**self.case, "text": "Nguyễn Quang Hải thử việc tại Huế.", "chunk": {"kind": "passage"}}
        _, candidates = ground_extraction(Extraction.model_validate(parsed), case, self.linker, {})
        self.assertIn("passage_semantics_need_review", candidates[0]["issues"])
        self.assertIn("subject_unresolved_or_missing", candidates[0]["issues"])

    @staticmethod
    def payload():
        return {
            "entities": [{"mention": "Nguyễn Quang Hải", "type": "Person"}, {"mention": "Huế", "type": "Club"}],
            "relations": [{
                "subject": "Nguyễn Quang Hải", "predicate": "LOANED_TO", "object": "Huế",
                "start_year": 2025, "end_year": None, "quote": "clubs1 = → Huế (mượn)",
            }],
        }


if __name__ == "__main__":
    unittest.main()
