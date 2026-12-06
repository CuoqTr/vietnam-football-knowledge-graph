"""Regression tests for Wikipedia provenance and embedding windows."""

import tempfile
import unittest
from pathlib import Path

from tokenizers import Tokenizer
from tokenizers.models import WordLevel
from tokenizers.pre_tokenizers import Whitespace

from slm_graphrag.corpus.build import build_corpus, load_snapshots
from slm_graphrag.corpus.chunks import TARGET_TOKENS, normalize_and_chunk, token_windows, wiki_blocks


class WikipediaCorpusTest(unittest.TestCase):
    def setUp(self):
        self.tokenizer = Tokenizer(WordLevel({"[UNK]": 0}, unk_token="[UNK]"))
        self.tokenizer.pre_tokenizer = Whitespace()

    def test_fields_point_to_distinct_exact_raw_slices(self):
        raw = (
            "{{Thông tin tiểu sử bóng đá\n"
            "| years1 = 2020–2022\n"
            "| caps1 = 15\n"
            "| clubs1 = [[Câu lạc bộ Huế|Huế]]\n"
            "}}\n"
            "'''Vũ Văn Quyết''' đá cho Huế."
        )
        document = {
            "id": "vi-12-34", "corpus_id": "demo", "language": "vi", "title": "Vũ Văn Quyết",
            "source_url": "https://vi.wikipedia.org/w/index.php?oldid=34", "revision_id": "34",
        }
        normalized, chunks = normalize_and_chunk(raw, document, self.tokenizer)
        field_chunk = next(row for row in chunks if row["kind"] == "infobox")
        year, club = field_chunk["fields"]
        self.assertEqual(year["value_wikitext"], "2020–2022")
        self.assertEqual(club["wikilinks"], [{"target": "Câu lạc bộ Huế", "label": "Huế"}])
        self.assertLess(year["raw_span"]["end"], club["raw_span"]["start"])
        for field in (year, club):
            self.assertEqual(self.slice(raw, field["raw_span"]), field["raw_quote"])
        for chunk in chunks:
            self.assertEqual(self.slice(normalized, chunk["normalized_span"]), chunk["text"])
        self.assertEqual((normalized, chunks), normalize_and_chunk(raw, document, self.tokenizer))

    def test_prose_retains_career_hierarchy_and_removes_boilerplate(self):
        raw = (
            "[[Tập tin:Map.png|Bỏ hình]]<ref>Bỏ chú thích</ref>Giới thiệu.\n"
            "==Sự nghiệp==\n"
            "===Đội tuyển quốc gia===\n"
            "Chơi cho [[Việt Nam]].\n"
            "{| class=\"wikitable\"\n| Bỏ nội dung bảng\n|}\n"
            "===Thống kê===\nBỏ thống kê.\n"
            "==Tham khảo==\nBỏ danh mục."
        )
        blocks = wiki_blocks(raw, "vi")
        self.assertEqual(
            [(row["section"], row["text"]) for row in blocks],
            [("Mở đầu", "Giới thiệu."), ("Sự nghiệp / Đội tuyển quốc gia", "Chơi cho Việt Nam.")],
        )
        self.assertIn("Chơi cho [[Việt Nam]]", self.slice(raw, blocks[1]["raw_section_span"]))

    def test_windows_include_prefix_limit_and_cover_all_content(self):
        text = " ".join(f"đội{i:04}" for i in range(810))
        prefix = "passage: Cầu thủ Việt Nam\nSự nghiệp / Đội tuyển\n"
        windows = list(token_windows(text, prefix, self.tokenizer))
        self.assertGreater(len(windows), 2)
        self.assertEqual(windows[0][0], 0)
        self.assertEqual(windows[-1][1], len(text))
        for start, end, count in windows:
            self.assertLessEqual(count, TARGET_TOKENS)
            self.assertEqual(count, len(self.tokenizer.encode(prefix + text[start:end]).ids))
        for (_, preceding_end, _), (following_start, _, _) in zip(windows, windows[1:]):
            self.assertGreater(preceding_end, following_start)
        covered = {offset for start, end, _ in windows for offset in range(start, end)}
        self.assertTrue(all(char.isspace() or offset in covered for offset, char in enumerate(text)))

    def test_missing_revision_fails_and_existing_output_is_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            with self.assertRaisesRegex(ValueError, "Missing 1 exact Wikipedia revisions"):
                load_snapshots(path, {("vi", "34")}, False, [])
            marker = path / "marker.txt"
            marker.write_text("existing corpus", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                build_corpus(path, path / "tokenizer.json", path)
            self.assertEqual(marker.read_text(encoding="utf-8"), "existing corpus")

    @staticmethod
    def slice(text, span):
        return text[span["start"]:span["end"]]


if __name__ == "__main__":
    unittest.main()
