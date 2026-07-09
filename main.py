from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Mapping

from core.ai_expander import AIExpander
from core.baidu_fetcher import BaiduFetcher
from core.bing_fetcher import BingFetcher
from core.cleaner import KeywordCleaner
from core.exporter import CsvExporter
from core.miner import KeywordMiner, MinedKeyword


@dataclass(frozen=True)
class RunOptions:
    keywords_file: str | Path
    output_dir: str | Path = "output"
    engines: Mapping[str, bool] | None = None
    depth: int = 1
    max_keywords_per_seed: int = 300
    max_expansion_seeds_per_level: int | None = 5
    negative_words: list[str] | None = None
    required_words: list[str] | None = None
    ai_enabled: bool = False
    ai_provider: str = "deepseek"
    ai_api_key: str = ""
    ai_model: str = ""
    export_wide_csv: bool = True
    export_detail_csv: bool = True
    max_retries: int = 2
    min_delay_seconds: float = 1.5
    max_delay_seconds: float = 4.0
    log_dir: str | Path = "logs"
    logging_enabled: bool = True


@dataclass(frozen=True)
class RunResult:
    seed_count: int
    keyword_count: int
    exported_paths: dict[str, Path]
    data: dict[str, list[MinedKeyword]]


def parse_filter_words(text: str) -> list[str]:
    return [part.strip() for part in re.split(r"[,，\n\r]+", text) if part.strip()]


def load_keywords_file(path: str | Path) -> list[str]:
    file_path = Path(path)
    return [line.strip() for line in file_path.read_text(encoding="utf-8").splitlines() if line.strip()]


def run_keyword_mining(
    options: RunOptions,
    *,
    fetchers: Mapping[str, object] | None = None,
    timestamp_provider: Callable[[], str] | None = None,
) -> RunResult:
    keywords = load_keywords_file(options.keywords_file)
    selected_fetchers = _build_selected_fetchers(options.engines or {"baidu": True, "bing": True}, fetchers)

    miner = KeywordMiner(
        fetchers=selected_fetchers,
        max_retries=options.max_retries,
        min_delay_seconds=options.min_delay_seconds,
        max_delay_seconds=options.max_delay_seconds,
        failure_logger=_build_failure_logger(options) if options.logging_enabled else None,
    )
    mined = miner.mine(
        keywords,
        depth=options.depth,
        max_keywords_per_seed=options.max_keywords_per_seed,
        max_expansion_seeds_per_level=options.max_expansion_seeds_per_level,
        negative_words=options.negative_words or [],
        required_words=options.required_words or [],
    )

    with_ai = _append_ai_keywords(mined, options)

    cleaner = KeywordCleaner(
        stopwords=KeywordCleaner.load_word_file("config/stopwords.txt"),
        blacklist_words=KeywordCleaner.load_word_file("config/blacklist.txt"),
    )
    cleaned = {seed: cleaner.clean_mined_keywords(items) for seed, items in with_ai.items()}

    exporter = CsvExporter(output_dir=options.output_dir, timestamp_provider=timestamp_provider)
    exported_paths = exporter.export_all(
        cleaned,
        export_wide=options.export_wide_csv,
        export_detail=options.export_detail_csv,
    )

    return RunResult(
        seed_count=len(keywords),
        keyword_count=sum(len(items) for items in cleaned.values()),
        exported_paths=exported_paths,
        data=cleaned,
    )


def launch_gui() -> None:
    from gui import SeoKeywordMinerApp

    app = SeoKeywordMinerApp(run_handler=run_keyword_mining)
    app.run()


def _build_selected_fetchers(engines: Mapping[str, bool], fetchers: Mapping[str, object] | None) -> list[object]:
    available_fetchers = fetchers or {
        "baidu": BaiduFetcher(),
        "bing": BingFetcher(),
    }
    selected = []
    for name in ("baidu", "bing"):
        if engines.get(name) and name in available_fetchers:
            selected.append(available_fetchers[name])
    return selected


def _build_failure_logger(options: RunOptions):
    log_dir = Path(options.log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "failures.log"

    def write_failure(message: str) -> None:
        with log_path.open("a", encoding="utf-8") as file_obj:
            file_obj.write(f"{message}\n")

    return write_failure


def _append_ai_keywords(data: dict[str, list[MinedKeyword]], options: RunOptions) -> dict[str, list[MinedKeyword]]:
    expander = AIExpander(
        enabled=options.ai_enabled,
        provider=options.ai_provider,
        api_key=options.ai_api_key,
        model=options.ai_model,
    )

    updated: dict[str, list[MinedKeyword]] = {}
    for seed, items in data.items():
        base_keywords = [item.keyword for item in items]
        ai_keywords = expander.expand(seed, base_keywords)
        ai_items = [
            MinedKeyword(
                seed_keyword=seed,
                keyword=keyword,
                engine="ai",
                source=options.ai_provider,
                level=0,
            )
            for keyword in ai_keywords
        ]
        updated[seed] = [*items, *ai_items]
    return updated


def main() -> None:
    launch_gui()


if __name__ == "__main__":
    main()
