import unittest

from core.ai_expander import AIExpander


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self.payload = payload
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        if isinstance(self.payload, Exception):
            raise self.payload
        return self.payload


class FakeSession:
    def __init__(self, response):
        self.response = response
        self.last_url = None
        self.last_headers = None
        self.last_json = None
        self.last_timeout = None

    def post(self, url, headers=None, json=None, timeout=None):
        self.last_url = url
        self.last_headers = headers
        self.last_json = json
        self.last_timeout = timeout
        return self.response


class AIExpanderTest(unittest.TestCase):
    def test_disabled_expander_returns_empty_list(self):
        expander = AIExpander(enabled=False, api_key="secret")

        self.assertEqual(expander.expand("净水器", ["净水器品牌"]), [])

    def test_missing_api_key_returns_empty_list(self):
        expander = AIExpander(enabled=True, api_key="")

        self.assertEqual(expander.expand("净水器", ["净水器品牌"]), [])

    def test_deepseek_request_uses_openai_compatible_payload(self):
        session = FakeSession(
            FakeResponse(
                {
                    "choices": [
                        {
                            "message": {
                                "content": "1. 净水器哪个品牌好\n- 净水器滤芯多久换一次\n净水器哪个品牌好"
                            }
                        }
                    ]
                }
            )
        )
        expander = AIExpander(enabled=True, provider="deepseek", api_key="secret", session=session, timeout=5)

        keywords = expander.expand("净水器", ["净水器品牌", "净水器滤芯"], max_items=3)

        self.assertEqual(keywords, ["净水器哪个品牌好", "净水器滤芯多久换一次"])
        self.assertEqual(session.last_url, "https://api.deepseek.com/v1/chat/completions")
        self.assertEqual(session.last_headers["Authorization"], "Bearer secret")
        self.assertEqual(session.last_json["model"], "deepseek-v4-flash")
        self.assertEqual(session.last_timeout, 5)

    def test_tongyi_request_uses_dashscope_compatible_endpoint(self):
        session = FakeSession(FakeResponse({"choices": [{"message": {"content": "净水器有必要装吗"}}]}))
        expander = AIExpander(enabled=True, provider="tongyi", api_key="secret", session=session)

        keywords = expander.expand("净水器", ["净水器品牌"])

        self.assertEqual(keywords, ["净水器有必要装吗"])
        self.assertEqual(session.last_url, "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions")
        self.assertEqual(session.last_json["model"], "qwen-plus")

    def test_request_error_returns_empty_list(self):
        session = FakeSession(FakeResponse({}, status_code=500))
        expander = AIExpander(enabled=True, api_key="secret", session=session)

        self.assertEqual(expander.expand("净水器", ["净水器品牌"]), [])


if __name__ == "__main__":
    unittest.main()
