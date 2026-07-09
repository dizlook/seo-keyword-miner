from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
from typing import Callable

from core.miner import MinedKeyword


class CsvExporter:
    def __init__(
        self,
        *,
        output_dir: str | Path = "output",
        timestamp_provider: Callable[[], str] | None = None,
    ) -> None:
        self.output_dir = Path(output_dir)
        self.timestamp_provider = timestamp_provider or self._default_timestamp

    def export_wide_csv(self, data: dict[str, list[MinedKeyword]]) -> Path:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        path = self.output_dir / f"keywords-wide-{self.timestamp_provider()}.csv"

        seeds = list(data.keys())
        max_rows = max((len(items) for items in data.values()), default=0)
        rows = [seeds]
        for index in range(max_rows):
            row = []
            for seed in seeds:
                items = data.get(seed, [])
                row.append(items[index].keyword if index < len(items) else "")
            rows.append(row)

        self._write_rows(path, rows)
        return path

    def export_detail_csv(self, data: dict[str, list[MinedKeyword]]) -> Path:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        path = self.output_dir / f"keywords-detail-{self.timestamp_provider()}.csv"

        rows = [["核心词", "长尾词", "搜索引擎", "来源", "层级"]]
        for seed, items in data.items():
            for item in items:
                rows.append(
                    [
                        seed,
                        item.keyword,
                        item.engine,
                        item.source,
                        str(item.level),
                    ]
                )

        self._write_rows(path, rows)
        return path

    def export_all(
        self,
        data: dict[str, list[MinedKeyword]],
        *,
        export_wide: bool = True,
        export_detail: bool = True,
    ) -> dict[str, Path]:
        paths: dict[str, Path] = {}
        if export_wide:
            paths["wide"] = self.export_wide_csv(data)
        if export_detail:
            paths["detail"] = self.export_detail_csv(data)
        return paths

    @staticmethod
    def _write_rows(path: Path, rows: list[list[str]]) -> None:
        with path.open("w", encoding="utf-8-sig", newline="") as file_obj:
            writer = csv.writer(file_obj)
            writer.writerows(rows)

    @staticmethod
    def _default_timestamp() -> str:
        return datetime.now().strftime("%Y%m%d-%H%M%S")
