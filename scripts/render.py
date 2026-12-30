#!/usr/bin/env python3
"""Render README.md, README.zh-CN.md, and static searchable docs/ site from data/*.json."""

from __future__ import annotations

import datetime as dt
import html
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from generate_analytics import generate_analytics_charts, _prepare_sankey_data  # noqa: E402
from generate_og import generate_og  # noqa: E402
from generate_trends import aggregate_daily_history, generate_trends, get_annotation_events  # noqa: E402
DATA_DIR = ROOT / "data"
DOCS_DIR = ROOT / "docs"
REPOS_JSON = DATA_DIR / "repos.json"
STATS_JSON = DATA_DIR / "stats.json"
HISTORY_JSON = DATA_DIR / "history.json"


def esc_md(text: str | None, max_len: int = 120) -> str:
    s = (text or "").replace("|", "\\|").replace("\r", " ").replace("\n", " ").strip()
    if len(s) > max_len:
        s = s[: max_len - 1].rstrip() + "…"
    return s or "—"


def fmt_int(n: int) -> str:
    return f"{int(n):,}"


def badge_label(ver: str, zh: bool = False) -> str:
    if zh:
        return {
            "confirmed_license": "`LICENSE` 已核验",
            "confirmed_subdir": "子目录 `LICENSE`",
            "confirmed_metadata": "元数据/徽章声明",
        }.get(ver, ver)
    return {
        "confirmed_license": "`LICENSE` verified",
        "confirmed_subdir": "Subdir `LICENSE`",
        "confirmed_metadata": "Metadata / badge",
    }.get(ver, ver)


def format_date(iso: str | None) -> str:
    if not iso:
        return "—"
    return iso[:10]


def render_table(rows: list[dict[str, Any]], zh: bool = False) -> str:
    if zh:
        header = "| # | 仓库 | ⭐ Stars | 版本 | 语言 | 核验状态 | 证据 | 简介 |\n| ---: | :--- | ---: | :--- | :--- | :--- | :--- | :--- |"
    else:
        header = "| # | Repository | ⭐ Stars | Ver | Language | Verification | Evidence | Description |\n| ---: | :--- | ---: | :--- | :--- | :--- | :--- | :--- |"
    lines = [header]
    for idx, r in enumerate(rows, 1):
        fn = r["full_name"]
        url = r["url"]
        ev_url = r["evidence_url"]
        ev_path = r.get("evidence_path") or "repo"
        desc = esc_md(r.get("description"), 110)
        lang = esc_md(r.get("language") or "Unknown", 24)
        ver_str = str(r.get("license_version") or ("1.1" if "1.1" in str(r.get("license_variant") or "") else "1.0"))
        ver_badge = f"`{ver_str}`"
        ver = badge_label(r["verification"], zh=zh)
        lines.append(
            f"| {idx} | [{fn}]({url}) | {fmt_int(r['stars'])} | {ver_badge} | {lang} | {ver} | [{ev_path}]({ev_url}) | {desc} |"
        )
    return "\n".join(lines)


def render_language_table(langs: list[dict[str, Any]], total: int, zh: bool = False) -> str:
    header = "| 语言 | 仓库数 | 占比 |\n| :--- | ---: | ---: |" if zh else "| Language | Repos | Share |\n| :--- | ---: | ---: |"
    lines = [header]
    for item in langs[:12]:
        count = int(item["count"])
        pct = (count / total * 100) if total else 0.0
        lines.append(f"| {item['language']} | {fmt_int(count)} | {pct:.1f}% |")
    return "\n".join(lines)


def render_daily_history_table(history: list[dict[str, Any]], zh: bool = False) -> str:
    days = aggregate_daily_history(history)
    if not days:
        return "_暂无按天历史数据。_" if zh else "_No daily snapshots yet._"
    if zh:
        header = (
            "| 日期 (UTC) | 已核验采纳数 | 日增 | 根目录 `LICENSE` | 累计 Stars | 源协议 Stars |\n"
            "| :--- | ---: | ---: | ---: | ---: | ---: |"
        )
    else:
        header = (
            "| Date (UTC) | Verified Adopters | Daily Delta | Root `LICENSE` | Combined Stars | Spec Stars |\n"
            "| :--- | ---: | ---: | ---: | ---: | ---: |"
        )
    lines = [header]
    for row in reversed(days[-30:]):
        delta = row.get("delta_adopters")
        delta_str = "—" if delta is None else (f"+{fmt_int(delta)}" if delta >= 0 else fmt_int(delta))
        lines.append(
            f"| {row['date']} | **{fmt_int(row.get('adopter_count') or 0)}** | {delta_str} | "
            f"{fmt_int(row.get('confirmed_license_count') or 0)} | {fmt_int(row.get('adopter_total_stars') or 0)} | "
            f"{fmt_int(row.get('spec_stars') or 0)} |"
        )
    return "\n".join(lines)


def render_readme_en(payload: dict[str, Any], history: list[dict[str, Any]] | None = None) -> str:
    stats = payload["stats"]
    repos = payload["repos"]
    adopters = [r for r in repos if r["category"] == "adopter"]
    ecosystem = [r for r in repos if r["category"] == "ecosystem"]
    top50 = adopters[:50]
    newest = sorted(
        [r for r in adopters if r["verification"] == "confirmed_license"],
        key=lambda r: (r.get("created_at") or "", r["stars"]),
        reverse=True,
    )[:20]

    gen = stats["generated_at"]
    gen_badge = gen[:10].replace("-", "--")
    adopter_count = stats["adopter_count"]
    lic_count = stats["confirmed_license_count"]
    subdir_count = stats["confirmed_subdir_count"]
    meta_count = stats["confirmed_metadata_count"]
    eco_count = stats["ecosystem_count"]
    spec_stars = stats["spec_stars"]
    total_stars = stats["adopter_total_stars"]
    v10_count = int(stats.get("v1_0_count") or (stats.get("versions") or {}).get("1.0") or 0)
    v11_count = int(stats.get("v1_1_count") or (stats.get("versions") or {}).get("1.1") or 0)

    return f"""# MITNC Radar — `MITNC-1.0` & `MITNC-1.1` Repository Index

**[English](README.md) · [简体中文](README.zh-CN.md) · [Live Searchable Index](https://flashclub.github.io/mitnc-radar/) · [JSON](data/repos.json) · [CSV](data/repos.csv)**

[![MITNC Adopters](https://img.shields.io/badge/MITNC_adopters-{adopter_count}-red.svg)](data/repos.json)
[![MITNC-1.1](https://img.shields.io/badge/MITNC--1.1-{v11_count}-orange.svg)](data/repos.json)
[![LICENSE Verified](https://img.shields.io/badge/LICENSE_verified-{lic_count}-brightgreen.svg)](data/repos.json)
[![Last Updated](https://img.shields.io/badge/updated-{gen_badge}-blue.svg)](data/stats.json)
[![Update Schedule](https://img.shields.io/badge/schedule-every_6h-8b5cf6.svg)](.github/workflows/update.yml)
[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](LICENSE)

![MITNC Radar Live Stats](docs/og.png)

Automatically discovered and **GraphQL-verified** directory of public GitHub repositories adopting the **[MITNC License Family (`MITNC-1.0` & `MITNC-1.1`)](https://github.com/the-shop/mitnc)** (`LicenseRef-MITNC-1.0` *MIT + NO CLAUDE* and `LicenseRef-MITNC-1.1` *MIT + No Capture*) — MIT-style permissive terms for everyone except Excluded Parties.

> **Methodology & Scope Note:** Other trackers count broader keyword/commit/file heuristics (including forks, mirrors, or badge-only commits). `MITNC Radar` focuses on **strictly verified active repositories** inspected directly via GraphQL across root `LICENSE*` files, subdirectory license files, and package metadata — excluding direct `the-shop/mitnc` forks and non-license mentions (wiki/news/code snippets). Because MITNC excludes specific parties/conduct, it is **source-available** (not OSI Open Source); GitHub displays it as `Other`.

---

## Snapshot ({gen})

| Metric | Value |
| :--- | ---: |
| Canonical spec [`the-shop/mitnc`](https://github.com/the-shop/mitnc) stars | **{fmt_int(spec_stars)}** |
| Verified adopting repositories (`adopter`) | **{fmt_int(adopter_count)}** |
| ↳ `MITNC-1.0` (MIT + NO CLAUDE) | **{fmt_int(v10_count)}** |
| ↳ `MITNC-1.1` (MIT + No Capture) | **{fmt_int(v11_count)}** |
| ↳ Root `LICENSE` strictly verified (`confirmed_license`) | **{fmt_int(lic_count)}** |
| ↳ Subdirectory / package `LICENSE` verified (`confirmed_subdir`) | **{fmt_int(subdir_count)}** |
| ↳ Metadata / README badge declared (`confirmed_metadata`) | **{fmt_int(meta_count)}** |
| Ecosystem & tracker repos (`ecosystem`) | **{fmt_int(eco_count)}** |
| Combined stars across verified adopters | **{fmt_int(total_stars)}** |
| Adopters citing `LicenseRef-MITNC-1.0/1.1` | **{fmt_int(stats['cites_spdx_ref_count'])}** |
| Unique candidates inspected this run | **{fmt_int(stats['candidate_count'])}** |

> Raw forks of `the-shop/mitnc` ({fmt_int(stats['spec_fork_count'])} filtered) are excluded from adopter totals so the directory reflects genuine projects, not license mirrors.

---

## License Migration Flow (Sankey)

![MITNC License Migration Sankey](docs/sankey-migration.png)

## Ecosystem Breakdown

![MITNC Ecosystem Breakdown](docs/analytics-breakdown.png)

## Daily Growth Trends

### Verified Adopters (`MITNC-1.0` + `MITNC-1.1`)

![MITNC Verified Adopters Trend](docs/trends-adopters.png)

> \\* **2026-12-28 jump (`+3,036`):** Dashed amber segment marks a collection scope expansion — adding **`MITNC-1.1`** (`+1,351`) and running a full sharded **Code Search backfill** — not an organic single-day surge.

### Canonical Spec Stars (`the-shop/mitnc`)

![Canonical Spec Stars Trend](docs/trends-spec.png)

{render_daily_history_table(history or [], zh=False)}

---

## Top 50 Verified `MITNC` Adopters (`1.0` & `1.1`, by Stars)

Browse and search all **{fmt_int(adopter_count)}** repositories in [`docs/index.html`](docs/index.html), [`data/repos.json`](data/repos.json), or [`data/repos.csv`](data/repos.csv).

{render_table(top50, zh=False)}

---

## Recently Created & Verified (`confirmed_license`)

{render_table(newest, zh=False)}

---

## Ecosystem, Trackers & License Builders

{render_table(ecosystem, zh=False)}

---

## Language Breakdown

{render_language_table(stats.get('top_languages') or [], adopter_count, zh=False)}

---

## How Discovery & Verification Works

1. **Multi-channel discovery ([`scripts/collect.py`](scripts/collect.py)):**
   - **Sharded GitHub Code Search** across `"MITNC-1.0" filename:LICENSE`, `"LicenseRef-MITNC-1.0" filename:LICENSE`, `"MIT + NO CLAUDE" filename:LICENSE`, `"NO CLAUDE EXCLUSION" filename:LICENSE`, plus `pyproject.toml`, `package.json`, `Cargo.toml`, `README`, and Shields.io badge queries. Dense byte-size buckets (`> 950` results) are recursively split to bypass GitHub's 1,000-result per-query ceiling.
   - **Repository Search** across `topic:mitnc`, `topic:mitnc-1-0`, `topic:mit-no-claude`, `topic:no-claude`, and keyword searches sorted by stars and recently updated.
   - **Carry-forward re-verification** of every previously cataloged repo.
2. **Strict GraphQL verification:** Every candidate is fetched in batched GraphQL queries (35 repos/request) and checked against its actual `LICENSE`, `LICENSE.md`, `LICENSE.txt`, `LICENSE-MITNC`, `pyproject.toml`, `package.json`, `Cargo.toml`, and `README.md`.
   - `confirmed_license`: Root license file contains both MITNC identifier/heading **and** Anthropic exclusion language.
   - `confirmed_subdir`: Verified `LICENSE*` file in a subdirectory path returned by Code Search.
   - `confirmed_metadata`: Explicit `LicenseRef-MITNC-1.0` / `MITNC-1.0` declaration in package metadata or official badge in `README.md`.
3. **Zero-hallucination filtering:** Pure mentions with no license or metadata declaration are dropped; direct forks of `the-shop/mitnc` are excluded from adopter counts.
4. **Scheduled updates ([`.github/workflows/update.yml`](.github/workflows/update.yml)):** Runs automatically **every 6 hours** via GitHub Actions (and on manual `workflow_dispatch`), using `MITNC_GH_TOKEN` Code Search + incremental metadata refresh (36h verification grace window) + incremental `LICENSE` migration history probing (`data/license_migrations.json`), regenerating `data/`, `README.md`, `README.zh-CN.md`, `docs/index.html`, `docs/zh/index.html`, `docs/og.png`, `docs/sankey-migration.png`, `docs/analytics-breakdown.png`, and trend charts.
   - *Tip for higher Code Search throughput in Actions:* Default `GITHUB_TOKEN` hits strict secondary rate limits (`HTTP 429`) on `/search/code`; scheduled `quick` runs fast-fail when `Retry-After > 60s` so jobs finish cleanly. Add a read-only personal access token as repository secret **`MITNC_GH_TOKEN`** for full sharded Code Search runs (`workflow_dispatch` with `mode=full`).

## Data Files

- [`data/repos.json`](data/repos.json) — Full structured catalog with evidence URLs, license variants, SPDX flag, copyright holders, topics, and timestamps
- [`data/repos.csv`](data/repos.csv) — Flat CSV export for spreadsheets / pandas / DuckDB
- [`data/stats.json`](data/stats.json) — Aggregate counts, language distribution, and variant breakdown
- [`data/history.json`](data/history.json) — Append-only time-series growth snapshots

## Local Usage

```bash
# Requires Python 3.10+ and an authenticated `gh` CLI (or MITNC_GH_TOKEN env var)
python3 scripts/collect.py --mode full
python3 scripts/render.py
python3 -m unittest discover -s tests -v
```

## License

This repository's original scripts, templates, and documentation are licensed under [`MITNC-1.0`](LICENSE) (`LicenseRef-MITNC-1.0`). Indexed repository metadata belongs to its respective authors and repositories on GitHub.
"""


def render_readme_zh(payload: dict[str, Any], history: list[dict[str, Any]] | None = None) -> str:
    stats = payload["stats"]
    repos = payload["repos"]
    adopters = [r for r in repos if r["category"] == "adopter"]
    ecosystem = [r for r in repos if r["category"] == "ecosystem"]
    top50 = adopters[:50]
    newest = sorted(
        [r for r in adopters if r["verification"] == "confirmed_license"],
        key=lambda r: (r.get("created_at") or "", r["stars"]),
        reverse=True,
    )[:20]

    gen = stats["generated_at"]
    gen_badge = gen[:10].replace("-", "--")
    adopter_count = stats["adopter_count"]
    lic_count = stats["confirmed_license_count"]
    subdir_count = stats["confirmed_subdir_count"]
    meta_count = stats["confirmed_metadata_count"]
    eco_count = stats["ecosystem_count"]
    spec_stars = stats["spec_stars"]
    total_stars = stats["adopter_total_stars"]
    v10_count = int(stats.get("v1_0_count") or (stats.get("versions") or {}).get("1.0") or 0)
    v11_count = int(stats.get("v1_1_count") or (stats.get("versions") or {}).get("1.1") or 0)

    return f"""# MITNC Radar — `MITNC-1.0` & `MITNC-1.1` 协议仓库追踪库

**[English](README.md) · [简体中文](README.zh-CN.md) · [在线检索页](https://flashclub.github.io/mitnc-radar/) · [JSON 数据](data/repos.json) · [CSV 导出](data/repos.csv)**

[![MITNC 采纳仓库](https://img.shields.io/badge/MITNC_仓库-{adopter_count}-red.svg)](data/repos.json)
[![MITNC-1.1](https://img.shields.io/badge/MITNC--1.1-{v11_count}-orange.svg)](data/repos.json)
[![LICENSE 核验](https://img.shields.io/badge/LICENSE_已核验-{lic_count}-brightgreen.svg)](data/repos.json)
[![更新时间](https://img.shields.io/badge/更新时间-{gen_badge}-blue.svg)](data/stats.json)
[![自动采集周期](https://img.shields.io/badge/自动采集-每6小时-8b5cf6.svg)](.github/workflows/update.yml)
[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](LICENSE)

![MITNC Radar Live Stats](docs/og.png)

自动搜集并经 **GitHub GraphQL 逐库核验** 的 **[MITNC 协议家族（`MITNC-1.0` & `MITNC-1.1`）](https://github.com/the-shop/mitnc)** 代码库目录，同时覆盖 **`MITNC-1.0`**（`LicenseRef-MITNC-1.0`，*MIT + NO CLAUDE*）与 **`MITNC-1.1`**（`LicenseRef-MITNC-1.1`，*MIT + No Capture*）。

> **统计口径与协议性质说明：** 不同追踪站口径差异较大（部分统计包含提交记录、衍生镜像或宽泛关键词匹配）。`MITNC Radar` 采用 **GraphQL 原文严格核验口径**（剔除 `the-shop/mitnc` 直接 Fork 与 wiki/新闻/源码提及）。由于排除了特定实体或特定行为，MITNC 属于 **源码可用（Source-Available）** 协议，而非传统 OSI 开源协议；GitHub 页面显示为 `Other`。

---

## 数据总览（{gen}）

| 指标 | 数值 |
| :--- | ---: |
| 协议源仓库 [`the-shop/mitnc`](https://github.com/the-shop/mitnc) Stars | **{fmt_int(spec_stars)}** |
| 已核验采纳仓库（`adopter`） | **{fmt_int(adopter_count)}** |
| ↳ `MITNC-1.0`（MIT + NO CLAUDE） | **{fmt_int(v10_count)}** |
| ↳ `MITNC-1.1`（MIT + No Capture） | **{fmt_int(v11_count)}** |
| ↳ 根目录 `LICENSE` 严格核验通过 | **{fmt_int(lic_count)}** |
| ↳ 子目录 / 子包 `LICENSE` 核验通过 | **{fmt_int(subdir_count)}** |
| ↳ `pyproject.toml` / `package.json` / `Cargo.toml` / README 徽章声明 | **{fmt_int(meta_count)}** |
| 生态工具与追踪仓库（`ecosystem`） | **{fmt_int(eco_count)}** |
| 已核验采纳仓库累计 Stars | **{fmt_int(total_stars)}** |
| 显式标注 `LicenseRef-MITNC-1.0/1.1` 的仓库数 | **{fmt_int(stats['cites_spdx_ref_count'])}** |
| 本轮检测的候选仓库总数 | **{fmt_int(stats['candidate_count'])}** |

> 已自动过滤 `the-shop/mitnc` 的直接 Fork（共 {fmt_int(stats['spec_fork_count'])} 个），避免把协议镜像误计入采纳项目。

---

## 许可证迁入流向（桑基图）

![MITNC 许可证迁入桑基图](docs/sankey-migration.png)

## 生态结构拆解

![MITNC 生态结构拆解](docs/analytics-breakdown.png)

## 每日增长趋势

### 已核验采纳仓库（`MITNC-1.0` + `MITNC-1.1`）

![MITNC 已核验采纳趋势](docs/trends-adopters.png)

> \\* **2026-12-28 跃升（`+3,036`）：** 黄色虚线段标注本次统计口径扩展——新增 **`MITNC-1.1`**（`+1,351`）并执行全量分片 **Code Search 历史回填**，并非单日自然暴增。

### 源协议仓库 Stars（`the-shop/mitnc`）

![the-shop/mitnc Stars 趋势](docs/trends-spec.png)

{render_daily_history_table(history or [], zh=True)}

---

## Stars 排行 Top 50（已核验采纳 `MITNC-1.0` & `MITNC-1.1`）

完整 **{fmt_int(adopter_count)}** 个仓库可在 [`docs/index.html`](docs/index.html)、[`data/repos.json`](data/repos.json) 或 [`data/repos.csv`](data/repos.csv) 中检索与下载。

{render_table(top50, zh=True)}

---

## 最新创建且根目录 `LICENSE` 已核验仓库

{render_table(newest, zh=True)}

---

## 生态工具、榜单与协议生成器

{render_table(ecosystem, zh=True)}

---

## 语言分布

{render_language_table(stats.get('top_languages') or [], adopter_count, zh=True)}

---

## 采集与核验机制

1. **多渠道分片发现（[`scripts/collect.py`](scripts/collect.py)）：**
   - **字节数分片 Code Search**：围绕 `"MITNC-1.0" filename:LICENSE`、`"LicenseRef-MITNC-1.0" filename:LICENSE`、`"MIT + NO CLAUDE" filename:LICENSE` 等查询按文件字节数递归拆分，突破 GitHub 单次搜索 1,000 条上限；同时检索 `pyproject.toml`、`package.json`、`Cargo.toml` 与 README 徽章。
   - **Repository Search**：覆盖 `topic:mitnc`、`topic:mitnc-1-0`、`topic:mit-no-claude`、`topic:no-claude` 与关键词搜索（按 Stars 与更新时间排序）。
   - **存量复核**：每次运行都会对历史仓库重新核验，避免漏收或误报。
2. **GraphQL 批量实证核验**：每次批量请求 35 个仓库，直接拉取 `LICENSE`、`LICENSE.md`、`LICENSE.txt`、`LICENSE-MITNC`、`pyproject.toml`、`package.json`、`Cargo.toml`、`README.md` 原文进行判定，并保存直达证据文件的链接。
3. **自动定时更新（[`.github/workflows/update.yml`](.github/workflows/update.yml)）：**
   - GitHub Actions **每 6 小时自动运行一次**，使用 `MITNC_GH_TOKEN` + 增量元数据刷新（36 小时免重复拉取大文件）+ 增量迁入协议历史探测（`data/license_migrations.json`），自动更新 `data/`、`README.md`、`README.zh-CN.md`、`docs/index.html`、`docs/zh/index.html`、`docs/og.png`、`docs/sankey-migration.png`、`docs/analytics-breakdown.png` 与趋势图。
   - *提升 Actions 搜索吞吐提示：* GitHub 默认的 `GITHUB_TOKEN` 在 `/search/code` 上会触发较严格的二级限流（`HTTP 429`）；定时 `quick` 任务会在 `Retry-After > 60s` 时快速跳过以防超时。如需全量分片 Code Search，可在仓库 Secrets 添加只读 PAT **`MITNC_GH_TOKEN`** 并手动触发 `mode=full`。

## 本地运行

```bash
python3 scripts/collect.py --mode full
python3 scripts/render.py
python3 -m unittest discover -s tests -v
```

## 许可说明

本仓库的脚本、页面与原创说明采用 [`MITNC-1.0`](LICENSE)（`LicenseRef-MITNC-1.0`）。所收录的第三方仓库元数据版权归其各自作者与项目所有。
"""


def build_sparkline_svg(history: list[dict[str, Any]]) -> str:
    if len(history) < 2:
        return ""
    pts = [int(h.get("adopter_count") or 0) for h in history]
    lo, hi = min(pts), max(pts)
    span = max(hi - lo, 1)
    w, h = 240, 44
    coords = []
    for i, val in enumerate(pts):
        x = (i / (len(pts) - 1)) * (w - 8) + 4
        y = h - 6 - ((val - lo) / span) * (h - 12)
        coords.append(f"{x:.1f},{y:.1f}")
    poly = " ".join(coords)
    return (
        f'<svg viewBox="0 0 {w} {h}" style="width:100%;max-width:{w}px;height:{h}px" class="spark" aria-label="Adoption trend">'
        f'<polyline fill="none" stroke="#ff5c5c" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" points="{poly}" />'
        f"</svg>"
    )


def render_html(payload: dict[str, Any], history: list[dict[str, Any]], *, is_zh: bool = False) -> str:
    stats = payload["stats"]
    repos = [r for r in payload["repos"] if r["category"] != "spec_fork"]
    # Slim payload for fast client rendering
    slim_repos = [
        {
            "n": r["full_name"],
            "u": r["url"],
            "d": r.get("description") or "",
            "s": r["stars"],
            "f": r["forks"],
            "l": r.get("language") or "Unknown",
            "lc": r.get("language_color") or "#6e7681",
            "t": (r.get("topics") or [])[:6],
            "v": r["verification"],
            "lv": str(r.get("license_version") or ("1.1" if "1.1" in str(r.get("license_variant") or "") else "1.0")),
            "c": r["category"],
            "var": r.get("license_variant") or "",
            "spdx": bool(r.get("cites_spdx_ref")),
            "ep": r.get("evidence_path") or "",
            "eu": r["evidence_url"],
            "ca": (r.get("created_at") or "")[:10],
            "pa": (r.get("pushed_at") or "")[:10],
            "fa": (r.get("first_seen_at") or "")[:10],
            "ar": bool(r.get("is_archived")),
        }
        for r in repos
    ]
    lang_options = [item["language"] for item in (stats.get("top_languages") or [])]
    embedded_json = json.dumps(slim_repos, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    daily_days = aggregate_daily_history(history)
    slim_days = [
        {
            "d": str(r.get("date") or ""),
            "a": int(r.get("adopter_count") or 0),
            "l": int(r.get("confirmed_license_count") or 0),
            "s": int(r.get("spec_stars") or 0),
            "ts": int(r.get("adopter_total_stars") or 0),
            "v10": r.get("v1_0_count"),
            "v11": r.get("v1_1_count"),
            "da": r.get("delta_adopters"),
            "dl": r.get("delta_confirmed_license"),
            "ds": r.get("delta_spec_stars"),
            "ev": (get_annotation_events().get(str(r.get("date") or "")) or {}).get("detail"),
            "evs": (get_annotation_events().get(str(r.get("date") or "")) or {}).get("short"),
        }
        for r in daily_days
    ]
    embedded_days_json = json.dumps(slim_days, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    left_sk, right_sk, flows_sk = _prepare_sankey_data(stats)
    sankey_json = json.dumps(
        {"left": [{"n": k, "v": v} for k, v in left_sk], "right": [{"n": k, "v": v} for k, v in right_sk], "flows": flows_sk},
        ensure_ascii=False,
        separators=(",", ":"),
    ).replace("</", "<\\/")
    cohort_json = json.dumps(
        {
            "owners": int(stats.get("unique_owners_count") or 0),
            "pre": int(stats.get("pre_existing_repos_count") or 0),
            "new": int(stats.get("new_repos_count") or 0),
            "v10": int(stats.get("v1_0_count") or 0),
            "v11": int(stats.get("v1_1_count") or 0),
            "v10to11": int(stats.get("migrated_v10_to_v11_count") or 0),
            "probed": int(stats.get("migration_probed_count") or 0),
            "langs": (stats.get("top_languages") or [])[:8],
            "created": sorted((stats.get("top_created_days") or {}).items(), key=lambda kv: kv[0])[-12:],
        },
        ensure_ascii=False,
        separators=(",", ":"),
    ).replace("</", "<\\/")
    spark_svg = build_sparkline_svg(history)
    gen = html.escape(stats["generated_at"])
    gen_display = html.escape(stats["generated_at"].replace("T", " ").replace("Z", " UTC"))
    og_ver = re.sub(r"[^0-9]", "", stats["generated_at"])[:12] or "1"
    adopter_fmt = fmt_int(stats["adopter_count"])
    lic_fmt = fmt_int(stats["confirmed_license_count"])
    stars_fmt = fmt_int(stats["adopter_total_stars"])
    v10_fmt = fmt_int(int(stats.get("v1_0_count") or (stats.get("versions") or {}).get("1.0") or 0))
    v11_fmt = fmt_int(int(stats.get("v1_1_count") or (stats.get("versions") or {}).get("1.1") or 0))
    og_title = html.escape(f"MITNC Radar — {adopter_fmt} Verified MITNC (1.0 & 1.1) Repos")
    og_desc = html.escape(
        f"{adopter_fmt} verified GitHub repositories adopting MITNC-1.0 ({v10_fmt}) and MITNC-1.1 ({v11_fmt}); "
        f"{lic_fmt} root LICENSE verified, {stars_fmt} combined stars. "
        f"Auto-updated every 12 hours."
    )
    og_url = f"https://flashclub.github.io/mitnc-radar/og.png?v={og_ver}"
    html_lang = "zh-CN" if is_zh else "en"
    canon_url = "https://flashclub.github.io/mitnc-radar/zh/" if is_zh else "https://flashclub.github.io/mitnc-radar/"
    asset_prefix = "../" if is_zh else "./"
    lang_switch_href = "../" if is_zh else "./zh/"
    lang_switch_label = "English" if is_zh else "中文"
    if is_zh:
        og_title = html.escape(f"MITNC Radar — {adopter_fmt} 个已核验 MITNC (1.0 & 1.1) 仓库")
        og_desc = html.escape(
            f"GraphQL 逐库核验 {adopter_fmt} 个采用 MITNC 协议的 GitHub 仓库（v1.0: {v10_fmt}，v1.1: {v11_fmt}；"
            f"根目录 LICENSE 核验 {lic_fmt} 个，累计 Stars {stars_fmt}）。每 6 小时自动更新。"
        )

    return f"""<!doctype html>
<html lang="{html_lang}">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{og_title}</title>
  <meta name="description" content="{og_desc}" />
  <link rel="canonical" href="{canon_url}" />
  <link rel="alternate" hreflang="en" href="https://flashclub.github.io/mitnc-radar/" />
  <link rel="alternate" hreflang="zh-CN" href="https://flashclub.github.io/mitnc-radar/zh/" />
  <link rel="alternate" hreflang="x-default" href="https://flashclub.github.io/mitnc-radar/" />
  <!-- Open Graph (auto-updated every 12 hours) -->
  <meta property="og:type" content="website" />
  <meta property="og:site_name" content="MITNC Radar" />
  <meta property="og:title" content="{og_title}" />
  <meta property="og:description" content="{og_desc}" />
  <meta property="og:url" content="https://flashclub.github.io/mitnc-radar/" />
  <meta property="og:image" content="{og_url}" />
  <meta property="og:image:secure_url" content="{og_url}" />
  <meta property="og:image:type" content="image/png" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta property="og:image:alt" content="{og_title}" />
  <!-- Twitter / X Card -->
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{og_title}" />
  <meta name="twitter:description" content="{og_desc}" />
  <meta name="twitter:image" content="{og_url}" />
  <meta name="theme-color" content="#ff5c5c" />
  <style>
    :root {{
      --bg: #0b0d12;
      --bg-elev: #12161f;
      --bg-elev-2: #181d29;
      --border: #252b3b;
      --text: #eef1f7;
      --muted: #98a2b8;
      --accent: #ff5c5c;
      --accent-soft: rgba(255, 92, 92, 0.14);
      --green: #3ddc97;
      --green-soft: rgba(61, 220, 151, 0.13);
      --amber: #fbbf24;
      --amber-soft: rgba(251, 191, 36, 0.14);
      --blue: #60a5fa;
      --blue-soft: rgba(96, 165, 250, 0.14);
      --radius: 14px;
      --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    }}
    * {{ box-sizing: border-box; }}
    html, body {{ margin: 0; padding: 0; background: var(--bg); color: var(--text); font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, Roboto, Helvetica, Arial, sans-serif; line-height: 1.5; }}
    a {{ color: #93c5fd; text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    .wrap {{ max-width: 1220px; margin: 0 auto; padding: 32px 20px 64px; }}
    .hero {{ display: grid; grid-template-columns: minmax(0, 1.5fr) minmax(260px, 0.85fr); align-items: center; gap: 24px; padding: 12px 0 28px; border-bottom: 1px solid var(--border); }}
    @media (max-width: 860px) {{ .hero {{ grid-template-columns: 1fr; }} }}
    .hero-main {{ display: flex; flex-direction: column; align-items: flex-start; gap: 14px; }}
    .hero-counter-card {{
      position: relative;
      overflow: hidden;
      background: radial-gradient(circle at top right, rgba(255, 92, 92, 0.22), transparent 58%), linear-gradient(160deg, #161a26 0%, #0f131c 100%);
      border: 1px solid rgba(255, 92, 92, 0.38);
      border-radius: 20px;
      padding: 26px 28px;
      box-shadow: 0 20px 60px rgba(0, 0, 0, 0.45), inset 0 1px 0 rgba(255, 255, 255, 0.06);
    }}
    .hero-counter-label {{ font-size: 13px; color: #fca5a5; font-weight: 600; letter-spacing: 0.03em; display: flex; align-items: center; gap: 8px; }}
    .hero-counter-num {{
      margin: 8px 0 6px;
      font-size: clamp(60px, 8.5vw, 108px);
      font-weight: 800;
      line-height: 0.95;
      letter-spacing: -0.045em;
      font-variant-numeric: tabular-nums;
      background: linear-gradient(135deg, #ffffff 0%, #ffd2d2 55%, #ff5c5c 100%);
      -webkit-background-clip: text;
      background-clip: text;
      color: transparent;
    }}
    .hero-counter-sub {{ font-size: 13px; color: var(--muted); display: flex; flex-wrap: wrap; gap: 8px 14px; margin-top: 10px; }}
    .hero-counter-sub strong {{ color: var(--text); font-family: var(--mono); font-variant-numeric: tabular-nums; }}
    .eyebrow {{ display: inline-flex; align-items: center; gap: 8px; padding: 4px 10px; border-radius: 999px; background: var(--accent-soft); color: var(--accent); font-size: 12px; font-weight: 600; font-family: var(--mono); letter-spacing: 0.02em; }}
    .dot {{ width: 7px; height: 7px; border-radius: 50%; background: var(--accent); box-shadow: 0 0 10px var(--accent); }}
    h1 {{ margin: 0; font-size: clamp(32px, 4.2vw, 46px); letter-spacing: -0.025em; line-height: 1.08; }}
    .subtitle {{ margin: 0; color: var(--muted); max-width: 680px; font-size: 15px; }}
    .actions {{ display: flex; flex-wrap: nowrap; gap: 8px; overflow-x: auto; max-width: 100%; }}
    .btn {{ display: inline-flex; align-items: center; gap: 6px; padding: 7px 12px; border-radius: 10px; border: 1px solid var(--border); background: var(--bg-elev); color: var(--text); font-size: 12.5px; font-weight: 600; cursor: pointer; white-space: nowrap; }}
    .btn:hover {{ background: var(--bg-elev-2); text-decoration: none; }}
    .btn-primary {{ background: var(--accent); border-color: var(--accent); color: #fff; }}
    .btn-primary:hover {{ filter: brightness(1.08); background: var(--accent); }}
    .stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap: 12px; margin: 24px 0; }}
    .card {{ background: var(--bg-elev); border: 1px solid var(--border); border-radius: var(--radius); padding: 16px 18px; }}
    .stat-label {{ font-size: 12px; color: var(--muted); margin-bottom: 6px; }}
    .stat-val {{ font-size: 26px; font-weight: 700; font-variant-numeric: tabular-nums; letter-spacing: -0.02em; }}
    .stat-sub {{ font-size: 11px; color: var(--muted); margin-top: 4px; font-family: var(--mono); }}
    .controls {{ display: grid; grid-template-columns: minmax(210px, 1.8fr) repeat(5, minmax(0, 1fr)); gap: 8px; margin: 20px 0 14px; }}
    @media (max-width: 980px) {{ .controls {{ grid-template-columns: repeat(3, 1fr); }} .controls input {{ grid-column: 1 / -1; }} }}
    @media (max-width: 600px) {{ .controls {{ grid-template-columns: 1fr 1fr; }} }}
    input, select {{ width: 100%; min-width: 0; padding: 9px 10px; border-radius: 10px; border: 1px solid var(--border); background: var(--bg-elev); color: var(--text); font-size: 13px; outline: none; }}
    input:focus, select:focus {{ border-color: var(--accent); }}
    .meta-bar {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 12px; font-size: 13px; color: var(--muted); }}
    .table-wrap {{ background: var(--bg-elev); border: 1px solid var(--border); border-radius: var(--radius); overflow-x: auto; }}
    table {{ width: 100%; border-collapse: collapse; min-width: 840px; }}
    th, td {{ padding: 12px 14px; text-align: left; border-bottom: 1px solid var(--border); vertical-align: top; }}
    th {{ font-size: 12px; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted); background: #10141d; position: sticky; top: 0; }}
    tbody tr:hover {{ background: rgba(255, 255, 255, 0.025); }}
    .repo-name {{ font-weight: 600; font-family: var(--mono); font-size: 13px; }}
    .repo-desc {{ font-size: 13px; color: var(--muted); margin-top: 4px; max-width: 520px; }}
    .topics {{ display: flex; flex-wrap: wrap; gap: 4px; margin-top: 6px; }}
    .topic {{ font-size: 11px; padding: 1px 7px; border-radius: 999px; background: var(--bg-elev-2); color: #b5bfd4; border: 1px solid var(--border); }}
    .pill {{ display: inline-flex; align-items: center; gap: 5px; font-size: 11px; font-weight: 600; padding: 3px 8px; border-radius: 999px; white-space: nowrap; font-family: var(--mono); }}
    .pill-lic {{ background: var(--green-soft); color: var(--green); }}
    .pill-sub {{ background: var(--blue-soft); color: var(--blue); }}
    .pill-meta {{ background: var(--amber-soft); color: var(--amber); }}
    .pill-spec {{ background: var(--accent-soft); color: var(--accent); }}
    .pill-v11 {{ background: rgba(251, 146, 60, 0.16); color: #fb923c; margin-left: 6px; }}
    .pill-v10 {{ background: rgba(148, 163, 184, 0.14); color: #cbd5e1; margin-left: 6px; }}
    .lang-cell {{ white-space: nowrap; }}
    .lang-dot {{ display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 6px; vertical-align: middle; }}
    .num {{ text-align: right; font-variant-numeric: tabular-nums; font-family: var(--mono); font-size: 13px; }}
    .pager {{ display: flex; justify-content: center; align-items: center; gap: 12px; margin-top: 18px; }}
    .footer {{ margin-top: 32px; padding-top: 18px; border-top: 1px solid var(--border); font-size: 12px; color: var(--muted); display: flex; flex-wrap: wrap; justify-content: space-between; gap: 12px; }}
    .spark {{ margin-top: 6px; display: block; }}
    .charts-section {{ display: flex; flex-direction: column; gap: 16px; margin: 22px 0 26px; }}
    .chart-card {{ background: var(--bg-elev); border: 1px solid var(--border); border-radius: 16px; padding: 18px 20px 16px; position: relative; }}
    .chart-head {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-start; gap: 12px; margin-bottom: 10px; }}
    .chart-kicker {{ font-size: 11px; color: var(--muted); font-family: var(--mono); letter-spacing: 0.04em; text-transform: uppercase; }}
    .chart-title-row {{ display: flex; align-items: center; gap: 10px; margin-top: 2px; flex-wrap: wrap; }}
    .chart-headline {{ font-size: 26px; font-weight: 800; font-variant-numeric: tabular-nums; letter-spacing: -0.02em; }}
    .chart-delta {{ font-size: 11px; font-family: var(--mono); font-weight: 600; padding: 2px 9px; border-radius: 999px; background: var(--green-soft); color: var(--green); border: 1px solid rgba(61, 220, 151, 0.35); }}
    .chart-legend {{ display: flex; flex-wrap: wrap; gap: 14px; font-size: 12px; color: var(--muted); align-items: center; }}
    .chart-legend span {{ display: inline-flex; align-items: center; gap: 6px; }}
    .chart-legend i {{ display: inline-block; width: 9px; height: 9px; border-radius: 50%; }}
    .chart-stage {{ position: relative; width: 100%; height: 270px; }}
    .chart-stage svg {{ width: 100%; height: 100%; display: block; overflow: visible; touch-action: pan-y; }}
    .chart-tooltip {{
      position: absolute;
      top: 10px;
      left: 0;
      pointer-events: none;
      opacity: 0;
      transition: opacity 0.12s ease;
      background: rgba(12, 16, 24, 0.96);
      border: 1px solid #3c4661;
      border-radius: 12px;
      padding: 10px 12px;
      min-width: 196px;
      max-width: 270px;
      box-shadow: 0 12px 32px rgba(0, 0, 0, 0.55);
      z-index: 10;
      font-size: 12px;
    }}
    .chart-tooltip.show {{ opacity: 1; }}
    .tt-date {{ font-family: var(--mono); font-weight: 700; color: var(--text); margin-bottom: 6px; display: flex; justify-content: space-between; gap: 8px; }}
    .tt-row {{ display: flex; justify-content: space-between; align-items: center; gap: 12px; margin-top: 4px; font-variant-numeric: tabular-nums; }}
    .tt-lbl {{ color: var(--muted); display: inline-flex; align-items: center; gap: 6px; }}
    .tt-lbl i {{ display: inline-block; width: 8px; height: 8px; border-radius: 50%; }}
    .tt-val {{ font-family: var(--mono); font-weight: 700; color: var(--text); }}
    .tt-event {{ margin-top: 7px; padding-top: 7px; border-top: 1px solid rgba(251, 191, 36, 0.3); color: #fde68a; font-size: 11px; line-height: 1.4; }}
    .chart-note {{ margin-top: 8px; font-size: 11.5px; color: var(--muted); font-family: var(--mono); display: flex; flex-wrap: wrap; justify-content: space-between; gap: 6px 14px; }}
    .chart-note strong {{ color: #fbbf24; font-weight: 600; }}
    .grid-2 {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }}
    @media (max-width: 860px) {{ .grid-2 {{ grid-template-columns: 1fr; }} }}
    .sankey-stage {{ position: relative; width: 100%; height: 370px; overflow: hidden; }}
    .sankey-stage svg {{ width: 100%; height: 100%; display: block; }}
    .sankey-path {{ transition: fill-opacity 0.14s ease; cursor: pointer; }}
    .sankey-path:hover {{ fill-opacity: 0.85 !important; }}
    .mini-bar-row {{ display: grid; grid-template-columns: 110px 1fr 56px; align-items: center; gap: 10px; margin-top: 10px; font-size: 12.5px; }}
    .mini-bar-track {{ height: 9px; border-radius: 999px; background: #1e2536; overflow: hidden; }}
    .mini-bar-fill {{ height: 100%; border-radius: 999px; }}
    .split-bar {{ display: flex; height: 22px; border-radius: 999px; overflow: hidden; background: #1e2536; margin: 12px 0; gap: 2px; }}
    .split-seg {{ height: 100%; transition: width 0.25s ease; }}
    .split-meta {{ display: flex; flex-wrap: wrap; gap: 8px 16px; font-size: 12.5px; color: var(--muted); }}
    .split-meta strong {{ color: var(--text); font-family: var(--mono); }}
    .hist-bars {{ display: grid; grid-auto-flow: column; grid-auto-columns: 1fr; align-items: end; gap: 6px; height: 180px; padding-top: 24px; }}
    .hist-col {{ display: flex; flex-direction: column; align-items: center; justify-content: flex-end; height: 100%; gap: 4px; }}
    .hist-val {{ font-size: 10px; font-family: var(--mono); color: var(--muted); }}
    .hist-bar {{ width: 100%; max-width: 34px; border-radius: 5px 5px 2px 2px; background: linear-gradient(180deg, #3ddc97, #1ea36e); min-height: 4px; transition: filter 0.12s; }}
    .hist-bar:hover {{ filter: brightness(1.2); }}
    .hist-lbl {{ font-size: 10px; font-family: var(--mono); color: #7d8aa4; }}
  </style>
</head>
<body>
  <div class="wrap">
    <header class="hero">
      <div class="hero-main">
        <div class="eyebrow"><span class="dot"></span> MITNC 1.0 + 1.1 · Source-Available Tracker · Updated every 6h</div>
        <h1>MITNC Radar</h1>
        <p class="subtitle">
          Auto-discovered, GraphQL-verified directory of GitHub repositories adopting <strong>MITNC-1.0</strong> (<em>MIT + NO CLAUDE</em>) and <strong>MITNC-1.1</strong> (<em>MIT + No Capture</em>). Real git-history migration audits, zero fork inflation.
        </p>
        <div class="actions">
          <a class="btn btn-primary" href="https://github.com/the-shop/mitnc" target="_blank" rel="noopener">Canonical Spec</a>
          <a class="btn" href="https://raw.githubusercontent.com/flashclub/mitnc-radar/main/data/repos.json" target="_blank" rel="noopener">Download JSON</a>
          <a class="btn" href="https://raw.githubusercontent.com/flashclub/mitnc-radar/main/data/repos.csv" target="_blank" rel="noopener">Download CSV</a>
          <a class="btn" href="{asset_prefix}og.png" target="_blank" rel="noopener">Live OG Card</a>
          <a class="btn" href="{asset_prefix}sankey-migration.png" target="_blank" rel="noopener">Sankey PNG</a>
          <a class="btn" href="https://github.com/flashclub/mitnc-radar" target="_blank" rel="noopener">GitHub Repo</a>
          <a class="btn" href="{lang_switch_href}" style="border-color:rgba(255,92,92,0.5);color:#fca5a5;">{lang_switch_label}</a>
        </div>
      </div>
      <div class="hero-counter-card" aria-label="Total verified MITNC repositories">
        <div class="hero-counter-label"><span class="dot"></span> Verified MITNC Repositories (1.0 + 1.1)</div>
        <div class="hero-counter-num" id="hero-total" data-target="{int(stats['adopter_count'])}">{adopter_fmt}</div>
        <div class="hero-counter-sub">
          <span>v1.0: <strong>{v10_fmt}</strong></span>
          <span>v1.1: <strong style="color:#fb923c">{v11_fmt}</strong></span>
          <span>Root <code>LICENSE</code>: <strong style="color:var(--green)">{lic_fmt}</strong></span>
          <span>Stars: <strong>{stars_fmt}</strong></span>
        </div>
      </div>
    </header>

    <section class="stats">
      <div class="card">
        <div class="stat-label">Verified Adopters</div>
        <div class="stat-val">{adopter_fmt}</div>
        <div class="stat-sub">Combined stars: {stars_fmt}</div>
      </div>
      <div class="card">
        <div class="stat-label">Root LICENSE Verified</div>
        <div class="stat-val" style="color:var(--green)">{lic_fmt}</div>
        <div class="stat-sub">Subdir: {fmt_int(stats['confirmed_subdir_count'])} · Badge: {fmt_int(stats['confirmed_metadata_count'])}</div>
      </div>
      <div class="card">
        <div class="stat-label">the-shop/mitnc Stars</div>
        <div class="stat-val" style="color:var(--accent)">{fmt_int(stats['spec_stars'])}</div>
        <div class="stat-sub">Spec forks filtered: {fmt_int(stats['spec_fork_count'])}</div>
      </div>
      <div class="card">
        <div class="stat-label">Ecosystem &amp; Trackers</div>
        <div class="stat-val">{fmt_int(stats['ecosystem_count'])}</div>
        <div class="stat-sub">SPDX tagged: {fmt_int(stats['cites_spdx_ref_count'])}</div>
      </div>
      <div class="card">
        <div class="stat-label">Last Verified (UTC)</div>
        <div class="stat-val" style="font-size:17px; margin-top:4px;">{gen_display}</div>
        {spark_svg}
      </div>
    </section>

    <section class="charts-section" aria-label="Analytics and growth trends">
      <div class="chart-card">
        <div class="chart-head">
          <div>
            <div class="chart-kicker">License Migration Flow · Real Git History Audit (Sankey)</div>
            <div class="chart-title-row">
              <span class="chart-headline" id="sankey-headline">Previous OSS → MITNC</span>
              <span class="chart-delta" id="sankey-badge">Hover any ribbon</span>
            </div>
          </div>
          <div class="chart-legend">
            <span><i style="background:#60a5fa"></i>MIT</span>
            <span><i style="background:#fb923c"></i>Apache-2.0</span>
            <span><i style="background:#34d399"></i>GPL-3.0</span>
            <span><i style="background:#ff5c5c"></i>MITNC-1.0</span>
            <span><i style="background:#f59e0b"></i>MITNC-1.1</span>
          </div>
        </div>
        <div class="sankey-stage" id="chart-sankey-wrap">
          <div class="chart-tooltip" id="tt-sankey"></div>
        </div>
        <div class="chart-note">
          <span id="sankey-note">Probed directly from pre-MITNC root LICENSE commits via GitHub GraphQL.</span>
          <a href="{asset_prefix}sankey-migration.png" target="_blank" rel="noopener">Download PNG</a>
        </div>
      </div>

      <div class="grid-2">
        <div class="chart-card">
          <div class="chart-kicker">Migrated vs New Repositories</div>
          <div class="chart-title-row">
            <span class="chart-headline" id="cohort-owners">{fmt_int(int(stats.get('unique_owners_count') or 0))} owners</span>
          </div>
          <div class="split-bar" id="cohort-bar"></div>
          <div class="split-meta" id="cohort-meta"></div>
        </div>
        <div class="chart-card">
          <div class="chart-kicker">Version Split (MITNC-1.0 vs 1.1)</div>
          <div class="chart-title-row">
            <span class="chart-headline" style="color:#fb923c" id="ver-pct">—</span>
          </div>
          <div class="split-bar" id="ver-bar"></div>
          <div class="split-meta" id="ver-meta"></div>
        </div>
      </div>

      <div class="grid-2">
        <div class="chart-card">
          <div class="chart-kicker">Top Languages</div>
          <div id="lang-bars"></div>
        </div>
        <div class="chart-card">
          <div class="chart-kicker">New Repos by Creation Date (UTC)</div>
          <div class="hist-bars" id="created-hist"></div>
        </div>
      </div>

      <div class="chart-card">
        <div class="chart-head">
          <div>
            <div class="chart-kicker">Verified Adopters · Daily Snapshot (UTC)</div>
            <div class="chart-title-row">
              <span class="chart-headline" id="adopters-headline">{adopter_fmt}</span>
              <span class="chart-delta" id="adopters-delta">Hover to inspect</span>
            </div>
          </div>
          <div class="chart-legend">
            <span><i style="background:#ff5c5c"></i>Total Verified</span>
            <span><i style="background:#3ddc97"></i>Root LICENSE</span>
            <span style="color:#fbbf24"><i style="background:#fbbf24"></i>Scope jump</span>
          </div>
        </div>
        <div class="chart-stage" id="chart-adopters-wrap">
          <div class="chart-tooltip" id="tt-adopters"></div>
        </div>
        <div class="chart-note">
          <span><strong>*2026-12-28 dashed jump:</strong> added MITNC-1.1 (+1,351) &amp; sharded Code Search backfill (not a single-day organic surge).</span>
          <span>Hover chart for exact daily breakdown</span>
        </div>
      </div>

      <div class="chart-card">
        <div class="chart-head">
          <div>
            <div class="chart-kicker">Canonical Spec Stars · the-shop/mitnc (UTC)</div>
            <div class="chart-title-row">
              <span class="chart-headline" id="spec-headline">{fmt_int(stats['spec_stars'])}</span>
              <span class="chart-delta" id="spec-delta">Hover to inspect</span>
            </div>
          </div>
          <div class="chart-legend">
            <span><i style="background:#fbbf24"></i>Spec Stars</span>
          </div>
        </div>
        <div class="chart-stage" id="chart-spec-wrap">
          <div class="chart-tooltip" id="tt-spec"></div>
        </div>
        <div class="chart-note">
          <span>Tracks community momentum on the upstream specification repository.</span>
          <a href="{asset_prefix}trends-adopters.png" target="_blank" rel="noopener">PNG: Adopters</a>
          <a href="{asset_prefix}trends-spec.png" target="_blank" rel="noopener">PNG: Spec Stars</a>
        </div>
      </div>
    </section>

    <section class="controls">
      <input id="q" type="search" placeholder="Search repos, descriptions, topics, languages…" />
      <select id="cat">
        <option value="adopter">Adopters only</option>
        <option value="all">All categories</option>
        <option value="ecosystem">Ecosystem</option>
        <option value="spec">Canonical spec</option>
      </select>
      <select id="lv">
        <option value="all">All versions</option>
        <option value="1.1">MITNC-1.1</option>
        <option value="1.0">MITNC-1.0</option>
      </select>
      <select id="ver">
        <option value="all">All checks</option>
        <option value="confirmed_license">Root LICENSE</option>
        <option value="confirmed_subdir">Subdir LICENSE</option>
        <option value="confirmed_metadata">Metadata / badge</option>
      </select>
      <select id="lang">
        <option value="all">All languages</option>
        {"".join(f'<option value="{html.escape(l)}">{html.escape(l)}</option>' for l in lang_options)}
      </select>
      <select id="sort">
        <option value="stars">Sort: Stars</option>
        <option value="created">Sort: Created</option>
        <option value="pushed">Sort: Updated</option>
        <option value="first_seen">Sort: Indexed</option>
      </select>
    </section>

    <div class="meta-bar">
      <div id="count-label">Loading…</div>
      <div>Note: Because it excludes specific parties/conduct, MITNC is source-available (not OSI Open Source).</div>
    </div>

    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th style="width:48px;">#</th>
            <th>Repository / Description</th>
            <th style="width:140px;">Language</th>
            <th style="width:96px; text-align:right;">Stars</th>
            <th style="width:152px;">Verification</th>
            <th style="width:124px;">Evidence / Date</th>
          </tr>
        </thead>
        <tbody id="rows"></tbody>
      </table>
    </div>

    <div class="pager">
      <button class="btn" id="prev">Previous</button>
      <span id="page-info" style="font-size:13px; color:var(--muted);"></span>
      <button class="btn" id="next">Next</button>
    </div>

    <footer class="footer">
      <div>Updated every 6h via GitHub Actions · Last run: <code>{gen}</code> · <a href="https://github.com/flashclub/mitnc-radar">flashclub/mitnc-radar</a></div>
      <div>Original code &amp; index licensed under <a href="https://github.com/flashclub/mitnc-radar/blob/main/LICENSE">MITNC-1.0</a></div>
    </footer>
  </div>

  <script>
    const DATA = {embedded_json};
    const DAYS = {embedded_days_json};
    const SANKEY = {sankey_json};
    const COHORT = {cohort_json};
    const PAGE_SIZE = 50;
    let page = 1;

    const els = {{
      q: document.getElementById("q"),
      cat: document.getElementById("cat"),
      lv: document.getElementById("lv"),
      ver: document.getElementById("ver"),
      lang: document.getElementById("lang"),
      sort: document.getElementById("sort"),
      rows: document.getElementById("rows"),
      count: document.getElementById("count-label"),
      pageInfo: document.getElementById("page-info"),
      prev: document.getElementById("prev"),
      next: document.getElementById("next"),
    }};

    const esc = (s) => String(s || "").replace(/[&<>"']/g, (c) => ({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}}[c]));

    const verPill = (v, c) => {{
      if (c === "spec") return '<span class="pill pill-spec">SPEC</span>';
      if (v === "confirmed_license") return '<span class="pill pill-lic">LICENSE verified</span>';
      if (v === "confirmed_subdir") return '<span class="pill pill-sub">Subdir LICENSE</span>';
      return '<span class="pill pill-meta">Metadata / badge</span>';
    }};

    function filtered() {{
      const q = els.q.value.trim().toLowerCase();
      const cat = els.cat.value;
      const lv = els.lv.value;
      const ver = els.ver.value;
      const lang = els.lang.value;
      const sort = els.sort.value;

      let list = DATA.filter((r) => {{
        if (cat !== "all" && r.c !== cat) return false;
        if (lv !== "all" && (r.lv || "1.0") !== lv) return false;
        if (ver !== "all" && r.v !== ver) return false;
        if (lang !== "all" && r.l !== lang) return false;
        if (q) {{
          const hay = (r.n + " " + r.d + " " + r.l + " " + (r.t || []).join(" ")).toLowerCase();
          if (!hay.includes(q)) return false;
        }}
        return true;
      }});

      list.sort((a, b) => {{
        if (sort === "created") return (b.ca || "").localeCompare(a.ca || "") || b.s - a.s;
        if (sort === "pushed") return (b.pa || "").localeCompare(a.pa || "") || b.s - a.s;
        if (sort === "first_seen") return (b.fa || "").localeCompare(a.fa || "") || b.s - a.s;
        return b.s - a.s || a.n.localeCompare(b.n);
      }});
      return list;
    }}

    function render() {{
      const list = filtered();
      const pages = Math.max(1, Math.ceil(list.length / PAGE_SIZE));
      if (page > pages) page = pages;
      const start = (page - 1) * PAGE_SIZE;
      const slice = list.slice(start, start + PAGE_SIZE);

      els.count.textContent = `Showing ${{list.length.toLocaleString()}} matching repositories`;
      els.pageInfo.textContent = `Page ${{page}} of ${{pages}}`;
      els.prev.disabled = page <= 1;
      els.next.disabled = page >= pages;

      els.rows.innerHTML = slice.map((r, i) => {{
        const topics = (r.t || []).map((t) => `<span class="topic">${{esc(t)}}</span>`).join("");
        const archived = r.ar ? ' <span class="topic">archived</span>' : "";
        return `<tr>
          <td class="num" style="color:var(--muted)">${{start + i + 1}}</td>
          <td>
            <div class="repo-name"><a href="${{esc(r.u)}}" target="_blank" rel="noopener">${{esc(r.n)}}</a><span class="pill ${{r.lv === "1.1" ? "pill-v11" : "pill-v10"}}">v${{esc(r.lv || "1.0")}}</span>${{archived}}</div>
            ${{r.d ? `<div class="repo-desc">${{esc(r.d)}}</div>` : ""}}
            ${{topics ? `<div class="topics">${{topics}}</div>` : ""}}
          </td>
          <td class="lang-cell"><span class="lang-dot" style="background:${{esc(r.lc)}}"></span>${{esc(r.l)}}</td>
          <td class="num"><strong>${{r.s.toLocaleString()}}</strong></td>
          <td>${{verPill(r.v, r.c)}}</td>
          <td>
            <div style="font-family:var(--mono); font-size:12px;"><a href="${{esc(r.eu)}}" target="_blank" rel="noopener">${{esc(r.ep || "repo")}}</a></div>
            <div style="font-size:11px; color:var(--muted); font-family:var(--mono);">${{esc(r.pa || r.ca)}}</div>
          </td>
        </tr>`;
      }}).join("");
    }}

    ["q", "cat", "lv", "ver", "lang", "sort"].forEach((k) => {{
      els[k].addEventListener("input", () => {{ page = 1; render(); }});
      els[k].addEventListener("change", () => {{ page = 1; render(); }});
    }});
    els.prev.addEventListener("click", () => {{ if (page > 1) {{ page--; render(); window.scrollTo({{ top: 0, behavior: "smooth" }}); }} }});
    els.next.addEventListener("click", () => {{ page++; render(); window.scrollTo({{ top: 0, behavior: "smooth" }}); }});
    (function animateHeroCounter() {{
      const el = document.getElementById("hero-total");
      if (!el || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
      const target = Number(el.dataset.target || 0);
      if (!target) return;
      const duration = 650;
      const startTs = performance.now();
      function step(now) {{
        const p = Math.min(1, (now - startTs) / duration);
        const eased = 1 - Math.pow(1 - p, 3);
        el.textContent = Math.round(target * eased).toLocaleString();
        if (p < 1) requestAnimationFrame(step);
      }}
      requestAnimationFrame(step);
    }})();
    function fmtSigned(n) {{
      if (n === null || n === undefined) return "baseline";
      return (n >= 0 ? "+" : "") + Number(n).toLocaleString();
    }}

    function niceBounds(vals, headroomFrac) {{
      const lo = Math.min(...vals);
      const hi = Math.max(...vals);
      if (lo === hi) {{
        const p = Math.max(Math.round(hi * 0.12), 10);
        return [Math.max(0, lo - p), hi + p];
      }}
      const span = hi - lo;
      const rawLo = Math.max(0, lo - Math.max(span * 0.18, 10));
      const rawHi = hi + Math.max(span * (headroomFrac || 0.24), 10);
      const unit = Math.pow(10, Math.max(0, Math.floor(Math.log10(Math.max(rawHi - rawLo, 1))) - 1));
      const nLo = Math.floor(rawLo / unit) * unit;
      const nHi = Math.ceil(rawHi / unit) * unit;
      return [nLo, nHi > nLo ? nHi : nLo + Math.max(unit, 10)];
    }}

    function fmtK(v) {{
      return v >= 1000 ? (v < 100000 ? (v / 1000).toFixed(1) + "k" : Math.round(v / 1000) + "k") : String(v);
    }}

    function renderInteractiveChart(cfg) {{
      const wrap = document.getElementById(cfg.wrapId);
      const tt = document.getElementById(cfg.tooltipId);
      const deltaEl = document.getElementById(cfg.deltaId);
      if (!wrap || !DAYS.length) return;

      const latest = DAYS[DAYS.length - 1];
      const latestDelta = latest[cfg.series[0].deltaKey];
      if (deltaEl) {{
        deltaEl.textContent = latestDelta !== null && latestDelta !== undefined
          ? `${{fmtSigned(latestDelta)}} vs prev day`
          : "Day 1 baseline";
      }}

      const svgNS = "http://www.w3.org/2000/svg";
      const W = 1040, H = 260;
      const padL = 56, padR = 26, padT = 26, padB = 34;
      const pw = W - padL - padR;
      const ph = H - padT - padB;
      const allVals = [];
      cfg.series.forEach((s) => DAYS.forEach((d) => allVals.push(Number(d[s.key] || 0))));
      const hasEvents = cfg.annotate && DAYS.some((d) => Boolean(d.ev));
      const [yLo, yHi] = niceBounds(allVals, hasEvents ? 0.30 : 0.22);
      const ySpan = Math.max(yHi - yLo, 1);
      const n = DAYS.length;
      const padX = n > 1 ? Math.min(34, pw / Math.max(n * 2, 4)) : 0;
      const xPos = (i) => (n === 1 ? padL + pw / 2 : padL + padX + (i / (n - 1)) * (pw - 2 * padX));
      const yPos = (v) => padT + ph - ((v - yLo) / ySpan) * ph;

      const svg = document.createElementNS(svgNS, "svg");
      svg.setAttribute("viewBox", `0 0 ${{W}} ${{H}}`);
      svg.setAttribute("preserveAspectRatio", "none");
      svg.style.width = "100%";
      svg.style.height = "100%";

      const mk = (tag, attrs) => {{
        const el = document.createElementNS(svgNS, tag);
        Object.entries(attrs).forEach(([k, v]) => el.setAttribute(k, String(v)));
        return el;
      }};

      for (let i = 0; i <= 4; i++) {{
        const frac = i / 4;
        const yy = padT + ph - frac * ph;
        const val = Math.round(yLo + frac * ySpan);
        svg.appendChild(mk("line", {{ x1: padL, y1: yy, x2: padL + pw, y2: yy, stroke: "#252c3f", "stroke-width": 1 }}));
        const txt = mk("text", {{ x: padL - 10, y: yy + 4, "text-anchor": "end", fill: "#7d8aa4", "font-size": 11, "font-family": "ui-monospace, monospace" }});
        txt.textContent = fmtK(val);
        svg.appendChild(txt);
      }}

      const eventIndices = [];
      if (hasEvents) {{
        DAYS.forEach((d, i) => {{
          if (!d.ev) return;
          eventIndices.push(i);
          const ex = xPos(i);
          if (i > 0) {{
            const prevX = xPos(i - 1);
            svg.appendChild(mk("rect", {{ x: prevX, y: padT, width: ex - prevX, height: ph, fill: "#fb923c", "fill-opacity": 0.09 }}));
          }}
          svg.appendChild(mk("line", {{ x1: ex, y1: padT, x2: ex, y2: padT + ph, stroke: "#fbbf24", "stroke-opacity": 0.65, "stroke-width": 1.3, "stroke-dasharray": "5,4" }}));
        }});
      }}

      const primary = cfg.series[0];
      const drawnSeries = [...cfg.series].reverse();
      drawnSeries.forEach((s) => {{
        const pts = DAYS.map((d, i) => [xPos(i), yPos(Number(d[s.key] || 0)), Number(d[s.key] || 0)]);
        if (s.area && pts.length >= 2) {{
          const polyPts = [
            `${{pts[0][0].toFixed(1)}},${{(padT + ph).toFixed(1)}}`,
            ...pts.map((p) => `${{p[0].toFixed(1)}},${{p[1].toFixed(1)}}`),
            `${{pts[pts.length - 1][0].toFixed(1)}},${{(padT + ph).toFixed(1)}}`,
          ].join(" ");
          svg.appendChild(mk("polygon", {{ points: polyPts, fill: s.color, "fill-opacity": 0.14 }}));
        }}
        for (let i = 0; i < pts.length - 1; i++) {{
          const segDashed = hasEvents && s.key === primary.key && eventIndices.includes(i + 1);
          svg.appendChild(mk("line", {{
            x1: pts[i][0].toFixed(1),
            y1: pts[i][1].toFixed(1),
            x2: pts[i + 1][0].toFixed(1),
            y2: pts[i + 1][1].toFixed(1),
            stroke: segDashed ? "#fbbf24" : s.color,
            "stroke-width": 2.6,
            "stroke-dasharray": segDashed ? "7,5" : "none",
          }}));
        }}
        pts.forEach((p, i) => {{
          const isEv = s.key === primary.key && eventIndices.includes(i);
          svg.appendChild(mk("circle", {{
            cx: p[0].toFixed(1),
            cy: p[1].toFixed(1),
            r: isEv ? 5.6 : 4,
            fill: isEv ? "#fbbf24" : s.color,
            stroke: "#12161f",
            "stroke-width": 1.6,
          }}));
          if (s.key === primary.key && (n <= 12 || i === 0 || i === n - 1 || isEv)) {{
            const vt = mk("text", {{
              x: p[0].toFixed(1),
              y: Math.max(padT + 10, p[1] - 11).toFixed(1),
              "text-anchor": "middle",
              fill: isEv ? "#fef3c7" : "#eef1f7",
              "font-size": 11,
              "font-weight": 700,
              "font-family": "ui-monospace, monospace",
            }});
            vt.textContent = p[2].toLocaleString();
            svg.appendChild(vt);
          }}
        }});
      }});

      if (hasEvents) {{
        eventIndices.forEach((i) => {{
          const ex = xPos(i);
          const ey = yPos(Number(DAYS[i][primary.key] || 0));
          const px = i > 0 ? xPos(i - 1) : ex;
          const py = i > 0 ? yPos(Number(DAYS[i - 1][primary.key] || 0)) : ey;
          const mx = (px + ex) / 2, my = (py + ey) / 2;
          const bw = 202, bh = 24;
          const bx = Math.max(padL + 10, ex - bw - 18);
          const by = Math.max(padT + 6, Math.min(my - 38, padT + ph - bh - 12));
          svg.appendChild(mk("line", {{ x1: bx + bw, y1: by + bh / 2, x2: mx, y2: my, stroke: "#fbbf24", "stroke-width": 1.3 }}));
          svg.appendChild(mk("rect", {{ x: bx, y: by, width: bw, height: bh, rx: 7, fill: "#2a1e0c", stroke: "#fbbf24", "stroke-width": 1.2 }}));
          const nt = mk("text", {{ x: bx + bw / 2, y: by + 15.5, "text-anchor": "middle", fill: "#fef3c7", "font-size": 10.5, "font-weight": 700, "font-family": "system-ui, sans-serif" }});
          nt.textContent = DAYS[i].evs || "Scope jump";
          svg.appendChild(nt);
        }});
      }}

      const step = Math.max(1, Math.ceil(n / 10));
      DAYS.forEach((d, i) => {{
        if (i % step === 0 || i === n - 1 || eventIndices.includes(i)) {{
          const lbl = d.d.slice(5) + (eventIndices.includes(i) ? "*" : "");
          const dt = mk("text", {{
            x: xPos(i).toFixed(1),
            y: H - 10,
            "text-anchor": "middle",
            fill: eventIndices.includes(i) ? "#fbbf24" : "#94a3b8",
            "font-size": 11,
            "font-family": "ui-monospace, monospace",
          }});
          dt.textContent = lbl;
          svg.appendChild(dt);
        }}
      }});

      const crossLine = mk("line", {{ x1: -10, y1: padT, x2: -10, y2: padT + ph, stroke: "#94a3b8", "stroke-opacity": 0.55, "stroke-width": 1.2, "stroke-dasharray": "4,3", style: "opacity:0" }});
      svg.appendChild(crossLine);
      const focusDots = cfg.series.map((s) => {{
        const c = mk("circle", {{ cx: -10, cy: -10, r: 6.5, fill: s.color, stroke: "#ffffff", "stroke-width": 2, style: "opacity:0" }});
        svg.appendChild(c);
        return c;
      }});

      const oldSvg = wrap.querySelector("svg");
      if (oldSvg) oldSvg.remove();
      wrap.insertBefore(svg, tt);

      function showAt(clientX) {{
        const rect = svg.getBoundingClientRect();
        const relX = ((clientX - rect.left) / Math.max(rect.width, 1)) * W;
        let best = 0, bestDist = Infinity;
        for (let i = 0; i < n; i++) {{
          const dist = Math.abs(xPos(i) - relX);
          if (dist < bestDist) {{ bestDist = dist; best = i; }}
        }}
        const d = DAYS[best];
        const cx = xPos(best);
        crossLine.setAttribute("x1", cx.toFixed(1));
        crossLine.setAttribute("x2", cx.toFixed(1));
        crossLine.style.opacity = "1";
        cfg.series.forEach((s, idx) => {{
          const isEv = cfg.annotate && idx === 0 && Boolean(d.ev);
          focusDots[idx].setAttribute("cx", cx.toFixed(1));
          focusDots[idx].setAttribute("cy", yPos(Number(d[s.key] || 0)).toFixed(1));
          focusDots[idx].setAttribute("fill", isEv ? "#fbbf24" : s.color);
          focusDots[idx].style.opacity = "1";
        }});
        const rowsHtml = cfg.series.map((s) => `
          <div class="tt-row">
            <span class="tt-lbl"><i style="background:${{s.color}}"></i>${{esc(s.label)}}</span>
            <span class="tt-val">${{Number(d[s.key] || 0).toLocaleString()}} <span style="color:#94a3b8;font-weight:400">(${{esc(fmtSigned(d[s.deltaKey]))}})</span></span>
          </div>`).join("");
        const vSplit = cfg.showVersions && d.v11 !== null && d.v11 !== undefined
          ? `<div class="tt-row"><span class="tt-lbl">v1.0 / v1.1</span><span class="tt-val">${{Number(d.v10 || 0).toLocaleString()}} / ${{Number(d.v11 || 0).toLocaleString()}}</span></div>`
          : "";
        const evHtml = cfg.annotate && d.ev ? `<div class="tt-event">* ${{esc(d.ev)}}</div>` : "";
        tt.innerHTML = `<div class="tt-date"><span>${{esc(d.d)}} (UTC)</span>${{cfg.annotate && d.ev ? '<span style="color:#fbbf24">★ jump</span>' : ""}}</div>${{rowsHtml}}${{vSplit}}${{evHtml}}`;
        tt.classList.add("show");
        const pxPct = cx / W;
        const wrapW = wrap.getBoundingClientRect().width;
        const ttW = tt.offsetWidth || 210;
        let leftPx = pxPct * wrapW + 16;
        if (leftPx + ttW > wrapW - 8) leftPx = pxPct * wrapW - ttW - 16;
        tt.style.left = `${{Math.max(8, leftPx)}}px`;
      }}

      function hide() {{
        crossLine.style.opacity = "0";
        focusDots.forEach((c) => {{ c.style.opacity = "0"; }});
        tt.classList.remove("show");
      }}

      svg.addEventListener("pointermove", (e) => showAt(e.clientX));
      svg.addEventListener("pointerdown", (e) => showAt(e.clientX));
      svg.addEventListener("pointerleave", hide);
    }}

    const LIC_HEX = {{
      "MIT": "#60a5fa",
      "Apache-2.0": "#fb923c",
      "GPL-3.0": "#34d399",
      "GPL-2.0": "#2dd4bf",
      "BSD-3-Clause": "#a78bfa",
      "BSD-2-Clause": "#c084fc",
      "AGPL-3.0": "#f472b6",
      "MPL-2.0": "#facc15",
      "ISC": "#38bdf8",
      "MITNC-1.0": "#ff5c5c",
      "MITNC-1.1": "#fb923c",
      "Other / Custom": "#94a3b8",
    }};

    function renderSankey() {{
      const wrap = document.getElementById("chart-sankey-wrap");
      const tt = document.getElementById("tt-sankey");
      const badge = document.getElementById("sankey-badge");
      const note = document.getElementById("sankey-note");
      if (!wrap) return;
      const total = SANKEY.left.reduce((acc, n) => acc + n.v, 0);
      if (badge) badge.textContent = `${{total.toLocaleString()}} relicensed repos`;
      if (note) note.textContent = `Real git-history audit across ${{COHORT.probed.toLocaleString()}} probed repos · ${{COHORT.v10to11.toLocaleString()}} verified v1.0 → v1.1 upgrades.`;
      if (!total || !SANKEY.left.length || !SANKEY.right.length) {{
        wrap.innerHTML = '<div style="padding:40px;color:var(--muted);font-size:13px;">Migration history probe is running — check back after the next scheduled cycle.</div>';
        return;
      }}
      const svgNS = "http://www.w3.org/2000/svg";
      const W = 1040, H = 360, barW = 20, leftX = 195, rightX = W - 195 - barW, top = 20, bot = H - 20;
      const avail = bot - top;
      const gapL = 12, gapR = 26;
      const minL = 22, minR = 40;
      const rawL = SANKEY.left.map((n) => Math.max((avail - gapL * Math.max(SANKEY.left.length - 1, 0)) * (n.v / total), minL));
      const scL = (avail - gapL * Math.max(SANKEY.left.length - 1, 0)) / Math.max(rawL.reduce((a, b) => a + b, 0), 1);
      const rawR = SANKEY.right.map((n) => Math.max((avail - gapR * Math.max(SANKEY.right.length - 1, 0)) * (n.v / total), minR));
      const scR = (avail - gapR * Math.max(SANKEY.right.length - 1, 0)) / Math.max(rawR.reduce((a, b) => a + b, 0), 1);
      const lPos = {{}}, rPos = {{}}, lOff = {{}}, rOff = {{}}, lTot = {{}}, rTot = {{}};
      let cy = top;
      SANKEY.left.forEach((n, idx) => {{
        const h = rawL[idx] * scL;
        lPos[n.n] = [cy, cy + h]; lOff[n.n] = cy; lTot[n.n] = n.v; cy += h + gapL;
      }});
      cy = top;
      SANKEY.right.forEach((n, idx) => {{
        const h = rawR[idx] * scR;
        rPos[n.n] = [cy, cy + h]; rOff[n.n] = cy; rTot[n.n] = n.v; cy += h + gapR;
      }});
      const svg = document.createElementNS(svgNS, "svg");
      svg.setAttribute("viewBox", `0 0 ${{W}} ${{H}}`);
      svg.style.width = "100%"; svg.style.height = "100%";
      const mk = (tag, attrs) => {{ const e = document.createElementNS(svgNS, tag); Object.entries(attrs).forEach(([k, v]) => e.setAttribute(k, String(v))); return e; }};
      SANKEY.flows.forEach((f) => {{
        if (!lPos[f.from] || !rPos[f.to]) return;
        const lh = (lPos[f.from][1] - lPos[f.from][0]) * (f.count / Math.max(lTot[f.from], 1));
        const rh = (rPos[f.to][1] - rPos[f.to][0]) * (f.count / Math.max(rTot[f.to], 1));
        const y0t = lOff[f.from], y0b = y0t + lh; lOff[f.from] = y0b;
        const y1t = rOff[f.to], y1b = y1t + rh; rOff[f.to] = y1b;
        const x0 = leftX + barW, x1 = rightX, mx = (x0 + x1) / 2;
        const col = LIC_HEX[f.from] || "#94a3b8";
        const path = mk("path", {{
          d: `M${{x0}},${{y0t.toFixed(1)}} C${{mx}},${{y0t.toFixed(1)}} ${{mx}},${{y1t.toFixed(1)}} ${{x1}},${{y1t.toFixed(1)}} L${{x1}},${{y1b.toFixed(1)}} C${{mx}},${{y1b.toFixed(1)}} ${{mx}},${{y0b.toFixed(1)}} ${{x0}},${{y0b.toFixed(1)}} Z`,
          fill: col, "fill-opacity": 0.45, class: "sankey-path"
        }});
        path.addEventListener("pointermove", (e) => {{
          const rect = wrap.getBoundingClientRect();
          const pct = (f.count / total * 100).toFixed(1);
          tt.innerHTML = `<div class="tt-date"><span>${{esc(f.from)}} → ${{esc(f.to)}}</span></div><div class="tt-row"><span class="tt-lbl">Repositories</span><span class="tt-val">${{f.count.toLocaleString()}} (${{pct}}%)</span></div>`;
          tt.classList.add("show");
          const lx = e.clientX - rect.left + 14;
          tt.style.left = `${{Math.max(8, Math.min(lx, rect.width - 230))}}px`;
          tt.style.top = `${{Math.max(8, e.clientY - rect.top - 52)}}px`;
        }});
        path.addEventListener("pointerleave", () => tt.classList.remove("show"));
        svg.appendChild(path);
      }});
      SANKEY.left.forEach((n) => {{
        const [y0, y1] = lPos[n.n], h = y1 - y0, mid = (y0 + y1) / 2, col = LIC_HEX[n.n] || "#94a3b8";
        svg.appendChild(mk("rect", {{ x: leftX, y: y0.toFixed(1), width: barW, height: Math.max(h, 4).toFixed(1), rx: 4, fill: col }}));
        if (h >= 30) {{
          const t1 = mk("text", {{ x: leftX - 10, y: (mid - 2).toFixed(1), "text-anchor": "end", fill: "#eef1f7", "font-size": 12.5, "font-weight": 700, "font-family": "system-ui, sans-serif" }});
          t1.textContent = n.n; svg.appendChild(t1);
          const t2 = mk("text", {{ x: leftX - 10, y: (mid + 12).toFixed(1), "text-anchor": "end", fill: "#94a3b8", "font-size": 10.5, "font-family": "ui-monospace, monospace" }});
          t2.textContent = `${{n.v.toLocaleString()}} (${{(n.v / total * 100).toFixed(1)}}%)`; svg.appendChild(t2);
        }} else {{
          const tc = mk("text", {{ x: leftX - 10, y: (mid + 4).toFixed(1), "text-anchor": "end", fill: "#e2e8f0", "font-size": 11, "font-family": "ui-monospace, monospace" }});
          tc.textContent = `${{n.n}} · ${{n.v.toLocaleString()}}`; svg.appendChild(tc);
        }}
      }});
      SANKEY.right.forEach((n) => {{
        const [y0, y1] = rPos[n.n], mid = (y0 + y1) / 2, col = LIC_HEX[n.n] || "#ff5c5c";
        svg.appendChild(mk("rect", {{ x: rightX, y: y0.toFixed(1), width: barW, height: Math.max(y1 - y0, 8).toFixed(1), rx: 4, fill: col }}));
        const t1 = mk("text", {{ x: rightX + barW + 10, y: (mid - 1).toFixed(1), fill: "#eef1f7", "font-size": 12.5, "font-weight": 700, "font-family": "system-ui, sans-serif" }});
        t1.textContent = n.n; svg.appendChild(t1);
        const t2 = mk("text", {{ x: rightX + barW + 10, y: (mid + 13).toFixed(1), fill: col, "font-size": 10.5, "font-family": "ui-monospace, monospace" }});
        t2.textContent = `${{n.v.toLocaleString()}} (${{(n.v / total * 100).toFixed(1)}}%)`; svg.appendChild(t2);
      }});
      const old = wrap.querySelector("svg"); if (old) old.remove();
      wrap.insertBefore(svg, tt);
    }}

    function renderCohortCards() {{
      const tot = Math.max(COHORT.pre + COHORT.new, 1);
      const preP = (COHORT.pre / tot * 100).toFixed(1), newP = (COHORT.new / tot * 100).toFixed(1);
      const cb = document.getElementById("cohort-bar"), cm = document.getElementById("cohort-meta");
      if (cb) cb.innerHTML = `<div class="split-seg" style="width:${{preP}}%;background:#60a5fa"></div><div class="split-seg" style="width:${{newP}}%;background:#ff5c5c"></div>`;
      if (cm) cm.innerHTML = `<span><b style="color:#60a5fa">●</b> Pre-existing (&lt; Dec 19): <strong>${{COHORT.pre.toLocaleString()}}</strong> (${{preP}}%)</span><span><b style="color:#ff5c5c">●</b> Created ≥ Dec 19: <strong>${{COHORT.new.toLocaleString()}}</strong> (${{newP}}%)</span>`;

      const vTot = Math.max(COHORT.v10 + COHORT.v11, 1);
      const v10P = (COHORT.v10 / vTot * 100).toFixed(1), v11P = (COHORT.v11 / vTot * 100).toFixed(1);
      const vp = document.getElementById("ver-pct"), vb = document.getElementById("ver-bar"), vm = document.getElementById("ver-meta");
      if (vp) vp.textContent = `${{v11P}}% on v1.1`;
      if (vb) vb.innerHTML = `<div class="split-seg" style="width:${{v10P}}%;background:#ff5c5c"></div><div class="split-seg" style="width:${{v11P}}%;background:#fb923c"></div>`;
      if (vm) vm.innerHTML = `<span><b style="color:#ff5c5c">●</b> MITNC-1.0: <strong>${{COHORT.v10.toLocaleString()}}</strong> (${{v10P}}%)</span><span><b style="color:#fb923c">●</b> MITNC-1.1: <strong>${{COHORT.v11.toLocaleString()}}</strong> (${{v11P}}%)</span>`;

      const lb = document.getElementById("lang-bars");
      if (lb && COHORT.langs.length) {{
        const maxL = Math.max(...COHORT.langs.map((x) => x.count), 1);
        const cols = ["#3572A5", "#f1e05a", "#3178c6", "#dea584", "#00ADD8", "#e34c26", "#f34b7d", "#178600"];
        lb.innerHTML = COHORT.langs.map((x, i) => `<div class="mini-bar-row"><span>${{esc(x.language)}}</span><div class="mini-bar-track"><div class="mini-bar-fill" style="width:${{(x.count/maxL*100).toFixed(1)}}%;background:${{cols[i%cols.length]}}"></div></div><span class="num">${{x.count.toLocaleString()}}</span></div>`).join("");
      }}

      const ch = document.getElementById("created-hist");
      if (ch && COHORT.created.length) {{
        const maxC = Math.max(...COHORT.created.map((x) => x[1]), 1);
        ch.innerHTML = COHORT.created.map(([day, val]) => `<div class="hist-col" title="${{esc(day)}}: ${{val}} repos"><span class="hist-val">${{val}}</span><div class="hist-bar" style="height:${{Math.max(val/maxC*100, 4).toFixed(1)}}%"></div><span class="hist-lbl">${{esc(day.slice(5))}}</span></div>`).join("");
      }}
    }}

    renderSankey();
    renderCohortCards();

    renderInteractiveChart({{
      wrapId: "chart-adopters-wrap",
      tooltipId: "tt-adopters",
      deltaId: "adopters-delta",
      annotate: true,
      showVersions: true,
      series: [
        {{ key: "a", deltaKey: "da", label: "Total Verified", color: "#ff5c5c", area: true }},
        {{ key: "l", deltaKey: "dl", label: "Root LICENSE", color: "#3ddc97", area: false }},
      ],
    }});
    renderInteractiveChart({{
      wrapId: "chart-spec-wrap",
      tooltipId: "tt-spec",
      deltaId: "spec-delta",
      annotate: false,
      showVersions: false,
      series: [
        {{ key: "s", deltaKey: "ds", label: "Spec Stars", color: "#fbbf24", area: true }},
      ],
    }});

    render();
  </script>
</body>
</html>
"""


def main() -> int:
    if not REPOS_JSON.exists():
        raise SystemExit(f"Missing {REPOS_JSON}. Run scripts/collect.py first.")
    payload = json.loads(REPOS_JSON.read_text(encoding="utf-8"))
    history = json.loads(HISTORY_JSON.read_text(encoding="utf-8")) if HISTORY_JSON.exists() else []

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    (DOCS_DIR / "zh").mkdir(parents=True, exist_ok=True)
    (ROOT / "README.md").write_text(render_readme_en(payload, history), encoding="utf-8")
    (ROOT / "README.zh-CN.md").write_text(render_readme_zh(payload, history), encoding="utf-8")
    (DOCS_DIR / "index.html").write_text(render_html(payload, history, is_zh=False), encoding="utf-8")
    # Build concise localized Chinese landing page (/zh/) sharing identical live data & interactive charts
    zh_html = render_html(payload, history, is_zh=True)
    zh_replacements = [
        ("MITNC 1.0 + 1.1 · Source-Available Tracker · Updated every 6h", "MITNC 1.0 + 1.1 · 源码可用协议追踪 · 每 6 小时更新"),
        ("Auto-discovered, GraphQL-verified directory of GitHub repositories adopting <strong>MITNC-1.0</strong> (<em>MIT + NO CLAUDE</em>) and <strong>MITNC-1.1</strong> (<em>MIT + No Capture</em>). Real git-history migration audits, zero fork inflation.", "自动搜集并经 GitHub GraphQL 逐库核验的 <strong>MITNC-1.0</strong>（<em>MIT + NO CLAUDE</em>）与 <strong>MITNC-1.1</strong>（<em>MIT + No Capture</em>）仓库目录。基于真实 Git 历史审计迁入协议，零 Fork 虚增。"),
        (">Canonical Spec<", ">协议源仓<"),
        (">Download JSON<", ">下载 JSON<"),
        (">Download CSV<", ">下载 CSV<"),
        (">Live OG Card<", ">实时 OG 卡<"),
        (">Sankey PNG<", ">桑基图 PNG<"),
        (">GitHub Repo<", ">GitHub 仓库<"),
        ("Verified MITNC Repositories (1.0 + 1.1)", "已核验 MITNC 仓库总数 (1.0 + 1.1)"),
        (">Verified Adopters<", ">已核验采纳仓库<"),
        (">Root LICENSE Verified<", ">根目录 LICENSE 核验<"),
        (">the-shop/mitnc Stars<", ">源协议仓库 Stars<"),
        (">Ecosystem &amp; Trackers<", ">生态与追踪工具<"),
        (">Last Verified (UTC)<", ">最近核验时间 (UTC)<"),
        ("License Migration Flow · Real Git History Audit (Sankey)", "许可证迁入流向 · 真实 Git 历史审计（桑基图）"),
        (">Previous OSS → MITNC<", ">原开源协议 → MITNC<"),
        (">Hover any ribbon<", ">悬停查看迁入明细<"),
        (">Download PNG<", ">下载 PNG<"),
        (">Migrated vs New Repositories<", ">老仓改协议 vs 新建仓库<"),
        (">Version Split (MITNC-1.0 vs 1.1)<", ">协议版本占比 (1.0 vs 1.1)<"),
        (">Top Languages<", ">热门编程语言<"),
        (">New Repos by Creation Date (UTC)<", ">按创建日期统计新仓 (UTC)<"),
        ("Verified Adopters · Daily Snapshot (UTC)", "已核验采纳趋势 · 每日快照 (UTC)"),
        ("Canonical Spec Stars · the-shop/mitnc (UTC)", "源协议仓库 Stars 走势 (UTC)"),
        ("<strong>*2026-12-28 dashed jump:</strong> added MITNC-1.1 (+1,351) &amp; sharded Code Search backfill (not a single-day organic surge).", "<strong>*2026-12-28 黄色虚线跃升：</strong>新增 MITNC-1.1（+1,351）并执行分片 Code Search 历史回填，非单日自然暴增。"),
        ("Hover chart for exact daily breakdown", "悬停查看每日精确数据"),
        ("Search repos, descriptions, topics, languages…", "搜索仓库名、描述、topic、语言…"),
        (">Adopters only<", ">仅采纳项目<"),
        (">All categories<", ">全部类别<"),
        (">Ecosystem<", ">生态工具<"),
        (">Canonical spec<", ">协议源仓<"),
        (">All versions<", ">全部版本<"),
        (">All checks<", ">全部核验级别<"),
        (">Root LICENSE<", ">根目录 LICENSE<"),
        (">Subdir LICENSE<", ">子目录 LICENSE<"),
        (">Metadata / badge<", ">元数据/徽章<"),
        (">All languages<", ">全部语言<"),
        (">Sort: Stars<", ">按 Stars 排序<"),
        (">Sort: Created<", ">按创建时间<"),
        (">Sort: Updated<", ">按最近更新<"),
        (">Sort: Indexed<", ">按首次收录<"),
        (">Previous<", ">上一页<"),
        (">Next<", ">下一页<"),
        (">Repository / Description<", ">仓库 / 简介<"),
        (">Language<", ">语言<"),
        (">Verification<", ">核验级别<"),
        (">Evidence / Date<", ">证据 / 日期<"),
        ("Note: Because it excludes specific parties/conduct, MITNC is source-available (not OSI Open Source).", "注：因排除特定公司或行为，MITNC 属于源码可用协议（Source-Available），非 OSI 开源协议。"),
    ]
    for old_s, new_s in zh_replacements:
        zh_html = zh_html.replace(old_s, new_s)
    (DOCS_DIR / "zh" / "index.html").write_text(zh_html, encoding="utf-8")
    (DOCS_DIR / ".nojekyll").write_text("", encoding="utf-8")
    analytics = generate_analytics_charts(payload["stats"])
    png_path, svg_path = generate_og(payload["stats"])
    trends = generate_trends(history, payload["stats"])
    # Clean up redundant data copies inside docs/ to keep git history compact
    for name in ("repos.json", "repos.csv", "stats.json", "history.json"):
        stale = DOCS_DIR / name
        if stale.exists():
            stale.unlink()

    print(
        f"Rendered README.md, README.zh-CN.md, docs/index.html, docs/zh/index.html, "
        f"{png_path.name} ({png_path.stat().st_size:,} B), {analytics['sankey_png'].name} ({analytics['sankey_png'].stat().st_size:,} B), "
        f"{analytics['breakdown_png'].name} ({analytics['breakdown_png'].stat().st_size:,} B), "
        f"{trends['adopters_png'].name} ({trends['adopters_png'].stat().st_size:,} B), and "
        f"{trends['spec_png'].name} ({trends['spec_png'].stat().st_size:,} B) "
        f"({payload['stats']['adopter_count']} verified adopters)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
