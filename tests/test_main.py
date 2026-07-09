import csv
import tempfile
import unittest
from pathlib import Path

from main import RunOptions, load_keywords_file, parse_filter_words, run_keyword_mining


class FakeFetcher:
    def __init__(self, engine, mapping):
        self.engine = engine
        self.mapping = mapping
        self.calls = []

    def fetch_keywords(self, seed_keyword):
        self.calls.append(seed_keyword)
        return [
            type("Result", (), {"keyword": keyword, "engine": self.engine, "source": "suggestion"})()
            for keyword in self.mapping.get(seed_keyword, [])
        ]


class BrokenFetcher:
    engine = "bing"

    def fetch_keywords(self, seed_keyword):
        raise RuntimeError("network failed")


class MainIntegrationTest(unittest.TestCase):
    def test_parse_filter_words_splits_common_separators(self):
        self.assertEqual(parse_filter_words("招聘,电话，官网\n厂家"), ["招聘", "电话", "官网", "厂家"])

    def test_load_keywords_file_ignores_blank_lines(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            path = Path(tmp_dir) / "keywords.txt"
            path.write_text("净水器\n\n 空气净化器 \n", encoding="utf-8")

            self.assertEqual(load_keywords_file(path), ["净水器", "空气净化器"])

    def test_run_keyword_mining_exports_cleaned_csv_files(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            keywords_path = Path(tmp_dir) / "keywords.txt"
            keywords_path.write_text("净水器\n空气净化器\n", encoding="utf-8")
            output_dir = Path(tmp_dir) / "output"
            options = RunOptions(
                keywords_file=keywords_path,
                output_dir=output_dir,
                engines={"baidu": True, "bing": False},
                depth=1,
                max_keywords_per_seed=3,
                negative_words=["招聘"],
                required_words=[],
                ai_enabled=False,
                ai_provider="deepseek",
                ai_api_key="",
                min_delay_seconds=0,
                max_delay_seconds=0,
            )
            fetchers = {
                "baidu": FakeFetcher(
                    "baidu",
                    {
                        "净水器": ["净水器品牌", "净水器招聘"],
                        "空气净化器": ["空气净化器品牌"],
                    },
                )
            }

            result = run_keyword_mining(options, fetchers=fetchers, timestamp_provider=lambda: "20260709-120000")

            self.assertEqual(result.seed_count, 2)
            self.assertEqual(result.keyword_count, 2)
            self.assertTrue(result.exported_paths["wide"].exists())
            self.assertTrue(result.exported_paths["detail"].exists())

            with result.exported_paths["wide"].open("r", encoding="utf-8-sig", newline="") as file_obj:
                rows = list(csv.reader(file_obj))

        self.assertEqual(rows[0], ["净水器", "空气净化器"])
        self.assertEqual(rows[1], ["净水器品牌", "空气净化器品牌"])

    def test_run_keyword_mining_writes_failure_log_and_continues(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            keywords_path = Path(tmp_dir) / "keywords.txt"
            keywords_path.write_text("净水器\n", encoding="utf-8")
            log_dir = Path(tmp_dir) / "logs"
            options = RunOptions(
                keywords_file=keywords_path,
                output_dir=Path(tmp_dir) / "output",
                engines={"baidu": True, "bing": True},
                depth=1,
                max_keywords_per_seed=3,
                negative_words=[],
                required_words=[],
                ai_enabled=False,
                ai_provider="deepseek",
                ai_api_key="",
                max_retries=1,
                min_delay_seconds=0,
                max_delay_seconds=0,
                log_dir=log_dir,
            )
            fetchers = {
                "baidu": FakeFetcher("baidu", {"净水器": ["净水器品牌"]}),
                "bing": BrokenFetcher(),
            }

            result = run_keyword_mining(options, fetchers=fetchers, timestamp_provider=lambda: "20260709-120000")

            log_text = (log_dir / "failures.log").read_text(encoding="utf-8")

        self.assertEqual(result.keyword_count, 1)
        self.assertIn("bing", log_text)
        self.assertIn("净水器", log_text)

    def test_run_keyword_mining_limits_depth_two_expansion(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            keywords_path = Path(tmp_dir) / "keywords.txt"
            keywords_path.write_text("净水器\n", encoding="utf-8")
            options = RunOptions(
                keywords_file=keywords_path,
                output_dir=Path(tmp_dir) / "output",
                engines={"baidu": True, "bing": False},
                depth=2,
                max_keywords_per_seed=20,
                max_expansion_seeds_per_level=2,
                negative_words=[],
                required_words=[],
                ai_enabled=False,
                ai_provider="deepseek",
                ai_api_key="",
                min_delay_seconds=0,
                max_delay_seconds=0,
            )
            baidu = FakeFetcher(
                "baidu",
                {
                    "净水器": ["词1", "词2", "词3"],
                    "词1": ["词1扩展"],
                    "词2": ["词2扩展"],
                    "词3": ["词3扩展"],
                },
            )

            result = run_keyword_mining(
                options,
                fetchers={"baidu": baidu},
                timestamp_provider=lambda: "20260710-120000",
            )

        self.assertEqual(baidu.calls, ["净水器", "词1", "词2"])
        self.assertEqual(result.keyword_count, 5)


if __name__ == "__main__":
    unittest.main()
