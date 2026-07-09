import tempfile
import unittest
from pathlib import Path

from core.cleaner import KeywordCleaner
from core.miner import MinedKeyword


class KeywordCleanerTest(unittest.TestCase):
    def test_clean_keywords_removes_dirty_values_and_duplicates(self):
        cleaner = KeywordCleaner(
            stopwords=["官网"],
            blacklist_words=["竞品"],
            min_length=2,
        )

        result = cleaner.clean_keywords(
            [
                " 净水器品牌 ",
                "",
                "净水器品牌",
                "a",
                "???",
                "净水器官网",
                "竞品净水器",
                "净水器价格",
            ]
        )

        self.assertEqual(result, ["净水器品牌", "净水器价格"])

    def test_load_word_file_ignores_blank_lines_and_comments(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            path = Path(tmp_dir) / "words.txt"
            path.write_text("# 注释\n\n官网\n 电话 \n", encoding="utf-8")

            self.assertEqual(KeywordCleaner.load_word_file(path), ["官网", "电话"])

    def test_clean_mined_keywords_preserves_metadata(self):
        cleaner = KeywordCleaner(stopwords=["官网"])
        items = [
            MinedKeyword("净水器", "净水器品牌", "baidu", "suggestion", 1),
            MinedKeyword("净水器", "净水器官网", "bing", "suggestion", 1),
            MinedKeyword("净水器", "净水器品牌", "bing", "suggestion", 1),
        ]

        result = cleaner.clean_mined_keywords(items)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].keyword, "净水器品牌")
        self.assertEqual(result[0].engine, "baidu")

    def test_missing_word_file_returns_empty_list(self):
        self.assertEqual(KeywordCleaner.load_word_file("/tmp/not-exists-keywords.txt"), [])


if __name__ == "__main__":
    unittest.main()
