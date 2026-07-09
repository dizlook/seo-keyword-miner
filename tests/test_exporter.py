import csv
import tempfile
import unittest
from pathlib import Path

from core.exporter import CsvExporter
from core.miner import MinedKeyword


class CsvExporterTest(unittest.TestCase):
    def test_export_wide_csv_writes_one_seed_per_column(self):
        data = {
            "净水器": [
                MinedKeyword("净水器", "净水器品牌", "baidu", "suggestion", 1),
                MinedKeyword("净水器", "净水器价格", "bing", "suggestion", 1),
            ],
            "空气净化器": [
                MinedKeyword("空气净化器", "空气净化器品牌", "baidu", "suggestion", 1),
            ],
        }

        with tempfile.TemporaryDirectory() as tmp_dir:
            exporter = CsvExporter(output_dir=tmp_dir, timestamp_provider=lambda: "20260709-120000")
            path = exporter.export_wide_csv(data)

            self.assertEqual(path.name, "keywords-wide-20260709-120000.csv")
            rows = self._read_csv(path)

        self.assertEqual(
            rows,
            [
                ["净水器", "空气净化器"],
                ["净水器品牌", "空气净化器品牌"],
                ["净水器价格", ""],
            ],
        )

    def test_export_detail_csv_writes_metadata_rows(self):
        data = {
            "净水器": [
                MinedKeyword("净水器", "净水器品牌", "baidu", "suggestion", 1),
                MinedKeyword("净水器", "净水器价格", "bing", "suggestion", 2),
            ],
        }

        with tempfile.TemporaryDirectory() as tmp_dir:
            exporter = CsvExporter(output_dir=tmp_dir, timestamp_provider=lambda: "20260709-120000")
            path = exporter.export_detail_csv(data)

            self.assertEqual(path.name, "keywords-detail-20260709-120000.csv")
            rows = self._read_csv(path)

        self.assertEqual(
            rows,
            [
                ["核心词", "长尾词", "搜索引擎", "来源", "层级"],
                ["净水器", "净水器品牌", "baidu", "suggestion", "1"],
                ["净水器", "净水器价格", "bing", "suggestion", "2"],
            ],
        )

    def test_export_all_returns_selected_paths(self):
        data = {"净水器": [MinedKeyword("净水器", "净水器品牌", "baidu", "suggestion", 1)]}

        with tempfile.TemporaryDirectory() as tmp_dir:
            exporter = CsvExporter(output_dir=tmp_dir, timestamp_provider=lambda: "20260709-120000")
            paths = exporter.export_all(data, export_wide=True, export_detail=True)

            self.assertEqual(set(paths.keys()), {"wide", "detail"})
            self.assertTrue(paths["wide"].exists())
            self.assertTrue(paths["detail"].exists())

    @staticmethod
    def _read_csv(path: Path):
        with path.open("r", encoding="utf-8-sig", newline="") as file_obj:
            return list(csv.reader(file_obj))


if __name__ == "__main__":
    unittest.main()
