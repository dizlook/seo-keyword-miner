# SEO 挖词工具

Windows 桌面 GUI 小工具，用于批量把核心关键词扩展成真实长尾词，并可选用 AI 补充疑问式长尾词，最终导出本地 CSV 文件。

## 当前状态

- 阶段 0：项目骨架与开发文档已初始化。
- 阶段 1：GUI 界面骨架已完成。
- 阶段 2：百度建议词抓取模块已完成。
- 阶段 3：必应建议词抓取模块已完成。
- 阶段 4：深度递归挖掘和基础过滤已完成。
- 阶段 5：清洗模块已完成。
- 阶段 6：AI 补充长尾模块已完成。
- 阶段 7：CSV 输出模块已完成。
- 阶段 8：整合联调已完成。
- 阶段 9：异常处理和低并发保护已完成。
- 阶段 10：Windows 打包脚本和说明已完成。
- Windows exe 仍需在 Windows 机器上运行打包脚本生成并验收。
- 已修复点击“开始”后 GUI 窗口未响应的问题：挖词任务会在后台线程执行。
- 已限制深度 2 的递归展开量：默认每个核心词只取第一层结果中的前 5 个继续挖，避免少量关键词运行过久。

## 目标功能

1. 导入 `keywords.txt` 核心关键词。
2. 选择百度、必应作为挖词来源。
3. 支持深度 1 / 深度 2 递归挖词。
4. 支持否定词、必含词、停用词、黑名单过滤。
5. 可选接入 DeepSeek / 通义千问补充疑问式长尾词。
6. 导出 CSV 宽表：每个核心词一列。
7. 后期打包为 Windows 可双击运行程序。

## 目录说明

```text
seo-keyword-miner/
├── README.md
├── TODO.md
├── 更新日志.md
├── 开发文档.md
├── requirements.txt
├── config/
│   ├── settings.example.json
│   ├── blacklist.txt
│   └── stopwords.txt
├── core/
├── docs/
│   ├── 原始需求.md
│   └── superpowers/plans/
├── logs/
├── output/
└── tests/
```

## 运行方式

启动 GUI：

```bash
cd "/Users/husir/Downloads/Codex/Python 工具/seo-keyword-miner"
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python gui.py
```

如果提示“当前 Python 缺少 Tkinter 桌面组件”，说明当前 Python 环境不带桌面 GUI 组件，需要切换到带 Tkinter 的 Python 后再运行。Windows 官方 Python 通常自带 Tkinter。

也可以从主入口启动：

```bash
python main.py
```

Windows 后续计划：

```bat
cd seo-keyword-miner
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python gui.py
```

## 安全说明

- 不要把真实 API Key 写入源码。
- 不要把真实 API Key 保存到 `settings.example.json`。
- 后续如需保存真实配置，应使用本地 `settings.json`，并避免分享该文件。
- 批量挖词默认启用低并发延迟、失败重试和失败日志，不承诺规避平台风控。
- 点击“开始”后按钮会暂时禁用，任务完成或失败后自动恢复，避免重复启动多个任务。
- 深度 2 会放大请求数量，默认使用 `max_expansion_seeds_per_level = 5` 控制每层继续展开的关键词数量。

## Windows 打包

在 Windows 机器上运行：

```bat
packaging\build_windows.bat
```

打包产物位于：

```text
dist\seo-keyword-miner
```

详细说明见 [packaging/README.md](packaging/README.md)。

## 当前测试命令

```bash
cd "/Users/husir/Downloads/Codex/Python 工具/seo-keyword-miner"
python3 -m unittest discover -s tests -v
python3 -m py_compile main.py gui.py core/baidu_fetcher.py core/bing_fetcher.py core/miner.py core/cleaner.py core/ai_expander.py core/exporter.py tests/test_main.py tests/test_baidu_fetcher.py tests/test_bing_fetcher.py tests/test_gui.py tests/test_miner.py tests/test_cleaner.py tests/test_ai_expander.py tests/test_exporter.py
```
