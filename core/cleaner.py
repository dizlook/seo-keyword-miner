from __future__ import annotations

from pathlib import Path
from typing import Iterable, TypeVar


T = TypeVar("T")


class KeywordCleaner:
    def __init__(
        self,
        *,
        stopwords: Iterable[str] | None = None,
        blacklist_words: Iterable[str] | None = None,
        min_length: int = 2,
    ) -> None:
        self.stopwords = self._normalize_word_set(stopwords)
        self.blacklist_words = self._normalize_word_set(blacklist_words)
        self.min_length = max(1, int(min_length))

    def clean_keywords(self, keywords: Iterable[str]) -> list[str]:
        seen = set()
        cleaned: list[str] = []
        for raw_keyword in keywords:
            keyword = str(raw_keyword).strip()
            if not self._is_valid_keyword(keyword, seen):
                continue
            seen.add(keyword)
            cleaned.append(keyword)
        return cleaned

    def clean_mined_keywords(self, items: Iterable[T]) -> list[T]:
        seen = set()
        cleaned: list[T] = []
        for item in items:
            keyword = str(getattr(item, "keyword", "")).strip()
            if not self._is_valid_keyword(keyword, seen):
                continue
            seen.add(keyword)
            cleaned.append(item)
        return cleaned

    @staticmethod
    def load_word_file(path: str | Path) -> list[str]:
        file_path = Path(path)
        if not file_path.exists():
            return []

        words = []
        for line in file_path.read_text(encoding="utf-8").splitlines():
            word = line.strip()
            if not word or word.startswith("#"):
                continue
            words.append(word)
        return words

    def _is_valid_keyword(self, keyword: str, seen: set[str]) -> bool:
        if not keyword or keyword in seen:
            return False
        if len(keyword) < self.min_length:
            return False
        if self._looks_invalid(keyword):
            return False
        if any(word in keyword for word in self.stopwords):
            return False
        if any(word in keyword for word in self.blacklist_words):
            return False
        return True

    @staticmethod
    def _normalize_word_set(words: Iterable[str] | None) -> set[str]:
        if words is None:
            return set()
        return {str(word).strip() for word in words if str(word).strip()}

    @staticmethod
    def _looks_invalid(keyword: str) -> bool:
        meaningful_chars = [char for char in keyword if char.isalnum() or "\u4e00" <= char <= "\u9fff"]
        return not meaningful_chars
