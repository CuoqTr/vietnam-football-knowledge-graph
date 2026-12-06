import unittest
from unittest.mock import Mock

from football_graph.chatbot.evidence_neo4j import select_grounded_claims
from slm_graphrag.retrieval.neo4j_store import Neo4jEvidenceStore


class Phase4Test(unittest.TestCase):
    def test_generator_can_only_order_source_backed_claims(self):
        response = {key: [] for key in ("entities", "nodes", "edges", "paths")}
        response.update(
            scope={"corpus_id": "pilot"},
            claims=[{"id": "c1", "source_ids": ["s1", "s2"], "text": "Dữ kiện đã đối chiếu."}],
            sources=[{"id": "s1", "text": "Trích đoạn 1"}, {"id": "s2", "text": "Trích đoạn 2"}],
        )
        client = Mock()
        client.complete.return_value = '{"claim_ids":["c1"]}'
        answer = select_grounded_claims(client, "Câu hỏi", response)
        self.assertIn("Dữ kiện đã đối chiếu. [1, 2]", answer)
        prompt = client.complete.call_args.args[0][1]["content"]
        self.assertIn("Trích đoạn 1", prompt)
        self.assertIn("Trích đoạn 2", prompt)
        client.complete.return_value = '{"claim_ids":["other"]}'
        with self.assertRaises(ValueError):
            select_grounded_claims(client, "Câu hỏi", response)

    def test_hybrid_fuses_two_ranked_results_and_escapes_terms(self):
        store = Neo4jEvidenceStore(Mock(), "neo4j", "pilot")
        store.read = Mock(side_effect=[
            [{"id": "vector", "score": 0.9}, {"id": "shared", "score": 0.8}],
            [{"id": "shared", "score": 4.0}, {"id": "text", "score": 2.0}],
        ])
        ranks, vector, words = store.hybrid([0.1], ['Huế" OR *', "Viettel"])
        self.assertGreater(ranks["shared"], ranks["vector"])
        self.assertGreater(ranks["shared"], ranks["text"])
        self.assertEqual(vector[0]["id"], "vector")
        self.assertEqual(words[0]["id"], "shared")
        lexical = store.read.call_args_list[1].kwargs
        self.assertEqual(lexical["terms"], '"Huế OR" OR "Viettel"')
        self.assertEqual(lexical["corpus"], "pilot")


if __name__ == "__main__":
    unittest.main()
