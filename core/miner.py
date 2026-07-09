from __future__ import annotations

import random
import time
from dataclasses import dataclass
from typing import Any, Callable, Iterable


@dataclass(frozen=True)
class MinedKeyword:
    seed_keyword: str
    keyword: str
    engine: str
    source: str
    level: int


class KeywordMiner:
    def __init__(
        self,
        fetchers: Iterable[Any],
        *,
        max_retries: int = 0,
        min_delay_seconds: float = 0.0,
        max_delay_seconds: float = 0.0,
        failure_logger: Callable[[str], None] | None = None,
        random_provider: Callable[[], float] | None = None,
        sleep_func: Callable[[float], None] | None = None,
    ) -> None:
        self.fetchers = list(fetchers)
        self.max_retries = max(0, int(max_retries))
        self.min_delay_seconds = max(0.0, float(min_delay_seconds))
        self.max_delay_seconds = max(self.min_delay_seconds, float(max_delay_seconds))
        self.failure_logger = failure_logger
        self.random_provider = random_provider or random.random
        self.sleep_func = sleep_func or time.sleep

    def mine(
        self,
        seed_keywords: Iterable[str],
        *,
        depth: int = 1,
        max_keywords_per_seed: int | None = None,
        max_expansion_seeds_per_level: int | None = 5,
        negative_words: Iterable[str] | None = None,
        required_words: Iterable[str] | None = None,
    ) -> dict[str, list[MinedKeyword]]:
        normalized_depth = max(1, min(int(depth), 2))
        normalized_expansion_limit = self._normalize_optional_limit(max_expansion_seeds_per_level)
        negative_list = self._normalize_filter_words(negative_words)
        required_list = self._normalize_filter_words(required_words)

        results: dict[str, list[MinedKeyword]] = {}
        for raw_seed in seed_keywords:
            seed = str(raw_seed).strip()
            if not seed:
                continue
            results[seed] = self._mine_one_seed(
                seed,
                depth=normalized_depth,
                max_keywords=max_keywords_per_seed,
                max_expansion_seeds_per_level=normalized_expansion_limit,
                negative_words=negative_list,
                required_words=required_list,
            )
        return results

    def _mine_one_seed(
        self,
        seed: str,
        *,
        depth: int,
        max_keywords: int | None,
        max_expansion_seeds_per_level: int | None,
        negative_words: list[str],
        required_words: list[str],
    ) -> list[MinedKeyword]:
        collected: list[MinedKeyword] = []
        seen = set()
        frontier = [seed]

        for level in range(1, depth + 1):
            next_frontier: list[str] = []
            frontier_to_fetch = frontier
            if level > 1 and max_expansion_seeds_per_level is not None:
                frontier_to_fetch = frontier[:max_expansion_seeds_per_level]

            for current_seed in frontier_to_fetch:
                for fetcher in self.fetchers:
                    for item in self._safe_fetch(fetcher, current_seed):
                        keyword = str(getattr(item, "keyword", "")).strip()
                        if not self._should_keep(keyword, seen, negative_words, required_words):
                            continue

                        seen.add(keyword)
                        mined = MinedKeyword(
                            seed_keyword=seed,
                            keyword=keyword,
                            engine=str(getattr(item, "engine", "")),
                            source=str(getattr(item, "source", "")),
                            level=level,
                        )
                        collected.append(mined)
                        next_frontier.append(keyword)

                        if max_keywords is not None and len(collected) >= max_keywords:
                            return collected
            frontier = next_frontier
            if not frontier:
                break

        return collected

    def _safe_fetch(self, fetcher: Any, seed_keyword: str) -> list[Any]:
        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            self._delay_before_fetch()
            try:
                return list(fetcher.fetch_keywords(seed_keyword))
            except Exception as exc:
                last_error = exc
                if attempt >= self.max_retries:
                    break

        if self.failure_logger is not None:
            engine = getattr(fetcher, "engine", fetcher.__class__.__name__)
            self.failure_logger(f"fetch failed engine={engine} keyword={seed_keyword} error={last_error}")
        return []

    def _delay_before_fetch(self) -> None:
        if self.max_delay_seconds <= 0:
            return
        delay = self.min_delay_seconds
        if self.max_delay_seconds > self.min_delay_seconds:
            delay += (self.max_delay_seconds - self.min_delay_seconds) * self.random_provider()
        if delay > 0:
            self.sleep_func(delay)

    @staticmethod
    def _normalize_filter_words(words: Iterable[str] | None) -> list[str]:
        if words is None:
            return []
        return [str(word).strip() for word in words if str(word).strip()]

    @staticmethod
    def _normalize_optional_limit(value: int | None) -> int | None:
        if value is None:
            return None
        return max(0, int(value))

    @staticmethod
    def _should_keep(
        keyword: str,
        seen: set[str],
        negative_words: list[str],
        required_words: list[str],
    ) -> bool:
        if not keyword or keyword in seen:
            return False
        if any(word in keyword for word in negative_words):
            return False
        if required_words and not all(word in keyword for word in required_words):
            return False
        return True
