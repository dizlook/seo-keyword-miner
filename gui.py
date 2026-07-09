from __future__ import annotations

import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Mapping

from main import RunOptions, parse_filter_words


APP_TITLE = "SEO 挖词工具"


@dataclass(frozen=True)
class GuiDefaults:
    depth: int = 1
    ai_provider: str = "deepseek"


def build_start_summary(
    *,
    keywords_file: str,
    engines: Mapping[str, bool],
    depth: int,
    negative_words: str,
    required_words: str,
    ai_enabled: bool,
    ai_provider: str,
) -> str:
    selected_engines = []
    if engines.get("baidu"):
        selected_engines.append("百度")
    if engines.get("bing"):
        selected_engines.append("必应")

    engine_text = "、".join(selected_engines) if selected_engines else "未选择"
    ai_text = f"启用（{ai_provider}）" if ai_enabled else "关闭"

    return "\n".join(
        [
            "准备开始挖词（当前阶段仅测试界面，不执行真实抓取）",
            f"关键词文件：{keywords_file or '未选择'}",
            f"搜索引擎：{engine_text}",
            f"挖掘深度：{depth}",
            f"否定词：{negative_words or '未填写'}",
            f"必含词：{required_words or '未填写'}",
            f"AI 补词：{ai_text}",
        ]
    )


def format_gui_dependency_error(error: Exception) -> str:
    detail = str(error)
    if "_tkinter" in detail or "tkinter" in detail.lower():
        return (
            "当前 Python 缺少 Tkinter 桌面组件。请安装或切换到带 Tkinter 的 Python，"
            "然后重新运行：pip install -r requirements.txt"
        )
    return "缺少桌面界面依赖，请先运行：pip install -r requirements.txt"


def run_in_background(
    *,
    task: Callable[[], object],
    on_success: Callable[[object], None],
    on_error: Callable[[Exception], None],
    schedule_ui_update: Callable[[Callable[[], None]], None],
    thread_factory: Callable[..., object] = threading.Thread,
) -> object:
    def worker() -> None:
        try:
            result = task()
        except Exception as exc:
            schedule_ui_update(lambda exc=exc: on_error(exc))
        else:
            schedule_ui_update(lambda result=result: on_success(result))

    thread = thread_factory(target=worker, daemon=True)
    thread.start()
    return thread


class SeoKeywordMinerApp:
    def __init__(self, run_handler: Callable[[RunOptions], object] | None = None) -> None:
        try:
            import customtkinter as ctk
            from tkinter import filedialog
        except ImportError as exc:
            raise RuntimeError(format_gui_dependency_error(exc)) from exc

        self.ctk = ctk
        self.filedialog = filedialog
        self.defaults = GuiDefaults()
        self.run_handler = run_handler

        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")

        self.root = ctk.CTk()
        self.root.title(APP_TITLE)
        self.root.geometry("860x620")
        self.root.minsize(760, 540)

        self.keywords_file_var = ctk.StringVar(value="")
        self.baidu_var = ctk.BooleanVar(value=True)
        self.bing_var = ctk.BooleanVar(value=True)
        self.depth_var = ctk.IntVar(value=self.defaults.depth)
        self.ai_enabled_var = ctk.BooleanVar(value=False)
        self.ai_provider_var = ctk.StringVar(value=self.defaults.ai_provider)

        self.negative_entry = None
        self.required_entry = None
        self.api_key_entry = None
        self.log_box = None
        self.start_button = None

        self._build_layout()

    def _build_layout(self) -> None:
        ctk = self.ctk

        self.root.grid_columnconfigure(0, weight=1)
        self.root.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self.root, corner_radius=0)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        title = ctk.CTkLabel(
            header,
            text=APP_TITLE,
            font=ctk.CTkFont(size=22, weight="bold"),
            anchor="w",
        )
        title.grid(row=0, column=0, padx=18, pady=(16, 2), sticky="ew")

        subtitle = ctk.CTkLabel(
            header,
            text="导入关键词文件，选择规则后开始挖词并导出 CSV",
            anchor="w",
        )
        subtitle.grid(row=1, column=0, padx=18, pady=(0, 14), sticky="ew")

        body = ctk.CTkFrame(self.root, corner_radius=0)
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_columnconfigure(0, weight=0)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        controls = ctk.CTkFrame(body)
        controls.grid(row=0, column=0, padx=16, pady=16, sticky="ns")
        controls.grid_columnconfigure(0, weight=1)

        self._build_controls(controls)

        log_panel = ctk.CTkFrame(body)
        log_panel.grid(row=0, column=1, padx=(0, 16), pady=16, sticky="nsew")
        log_panel.grid_columnconfigure(0, weight=1)
        log_panel.grid_rowconfigure(1, weight=1)

        log_title = ctk.CTkLabel(
            log_panel,
            text="运行日志",
            font=ctk.CTkFont(size=16, weight="bold"),
            anchor="w",
        )
        log_title.grid(row=0, column=0, padx=14, pady=(14, 8), sticky="ew")

        self.log_box = ctk.CTkTextbox(log_panel, wrap="word")
        self.log_box.grid(row=1, column=0, padx=14, pady=(0, 14), sticky="nsew")
        self._append_log("界面已启动。请选择 keywords.txt 后点击开始。")

    def _build_controls(self, parent) -> None:
        ctk = self.ctk

        file_label = ctk.CTkLabel(parent, text="关键词文件", anchor="w")
        file_label.grid(row=0, column=0, padx=14, pady=(14, 6), sticky="ew")

        file_row = ctk.CTkFrame(parent, fg_color="transparent")
        file_row.grid(row=1, column=0, padx=14, pady=(0, 14), sticky="ew")
        file_row.grid_columnconfigure(0, weight=1)

        file_entry = ctk.CTkEntry(
            file_row,
            textvariable=self.keywords_file_var,
            placeholder_text="请选择 keywords.txt",
            width=280,
        )
        file_entry.grid(row=0, column=0, sticky="ew")

        browse_button = ctk.CTkButton(file_row, text="选择", width=72, command=self._choose_keywords_file)
        browse_button.grid(row=0, column=1, padx=(8, 0))

        engine_label = ctk.CTkLabel(parent, text="搜索引擎", anchor="w")
        engine_label.grid(row=2, column=0, padx=14, pady=(4, 6), sticky="ew")

        engine_row = ctk.CTkFrame(parent, fg_color="transparent")
        engine_row.grid(row=3, column=0, padx=14, pady=(0, 14), sticky="ew")

        baidu_box = ctk.CTkCheckBox(engine_row, text="百度", variable=self.baidu_var)
        baidu_box.grid(row=0, column=0, padx=(0, 18))

        bing_box = ctk.CTkCheckBox(engine_row, text="必应", variable=self.bing_var)
        bing_box.grid(row=0, column=1)

        depth_label = ctk.CTkLabel(parent, text="挖掘深度", anchor="w")
        depth_label.grid(row=4, column=0, padx=14, pady=(4, 6), sticky="ew")

        depth_control = ctk.CTkSegmentedButton(
            parent,
            values=["1", "2"],
            command=self._set_depth,
        )
        depth_control.set(str(self.defaults.depth))
        depth_control.grid(row=5, column=0, padx=14, pady=(0, 14), sticky="ew")

        negative_label = ctk.CTkLabel(parent, text="否定词", anchor="w")
        negative_label.grid(row=6, column=0, padx=14, pady=(4, 6), sticky="ew")

        self.negative_entry = ctk.CTkEntry(parent, placeholder_text="多个词用逗号分隔")
        self.negative_entry.grid(row=7, column=0, padx=14, pady=(0, 14), sticky="ew")

        required_label = ctk.CTkLabel(parent, text="必含词", anchor="w")
        required_label.grid(row=8, column=0, padx=14, pady=(4, 6), sticky="ew")

        self.required_entry = ctk.CTkEntry(parent, placeholder_text="多个词用逗号分隔")
        self.required_entry.grid(row=9, column=0, padx=14, pady=(0, 14), sticky="ew")

        ai_label = ctk.CTkLabel(parent, text="AI 补词", anchor="w")
        ai_label.grid(row=10, column=0, padx=14, pady=(4, 6), sticky="ew")

        ai_row = ctk.CTkFrame(parent, fg_color="transparent")
        ai_row.grid(row=11, column=0, padx=14, pady=(0, 10), sticky="ew")
        ai_row.grid_columnconfigure(1, weight=1)

        ai_switch = ctk.CTkSwitch(ai_row, text="启用", variable=self.ai_enabled_var)
        ai_switch.grid(row=0, column=0, padx=(0, 12))

        provider_menu = ctk.CTkOptionMenu(
            ai_row,
            values=["deepseek", "tongyi"],
            variable=self.ai_provider_var,
        )
        provider_menu.grid(row=0, column=1, sticky="ew")

        self.api_key_entry = ctk.CTkEntry(parent, placeholder_text="API Key（不保存，仅本次运行使用）", show="*")
        self.api_key_entry.grid(row=12, column=0, padx=14, pady=(0, 18), sticky="ew")

        self.start_button = ctk.CTkButton(parent, text="开始", height=38, command=self._on_start)
        self.start_button.grid(row=13, column=0, padx=14, pady=(4, 14), sticky="ew")

    def _choose_keywords_file(self) -> None:
        file_path = self.filedialog.askopenfilename(
            title="选择 keywords.txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if file_path:
            self.keywords_file_var.set(str(Path(file_path)))
            self._append_log(f"已选择关键词文件：{file_path}")

    def _set_depth(self, value: str) -> None:
        self.depth_var.set(int(value))

    def _on_start(self) -> None:
        negative_words = self.negative_entry.get().strip() if self.negative_entry else ""
        required_words = self.required_entry.get().strip() if self.required_entry else ""

        summary = build_start_summary(
            keywords_file=self.keywords_file_var.get().strip(),
            engines={"baidu": self.baidu_var.get(), "bing": self.bing_var.get()},
            depth=self.depth_var.get(),
            negative_words=negative_words,
            required_words=required_words,
            ai_enabled=self.ai_enabled_var.get(),
            ai_provider=self.ai_provider_var.get(),
        )
        self._append_log(summary)
        if self.run_handler is None:
            return

        options = self._build_run_options(negative_words, required_words)
        self._set_running(True)
        run_in_background(
            task=lambda: self.run_handler(options),
            on_success=self._on_run_success,
            on_error=self._on_run_error,
            schedule_ui_update=lambda callback: self.root.after(0, callback),
        )

    def _on_run_success(self, result: object) -> None:
        self._set_running(False)
        path_lines = []
        for label, path in getattr(result, "exported_paths", {}).items():
            path_lines.append(f"- {label}: {path}")
        paths_text = "\n".join(path_lines) if path_lines else "未生成文件"
        self._append_log(
            "\n".join(
                [
                    "运行完成",
                    f"核心词数量：{getattr(result, 'seed_count', 0)}",
                    f"长尾词数量：{getattr(result, 'keyword_count', 0)}",
                    "导出文件：",
                    paths_text,
                ]
            )
        )

    def _on_run_error(self, error: Exception) -> None:
        self._set_running(False)
        self._append_log(f"运行失败：{error}")

    def _set_running(self, is_running: bool) -> None:
        if self.start_button is None:
            return
        if is_running:
            self.start_button.configure(text="运行中...", state="disabled")
        else:
            self.start_button.configure(text="开始", state="normal")

    def _build_run_options(self, negative_words: str, required_words: str) -> RunOptions:
        api_key = self.api_key_entry.get().strip() if self.api_key_entry else ""
        return RunOptions(
            keywords_file=self.keywords_file_var.get().strip(),
            engines={"baidu": self.baidu_var.get(), "bing": self.bing_var.get()},
            depth=self.depth_var.get(),
            negative_words=parse_filter_words(negative_words),
            required_words=parse_filter_words(required_words),
            ai_enabled=self.ai_enabled_var.get(),
            ai_provider=self.ai_provider_var.get(),
            ai_api_key=api_key,
        )

    def _append_log(self, message: str) -> None:
        if self.log_box is None:
            return
        self.log_box.insert("end", f"{message}\n\n")
        self.log_box.see("end")

    def run(self) -> None:
        self.root.mainloop()


def main() -> None:
    app = SeoKeywordMinerApp()
    app.run()


if __name__ == "__main__":
    main()
