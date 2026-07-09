# SEO Keyword Miner Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Follow the workspace rule in `/Users/husir/Downloads/Codex/AGENTS.md`. Git is disabled unless the user explicitly asks for it, so do not commit during this project unless requested.

**Goal:** Build a Windows desktop GUI tool that expands seed SEO keywords into real long-tail keyword lists, optionally adds AI question-style variants, and exports local CSV files.

**Architecture:** Keep the GUI thin and put business logic in focused modules under `core/`. Each stage must be independently testable before moving to the next stage. Configuration and API keys must stay outside source code.

**Tech Stack:** Python 3, CustomTkinter, requests, csv, PyInstaller.

## Global Constraints

- Use Chinese for user-facing documentation.
- Do not hardcode API keys, passwords, tokens, or secrets.
- Prefer simple, stable, maintainable code.
- Do not promise anti-blocking or bypass behavior; only implement low concurrency, delays, retries, and logging.
- Stop after each major stage and report modified files, run method, test method, and risks.

---

## Stage 0: Project Skeleton

- [x] Create project directory under `Python 工具/seo-keyword-miner/`.
- [x] Create README, TODO, changelog, development document, dependency list, config examples, output/log directories, and original requirement backup.
- [x] Update workspace project index and Python tools list.

## Stage 1: GUI Skeleton

- [x] Create `gui.py`.
- [x] Add file selector for `keywords.txt`.
- [x] Add Baidu/Bing engine checkboxes.
- [x] Add depth selector.
- [x] Add negative and required keyword inputs.
- [x] Add optional AI controls.
- [x] Add start button and log output area.
- [x] Verify controls respond with test log messages through automated summary tests.

## Stage 2: Baidu Fetcher

- [x] Create `core/baidu_fetcher.py`.
- [x] Return normalized keyword lists from Baidu suggest source first.
- [x] Add request timeout and basic error handling.
- [x] Add isolated test script.

## Stage 3: Bing Fetcher

- [x] Create `core/bing_fetcher.py`.
- [x] Return normalized keyword lists from Bing suggest source first.
- [x] Add request timeout and basic error handling.
- [x] Add isolated test script.

## Stage 4: Miner

- [x] Create `core/miner.py`.
- [x] Support depth 1 and depth 2.
- [x] Apply per-seed keyword limit.
- [x] Apply negative and required keyword filters.
- [x] Preserve source engine metadata for detail export.

## Stage 5: Cleaner

- [x] Create `core/cleaner.py`.
- [x] Deduplicate exact keywords.
- [x] Remove empty, too-short, and obviously invalid values.
- [x] Load blacklist and stopword files.
- [x] Add focused tests with dirty input data.

## Stage 6: AI Expander

- [x] Create `core/ai_expander.py`.
- [x] Add provider abstraction for DeepSeek and Tongyi.
- [x] Keep AI disabled by default.
- [x] Make missing API key a clean skipped state, not a crash.

## Stage 7: Exporter

- [x] Create `core/exporter.py`.
- [x] Export wide CSV with one seed keyword per column.
- [x] Export optional detail CSV with source metadata.
- [x] Add deterministic tests for CSV layout.

## Stage 8: Integration

- [x] Create `main.py`.
- [x] Connect GUI to miner, cleaner, AI expander, and exporter.
- [x] Run a small 2-3 seed keyword end-to-end flow.

## Stage 9: Robustness

- [x] Add randomized delay range.
- [x] Add retry and skip-on-failure behavior.
- [x] Write failures to log files.
- [x] Verify simulated failures do not stop the whole run.

## Stage 10: Windows Packaging

- [x] Add PyInstaller packaging command or script.
- [x] Prefer portable folder package first.
- [ ] Verify on Windows before calling packaging complete.
