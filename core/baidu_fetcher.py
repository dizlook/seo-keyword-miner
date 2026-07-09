from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any


BAIDU_SUGGEST_URL = "https://suggestion.baidu.com/su"


@dataclass(frozen=True)
class KeywordResult:
    keyword: str
    engine: str
    source: str


class BaiduFetcher:
    def __init__(self, session: Any | None = None, timeout: int = 10) -> None:
        self.session = session or self._create_default_session()
        self.timeout = timeout

    def fetch_suggestions(self, seed_keyword: str) -> list[str]:
        keyword = seed_keyword.strip()
        if not keyword:
            return []

        try:
            response = self.session.get(
                BAIDU_SUGGEST_URL,
                params={
                    "wd": keyword,
                    "json": 1,
                    "p": 3,
                    "ie": "utf-8",
                },
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/126.0 Safari/537.36"
                    ),
                    "Referer": "https://www.baidu.com/",
                },
                timeout=self.timeout,
            )
            response.raise_for_status()
            payload = self._parse_payload(response)
        except Exception:
            return []

        return self._extract_keywords(payload)

    def fetch_keywords(self, seed_keyword: str) -> list[KeywordResult]:
        return [
            KeywordResult(keyword=keyword, engine="baidu", source="suggestion")
            for keyword in self.fetch_suggestions(seed_keyword)
        ]

    @staticmethod
    def _normalize_keywords(raw_keywords: Any) -> list[str]:
        if not isinstance(raw_keywords, list):
            return []

        seen = set()
        cleaned = []
        for item in raw_keywords:
            keyword = str(item).strip()
            if not keyword or keyword in seen:
                continue
            seen.add(keyword)
            cleaned.append(keyword)
        return cleaned

    @staticmethod
    def _create_default_session() -> Any:
        try:
            import requests
        except ImportError as exc:
            raise RuntimeError("缺少 requests 依赖，请先运行：pip install -r requirements.txt") from exc
        return requests.Session()

    @staticmethod
    def _parse_payload(response: Any) -> Any:
        try:
            return response.json()
        except Exception:
            text = getattr(response, "text", "").strip()

        if not text:
            return {}

        if text.startswith("window.baidu.sug(") and text.endswith(");"):
            text = text[len("window.baidu.sug(") : -2]
        elif "(" in text and text.endswith(");"):
            text = text[text.find("(") + 1 : -2]

        return json.loads(text)

    @classmethod
    def _extract_keywords(cls, payload: Any) -> list[str]:
        if isinstance(payload, dict):
            return cls._normalize_keywords(payload.get("s", []))
        if isinstance(payload, list) and len(payload) >= 2:
            return cls._normalize_keywords(payload[1])
        return []


def fetch_baidu_keywords(seed_keyword: str, timeout: int = 10) -> list[KeywordResult]:
    return BaiduFetcher(timeout=timeout).fetch_keywords(seed_keyword)
