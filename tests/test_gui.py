import unittest

from gui import build_start_summary, format_gui_dependency_error, run_in_background


class FakeThread:
    created = []

    def __init__(self, target, daemon):
        self.target = target
        self.daemon = daemon
        self.started = False
        FakeThread.created.append(self)

    def start(self):
        self.started = True
        self.target()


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

    def test_run_in_background_uses_daemon_thread_and_schedules_success_callback(self):
        FakeThread.created = []
        scheduled_callbacks = []
        results = []

        run_in_background(
            task=lambda: "ok",
            on_success=results.append,
            on_error=lambda exc: results.append(str(exc)),
            schedule_ui_update=scheduled_callbacks.append,
            thread_factory=FakeThread,
        )

        self.assertEqual(len(FakeThread.created), 1)
        self.assertTrue(FakeThread.created[0].daemon)
        self.assertTrue(FakeThread.created[0].started)
        self.assertEqual(results, [])

        scheduled_callbacks[0]()

        self.assertEqual(results, ["ok"])

    def test_run_in_background_schedules_error_callback(self):
        FakeThread.created = []
        scheduled_callbacks = []
        errors = []

        run_in_background(
            task=lambda: (_ for _ in ()).throw(RuntimeError("boom")),
            on_success=lambda result: None,
            on_error=errors.append,
            schedule_ui_update=scheduled_callbacks.append,
            thread_factory=FakeThread,
        )

        scheduled_callbacks[0]()

        self.assertEqual(str(errors[0]), "boom")


if __name__ == "__main__":
    unittest.main()
