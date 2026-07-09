import unittest

from core.baidu_fetcher import BaiduFetcher


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self.payload = payload
        self.status_code = status_code
        self.text = payload if isinstance(payload, str) else ""

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        if isinstance(self.payload, Exception):
            raise self.payload
        if isinstance(self.payload, str):
            raise ValueError("not json")
        return self.payload


class FakeSession:
    def __init__(self, response):
        self.response = response
        self.last_url = None
        self.last_params = None

    def get(self, url, params=None, headers=None, timeout=None):
        self.last_url = url
        self.last_params = params
        self.last_headers = headers
        self.last_timeout = timeout
        return self.response


class BaiduFetcherTest(unittest.TestCase):
    def test_fetch_suggestions_returns_clean_unique_keywords(self):
        session = FakeSession(FakeResponse({"s": ["净水器品牌", "", "净水器价格", "净水器品牌"]}))
        fetcher = BaiduFetcher(session=session, timeout=3)

        keywords = fetcher.fetch_suggestions("净水器")

        self.assertEqual(keywords, ["净水器品牌", "净水器价格"])
        self.assertIn("suggestion.baidu.com", session.last_url)
        self.assertEqual(session.last_params["wd"], "净水器")
        self.assertEqual(session.last_timeout, 3)

    def test_fetch_suggestions_returns_empty_list_on_request_error(self):
        session = FakeSession(FakeResponse({}, status_code=500))
        fetcher = BaiduFetcher(session=session)

        self.assertEqual(fetcher.fetch_suggestions("净水器"), [])

    def test_fetch_suggestions_parses_baidu_jsonp_response(self):
        payload = 'window.baidu.sug({"q":"净水器","s":["净水器滤芯","净水器品牌"]});'
        session = FakeSession(FakeResponse(payload))
        fetcher = BaiduFetcher(session=session)

        self.assertEqual(fetcher.fetch_suggestions("净水器"), ["净水器滤芯", "净水器品牌"])

    def test_fetch_suggestions_parses_opensearch_response(self):
        payload = '["净水器",["净水器滤芯","净水器品牌"]]'
        session = FakeSession(FakeResponse(payload))
        fetcher = BaiduFetcher(session=session)

        self.assertEqual(fetcher.fetch_suggestions("净水器"), ["净水器滤芯", "净水器品牌"])

    def test_fetch_keywords_includes_source_metadata(self):
        session = FakeSession(FakeResponse({"s": ["净水器十大品牌"]}))
        fetcher = BaiduFetcher(session=session)

        results = fetcher.fetch_keywords("净水器")

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].keyword, "净水器十大品牌")
        self.assertEqual(results[0].source, "suggestion")
        self.assertEqual(results[0].engine, "baidu")


if __name__ == "__main__":
    unittest.main()
