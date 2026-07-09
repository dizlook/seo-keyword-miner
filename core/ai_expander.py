from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Iterable


@dataclass(frozen=True)
class ProviderConfig:
    base_url: str
    model: str


PROVIDERS = {
    "deepseek": ProviderConfig(
        base_url="https://api.deepseek.com/v1",
        model="deepseek-v4-flash",
    ),
    "tongyi": ProviderConfig(
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        model="qwen-plus",
    ),
}


class AIExpander:
    def __init__(
        self,
        *,
        enabled: bool = False,
        provider: str = "deepseek",
        api_key: str = "",
        model: str = "",
        session: Any | None = None,
        timeout: int = 30,
    ) -> None:
        self.enabled = enabled
        self.provider = provider
        self.api_key = api_key.strip()
        self.model = model.strip()
        self.session = session
        self.timeout = timeout

    def expand(
        self,
        seed_keyword: str,
        base_keywords: Iterable[str],
        *,
        max_items: int = 20,
    ) -> list[str]:
        if not self.enabled or not self.api_key:
            return []

        provider_config = PROVIDERS.get(self.provider)
        if provider_config is None:
            return []

        try:
            session = self.session or self._create_default_session()
            response = session.post(
                f"{provider_config.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model or provider_config.model,
                    "messages": self._build_messages(seed_keyword, base_keywords, max_items),
                    "temperature": 0.7,
                },
                timeout=self.timeout,
            )
            response.raise_for_status()
            payload = response.json()
            content = payload["choices"][0]["message"]["content"]
        except Exception:
            return []

        return self._parse_keywords(content, max_items=max_items)

    @staticmethod
    def _build_messages(seed_keyword: str, base_keywords: Iterable[str], max_items: int) -> list[dict[str, str]]:
        keyword_lines = "\n".join(f"- {keyword}" for keyword in base_keywords if str(keyword).strip())
        user_prompt = (
            f"核心词：{seed_keyword}\n"
            f"已有真实搜索词：\n{keyword_lines}\n\n"
            f"请补充 {max_items} 个中文疑问式 SEO 长尾关键词。"
            "只输出关键词，每行一个，不要解释，不要编号。"
        )
        return [
            {"role": "system", "content": "你是 SEO 长尾关键词助手，只输出简洁、可搜索的中文关键词。"},
            {"role": "user", "content": user_prompt},
        ]

    @staticmethod
    def _parse_keywords(content: str, *, max_items: int) -> list[str]:
        seen = set()
        keywords = []
        for line in str(content).splitlines():
            keyword = re.sub(r"^\s*(?:[-*•]\s*|\d+[\.、)]\s*)", "", line).strip()
            keyword = keyword.strip("\"'“”‘’")
            if not keyword or keyword in seen:
                continue
            seen.add(keyword)
            keywords.append(keyword)
            if len(keywords) >= max_items:
                break
        return keywords

    @staticmethod
    def _create_default_session() -> Any:
        try:
            import requests
        except ImportError as exc:
            raise RuntimeError("缺少 requests 依赖，请先运行：pip install -r requirements.txt") from exc
        return requests.Session()
