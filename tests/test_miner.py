import unittest

from core.miner import KeywordMiner


class FakeResult:
    def __init__(self, keyword, engine, source):
        self.keyword = keyword
        self.engine = engine
        self.source = source


class FakeFetcher:
    def __init__(self, engine, mapping):
        self.engine = engine
        self.mapping = mapping
        self.calls = []

    def fetch_keywords(self, seed_keyword):
        self.calls.append(seed_keyword)
        return [
            FakeResult(keyword=item, engine=self.engine, source="suggestion")
            for item in self.mapping.get(seed_keyword, [])
        ]


class FlakyFetcher:
    engine = "baidu"

    def __init__(self):
        self.calls = 0

    def fetch_keywords(self, seed_keyword):
        self.calls += 1
        if self.calls == 1:
            raise RuntimeError("temporary failure")
        return [FakeResult(f"{seed_keyword}品牌", "baidu", "suggestion")]


class BrokenFetcher:
    engine = "bing"

    def fetch_keywords(self, seed_keyword):
        raise RuntimeError("always broken")


class KeywordMinerTest(unittest.TestCase):
    def test_depth_one_mines_each_seed_from_selected_fetchers(self):
        fetcher = FakeFetcher("baidu", {"净水器": ["净水器品牌", "净水器价格"]})
        miner = KeywordMiner(fetchers=[fetcher])

        result = miner.mine(["净水器"], depth=1)

        self.assertEqual(fetcher.calls, ["净水器"])
        self.assertEqual([item.keyword for item in result["净水器"]], ["净水器品牌", "净水器价格"])
        self.assertEqual(result["净水器"][0].seed_keyword, "净水器")
        self.assertEqual(result["净水器"][0].engine, "baidu")
        self.assertEqual(result["净水器"][0].level, 1)

    def test_retries_failed_fetcher_before_skipping(self):
        fetcher = FlakyFetcher()
        miner = KeywordMiner(fetchers=[fetcher], max_retries=1)

        result = miner.mine(["净水器"], depth=1)

        self.assertEqual(fetcher.calls, 2)
        self.assertEqual([item.keyword for item in result["净水器"]], ["净水器品牌"])

    def test_logs_failure_and_continues_with_other_fetchers(self):
        logs = []
        broken = BrokenFetcher()
        working = FakeFetcher("baidu", {"净水器": ["净水器品牌"]})
        miner = KeywordMiner(fetchers=[broken, working], max_retries=1, failure_logger=logs.append)

        result = miner.mine(["净水器"], depth=1)

        self.assertEqual([item.keyword for item in result["净水器"]], ["净水器品牌"])
        self.assertEqual(len(logs), 1)
        self.assertIn("bing", logs[0])
        self.assertIn("净水器", logs[0])

    def test_delay_runs_between_fetch_attempts(self):
        delays = []
        miner = KeywordMiner(
            fetchers=[FakeFetcher("baidu", {"净水器": ["净水器品牌"]})],
            min_delay_seconds=1.0,
            max_delay_seconds=3.0,
            random_provider=lambda: 0.5,
            sleep_func=delays.append,
        )

        miner.mine(["净水器"], depth=1)

        self.assertEqual(delays, [2.0])

    def test_depth_two_uses_level_one_keywords_as_next_seeds(self):
        fetcher = FakeFetcher(
            "baidu",
            {
                "净水器": ["净水器品牌"],
                "净水器品牌": ["净水器品牌排行榜"],
            },
        )
        miner = KeywordMiner(fetchers=[fetcher])

        result = miner.mine(["净水器"], depth=2)

        self.assertEqual(fetcher.calls, ["净水器", "净水器品牌"])
        self.assertEqual(
            [item.keyword for item in result["净水器"]],
            ["净水器品牌", "净水器品牌排行榜"],
        )
        self.assertEqual([item.level for item in result["净水器"]], [1, 2])

    def test_depth_two_limits_next_level_expansion_seeds(self):
        fetcher = FakeFetcher(
            "baidu",
            {
                "净水器": ["词1", "词2", "词3", "词4", "词5", "词6"],
                "词1": ["词1扩展"],
                "词2": ["词2扩展"],
                "词3": ["词3扩展"],
                "词4": ["词4扩展"],
                "词5": ["词5扩展"],
                "词6": ["词6扩展"],
            },
        )
        miner = KeywordMiner(fetchers=[fetcher])

        result = miner.mine(["净水器"], depth=2, max_expansion_seeds_per_level=5)

        self.assertEqual(fetcher.calls, ["净水器", "词1", "词2", "词3", "词4", "词5"])
        self.assertNotIn("词6扩展", [item.keyword for item in result["净水器"]])

    def test_filters_negative_and_required_words(self):
        fetcher = FakeFetcher(
            "bing",
            {"净水器": ["净水器品牌", "净水器招聘", "空气净化器品牌"]},
        )
        miner = KeywordMiner(fetchers=[fetcher])

        result = miner.mine(
            ["净水器"],
            depth=1,
            negative_words=["招聘"],
            required_words=["净水器"],
        )

        self.assertEqual([item.keyword for item in result["净水器"]], ["净水器品牌"])

    def test_max_keywords_per_seed_limits_output(self):
        fetcher = FakeFetcher("baidu", {"净水器": ["词1", "词2", "词3"]})
        miner = KeywordMiner(fetchers=[fetcher])

        result = miner.mine(["净水器"], depth=1, max_keywords_per_seed=2)

        self.assertEqual([item.keyword for item in result["净水器"]], ["词1", "词2"])

    def test_deduplicates_across_fetchers(self):
        baidu = FakeFetcher("baidu", {"净水器": ["净水器品牌", "净水器价格"]})
        bing = FakeFetcher("bing", {"净水器": ["净水器品牌", "净水器安装"]})
        miner = KeywordMiner(fetchers=[baidu, bing])

        result = miner.mine(["净水器"], depth=1)

        self.assertEqual(
            [item.keyword for item in result["净水器"]],
            ["净水器品牌", "净水器价格", "净水器安装"],
        )
        self.assertEqual(result["净水器"][0].engine, "baidu")


if __name__ == "__main__":
    unittest.main()
