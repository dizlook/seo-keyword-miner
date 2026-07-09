import unittest

from gui import build_start_summary, format_gui_dependency_error


class GuiSummaryTest(unittest.TestCase):
    def test_build_start_summary_reports_selected_options(self):
        summary = build_start_summary(
            keywords_file="/tmp/keywords.txt",
            engines={"baidu": True, "bing": False},
            depth=2,
            negative_words="招聘,电话",
            required_words="厂家",
            ai_enabled=True,
            ai_provider="deepseek",
        )

        self.assertIn("关键词文件：/tmp/keywords.txt", summary)
        self.assertIn("搜索引擎：百度", summary)
        self.assertIn("挖掘深度：2", summary)
        self.assertIn("否定词：招聘,电话", summary)
        self.assertIn("必含词：厂家", summary)
        self.assertIn("AI 补词：启用（deepseek）", summary)

    def test_format_gui_dependency_error_mentions_tkinter_when_missing(self):
        message = format_gui_dependency_error(ModuleNotFoundError("No module named '_tkinter'"))

        self.assertIn("Tkinter", message)
        self.assertIn("带 Tkinter 的 Python", message)


if __name__ == "__main__":
    unittest.main()
