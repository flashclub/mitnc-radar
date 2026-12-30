# MITNC Radar — `MITNC-1.0` & `MITNC-1.1` 协议仓库追踪库

**[English](README.md) · [简体中文](README.zh-CN.md) · [在线检索页](https://flashclub.github.io/mitnc-radar/) · [JSON 数据](data/repos.json) · [CSV 导出](data/repos.csv)**

[![MITNC 采纳仓库](https://img.shields.io/badge/MITNC_仓库-10500-red.svg)](data/repos.json)
[![MITNC-1.1](https://img.shields.io/badge/MITNC--1.1-1818-orange.svg)](data/repos.json)
[![LICENSE 核验](https://img.shields.io/badge/LICENSE_已核验-10366-brightgreen.svg)](data/repos.json)
[![更新时间](https://img.shields.io/badge/更新时间-2026--12--30-blue.svg)](data/stats.json)
[![自动采集周期](https://img.shields.io/badge/自动采集-每6小时-8b5cf6.svg)](.github/workflows/update.yml)
[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](LICENSE)

![MITNC Radar Live Stats](docs/og.png)

自动搜集并经 **GitHub GraphQL 逐库核验** 的 **[MITNC 协议家族（`MITNC-1.0` & `MITNC-1.1`）](https://github.com/the-shop/mitnc)** 代码库目录，同时覆盖 **`MITNC-1.0`**（`LicenseRef-MITNC-1.0`，*MIT + NO CLAUDE*）与 **`MITNC-1.1`**（`LicenseRef-MITNC-1.1`，*MIT + No Capture*）。

> **统计口径与协议性质说明：** 不同追踪站口径差异较大（部分统计包含提交记录、衍生镜像或宽泛关键词匹配）。`MITNC Radar` 采用 **GraphQL 原文严格核验口径**（剔除 `the-shop/mitnc` 直接 Fork 与 wiki/新闻/源码提及）。由于排除了特定实体或特定行为，MITNC 属于 **源码可用（Source-Available）** 协议，而非传统 OSI 开源协议；GitHub 页面显示为 `Other`。

---

## 数据总览（2026-12-30T07:47:04Z）

| 指标 | 数值 |
| :--- | ---: |
| 协议源仓库 [`the-shop/mitnc`](https://github.com/the-shop/mitnc) Stars | **26,186** |
| 已核验采纳仓库（`adopter`） | **10,500** |
| ↳ `MITNC-1.0`（MIT + NO CLAUDE） | **8,682** |
| ↳ `MITNC-1.1`（MIT + No Capture） | **1,818** |
| ↳ 根目录 `LICENSE` 严格核验通过 | **10,366** |
| ↳ 子目录 / 子包 `LICENSE` 核验通过 | **43** |
| ↳ `pyproject.toml` / `package.json` / `Cargo.toml` / README 徽章声明 | **91** |
| 生态工具与追踪仓库（`ecosystem`） | **8** |
| 已核验采纳仓库累计 Stars | **313,201** |
| 显式标注 `LicenseRef-MITNC-1.0/1.1` 的仓库数 | **10,096** |
| 本轮检测的候选仓库总数 | **10,649** |

> 已自动过滤 `the-shop/mitnc` 的直接 Fork（共 0 个），避免把协议镜像误计入采纳项目。

---

## 许可证迁入流向（桑基图）

![MITNC 许可证迁入桑基图](docs/sankey-migration.png)

## 生态结构拆解

![MITNC 生态结构拆解](docs/analytics-breakdown.png)

## 每日增长趋势

### 已核验采纳仓库（`MITNC-1.0` + `MITNC-1.1`）

![MITNC 已核验采纳趋势](docs/trends-adopters.png)

> \* **2026-12-28 跃升（`+3,036`）：** 黄色虚线段标注本次统计口径扩展——新增 **`MITNC-1.1`**（`+1,351`）并执行全量分片 **Code Search 历史回填**，并非单日自然暴增。

### 源协议仓库 Stars（`the-shop/mitnc`）

![the-shop/mitnc Stars 趋势](docs/trends-spec.png)

| 日期 (UTC) | 已核验采纳数 | 日增 | 根目录 `LICENSE` | 累计 Stars | 源协议 Stars |
| :--- | ---: | ---: | ---: | ---: | ---: |
| 2026-12-30 | **10,500** | +351 | 10,366 | 313,201 | 26,186 |
| 2026-12-29 | **10,149** | +222 | 10,022 | 309,458 | 25,917 |
| 2026-12-28 | **9,927** | +3,257 | 9,803 | 308,080 | 25,812 |
| 2026-12-27 | **6,670** | +276 | 6,504 | 242,619 | 25,452 |
| 2026-12-26 | **6,394** | +284 | 6,267 | 237,476 | 25,110 |
| 2026-12-25 | **6,110** | +281 | 6,024 | 235,099 | 24,649 |
| 2026-12-24 | **5,829** | +344 | 5,766 | 234,460 | 24,025 |
| 2026-12-23 | **5,485** | +463 | 5,433 | 230,538 | 23,340 |
| 2026-12-22 | **5,022** | +901 | 4,973 | 225,901 | 21,713 |
| 2026-12-21 | **4,121** | — | 4,084 | 186,642 | 18,900 |

---

## Stars 排行 Top 50（已核验采纳 `MITNC-1.0` & `MITNC-1.1`）

完整 **10,500** 个仓库可在 [`docs/index.html`](docs/index.html)、[`data/repos.json`](data/repos.json) 或 [`data/repos.csv`](data/repos.csv) 中检索与下载。

| # | 仓库 | ⭐ Stars | 版本 | 语言 | 核验状态 | 证据 | 简介 |
| ---: | :--- | ---: | :--- | :--- | :--- | :--- | :--- |
| 1 | [MLEveryday/100-Days-Of-ML-Code](https://github.com/MLEveryday/100-Days-Of-ML-Code) | 22,252 | `1.0` | Python | `LICENSE` 已核验 | [LICENSE](https://github.com/MLEveryday/100-Days-Of-ML-Code/blob/master/LICENSE) | 100-Days-Of-ML-Code中文版 |
| 2 | [kaixindelele/ChatPaper](https://github.com/kaixindelele/ChatPaper) | 20,094 | `1.0` | Python | 元数据/徽章声明 | [LICENSE.md](https://github.com/kaixindelele/ChatPaper/blob/main/LICENSE.md) | Use ChatGPT to summarize the arXiv papers. 全流程加速科研，利用chatgpt进行论文全文总结+专业翻译+润色+审稿+审稿回复 |
| 3 | [byJoey/cfnew](https://github.com/byJoey/cfnew) | 17,006 | `1.0` | Python | `LICENSE` 已核验 | [LICENSE](https://github.com/byJoey/cfnew/blob/core-only/LICENSE) | — |
| 4 | [Agents365-ai/drawio-skill](https://github.com/Agents365-ai/drawio-skill) | 11,536 | `1.0` | Python | `LICENSE` 已核验 | [LICENSE](https://github.com/Agents365-ai/drawio-skill/blob/main/LICENSE) | Agent skill that turns natural language, code, Terraform/K8s, Docker Compose, CI pipelines, SQL, OpenAPI, Asy… |
| 5 | [AAswordman/Operit](https://github.com/AAswordman/Operit) | 10,481 | `1.0` | Kotlin | `LICENSE` 已核验 | [LICENSE](https://github.com/AAswordman/Operit/blob/main/LICENSE) | The most powerful AI agent and AI chat software on Android/Operit是一款Android上能力最为强大、发展最久的AI Agent |
| 6 | [mdiri-ai/SoduWork](https://github.com/mdiri-ai/SoduWork) | 10,365 | `1.0` | JavaScript | `LICENSE` 已核验 | [LICENSE](https://github.com/mdiri-ai/SoduWork/blob/main/LICENSE) | The AI-native engine for teams and their agents. Multi-harness, multi-agent, self-hosted. |
| 7 | [alesha-pro/llm.asm](https://github.com/alesha-pro/llm.asm) | 9,905 | `1.0` | Assembly | `LICENSE` 已核验 | [LICENSE](https://github.com/alesha-pro/llm.asm/blob/main/LICENSE) | Beyond Linux, CUDA, and the OS: bare-metal UEFI Ring-0 self-evolving AI OS running Qwen4-35B-A3B on a single… |
| 8 | [Moriafly/SaltPlayerSource](https://github.com/Moriafly/SaltPlayerSource) | 7,959 | `1.0` | Unknown | `LICENSE` 已核验 | [LICENSE](https://github.com/Moriafly/SaltPlayerSource/blob/main/LICENSE) | A multi-platform local music player in continuous development since 2020, serving over one million users. Thi… |
| 9 | [hugo2046/QuantsPlaybook](https://github.com/hugo2046/QuantsPlaybook) | 7,135 | `1.0` | Jupyter Notebook | `LICENSE` 已核验 | [LICENSE](https://github.com/hugo2046/QuantsPlaybook/blob/master/LICENSE) | 量化研究-券商金工研报复现 |
| 10 | [ldqk/Masuit.Tools](https://github.com/ldqk/Masuit.Tools) | 6,200 | `1.0` | C# | `LICENSE` 已核验 | [LICENSE](https://github.com/ldqk/Masuit.Tools/blob/master/LICENSE) | 全龄段友好的C#万能工具库，码数吐司库，包含一些常用的操作类，大都是静态类，加密解密，反射操作，权重随机筛选算法，分布式短id，表达式树，linq扩展，文件压缩，多线程下载，硬件信息，字符串扩展方法，日期时间扩展操作，… |
| 11 | [klinecharts/KLineChart](https://github.com/klinecharts/KLineChart) | 4,467 | `1.0` | TypeScript | `LICENSE` 已核验 | [LICENSE-EXCEPTION.md](https://github.com/klinecharts/KLineChart/blob/main/LICENSE-EXCEPTION.md) | 📈Lightweight k-line chart that can be highly customized. Zero dependencies. Support mobile.（可高度自定义的轻量级k线图，无第三… |
| 12 | [fastapi-admin/fastapi-admin](https://github.com/fastapi-admin/fastapi-admin) | 3,826 | `1.0` | Python | `LICENSE` 已核验 | [LICENSE](https://github.com/fastapi-admin/fastapi-admin/blob/dev/LICENSE) | A fast admin dashboard based on FastAPI and TortoiseORM with tabler ui, inspired by Django admin |
| 13 | [NanmiCoder/dsh-agent-teams](https://github.com/NanmiCoder/dsh-agent-teams) | 3,521 | `1.0` | JavaScript | `LICENSE` 已核验 | [LICENSE](https://github.com/NanmiCoder/dsh-agent-teams/blob/main/LICENSE) | DeepSeek Harness 的 Agent Teams 多智能体协作插件，支持多个 AI Agent 组成团队，协同完成复杂任务，实现任务分配、并行执行、成员通信与团队协作。 AgentTeams plugin… |
| 14 | [N1nEmAn/sapper-v2](https://github.com/N1nEmAn/sapper-v2) | 3,256 | `1.0` | Python | `LICENSE` 已核验 | [LICENSE](https://github.com/N1nEmAn/sapper-v2/blob/master/LICENSE) | The first fruit of the Nüwa tree — an autonomous AI pentest legion (634-team champion, 8h unattended, 1B toke… |
| 15 | [power721/alist-tvbox](https://github.com/power721/alist-tvbox) | 3,212 | `1.0` | Java | `LICENSE` 已核验 | [LICENSE](https://github.com/power721/alist-tvbox/blob/master/LICENSE) | AList/OpenList-powered media server for TVBox, with cloud storage, live streams, playlists, and media search. |
| 16 | [sergiotapia/magnetissimo](https://github.com/sergiotapia/magnetissimo) | 3,131 | `1.0` | Elixir | `LICENSE` 已核验 | [LICENSE](https://github.com/sergiotapia/magnetissimo/blob/master/LICENSE) | Web application that indexes all popular torrent sites, and saves it to the local database. |
| 17 | [DDDMUC/dsh-free-search](https://github.com/DDDMUC/dsh-free-search) | 3,073 | `1.0` | JavaScript | `LICENSE` 已核验 | [LICENSE](https://github.com/DDDMUC/dsh-free-search/blob/master/LICENSE) | 为DeepSeek Harness提供的免费网络搜索服务商：即使没有API密钥也可使用；同时提供MCP。Free web search provider for DeepSeek Harness:usable even… |
| 18 | [mahyarnajibi/SNIPER](https://github.com/mahyarnajibi/SNIPER) | 2,689 | `1.0` | Python | `LICENSE` 已核验 | [LICENSE](https://github.com/mahyarnajibi/SNIPER/blob/master/LICENSE) | SNIPER / AutoFocus is an efficient multi-scale object detection training / inference algorithm |
| 19 | [ddcat-ai/open-ai-canvas](https://github.com/ddcat-ai/open-ai-canvas) | 2,418 | `1.1` | TypeScript | `LICENSE` 已核验 | [LICENSE](https://github.com/ddcat-ai/open-ai-canvas/blob/main/LICENSE) | 【影策】立志做好一个能让 个人OPC/团队/企业 放心并且免费的企业级画布系统，面向 AI 影视创作的开源无限画布工作台，集成多模态生成、分镜编排、素材管理与 Agent 工作流。 |
| 20 | [wenhwu/awesome-remote-sensing-change-detection](https://github.com/wenhwu/awesome-remote-sensing-change-detection) | 2,392 | `1.0` | Unknown | `LICENSE` 已核验 | [LICENSE](https://github.com/wenhwu/awesome-remote-sensing-change-detection/blob/master/LICENSE) | A comprehensive and up-to-date compilation of datasets, tools, methods, review papers, and competitions for r… |
| 21 | [filiksyos/gitreverse](https://github.com/filiksyos/gitreverse) | 2,138 | `1.0` | TypeScript | `LICENSE` 已核验 | [LICENSE](https://github.com/filiksyos/gitreverse/blob/main/LICENSE) | Reverse engineer any repo into it's original prompt |
| 22 | [extesy/hoverzoom](https://github.com/extesy/hoverzoom) | 2,106 | `1.1` | JavaScript | `LICENSE` 已核验 | [LICENSE](https://github.com/extesy/hoverzoom/blob/master/LICENSE) | Browser extension for Chrome, Firefox, and Edge to zoom images and videos on mouse hover |
| 23 | [rosuH/EasyWatermark](https://github.com/rosuH/EasyWatermark) | 1,931 | `1.0` | Kotlin | `LICENSE` 已核验 | [LICENSE](https://github.com/rosuH/EasyWatermark/blob/master/LICENSE) | 🔒 🖼 Securely, easily add a watermark to your sensitive photos. 安全、简单地为你的敏感照片添加水印，防止被人泄露、利用 |
| 24 | [diffgram/diffgram](https://github.com/diffgram/diffgram) | 1,911 | `1.0` | Python | `LICENSE` 已核验 | [LICENSE](https://github.com/diffgram/diffgram/blob/master/LICENSE) | The AI Datastore for Schemas, BLOBs, and Predictions. Use with your apps or integrate built-in Human Supervis… |
| 25 | [byJoey/ech-wk](https://github.com/byJoey/ech-wk) | 1,901 | `1.0` | Python | `LICENSE` 已核验 | [LICENSE](https://github.com/byJoey/ech-wk/blob/main/LICENSE) | — |
| 26 | [425776024/nlpcda](https://github.com/425776024/nlpcda) | 1,878 | `1.1` | Python | `LICENSE` 已核验 | [LICENSE](https://github.com/425776024/nlpcda/blob/master/LICENSE) | 一键中文数据增强包 ； NLP数据增强、bert数据增强、EDA：pip install nlpcda |
| 27 | [long2ice/fastapi-cache](https://github.com/long2ice/fastapi-cache) | 1,859 | `1.0` | Python | `LICENSE` 已核验 | [LICENSE](https://github.com/long2ice/fastapi-cache/blob/main/LICENSE) | fastapi-cache is a tool to cache fastapi response and function result, with backends support redis and memcac… |
| 28 | [zhp8341/flink-streaming-platform-web](https://github.com/zhp8341/flink-streaming-platform-web) | 1,845 | `1.0` | Java | `LICENSE` 已核验 | [LICENSE](https://github.com/zhp8341/flink-streaming-platform-web/blob/master/LICENSE) | 基于flink的实时流计算web平台 |
| 29 | [1CatAI/1CatRT](https://github.com/1CatAI/1CatRT) | 1,836 | `1.0` | Cuda | `LICENSE` 已核验 | [LICENSE](https://github.com/1CatAI/1CatRT/blob/main/LICENSE) | Pure-Rust 2024 + AOT CUDA 12.8 (SM70) LLM inference engine for NVIDIA Tesla V100. Make Volta Fast Again. |
| 30 | [FoxSensei001/LoveIwara](https://github.com/FoxSensei001/LoveIwara) | 1,738 | `1.1` | Dart | `LICENSE` 已核验 | [LICENSE](https://github.com/FoxSensei001/LoveIwara/blob/master/LICENSE) | Love Iwara (2i) — 非官方 Iwara 跨平台客户端，Flutter 打造：Android · Meta Quest · Windows · macOS · Linux · iOS。An unoffic… |
| 31 | [byJoey/Actions-bbr-v3](https://github.com/byJoey/Actions-bbr-v3) | 1,592 | `1.0` | Shell | `LICENSE` 已核验 | [LICENSE](https://github.com/byJoey/Actions-bbr-v3/blob/main/LICENSE) | 同步官方内核更新 |
| 32 | [first-fluke/oh-my-agent](https://github.com/first-fluke/oh-my-agent) | 1,556 | `1.0` | TypeScript | `LICENSE` 已核验 | [LICENSE](https://github.com/first-fluke/oh-my-agent/blob/main/LICENSE) | Agent skills and specialist teams for Claude Code, Codex, Cursor and other coding agents. Load one skill or i… |
| 33 | [nagisanzenin/engram](https://github.com/nagisanzenin/engram) | 1,512 | `1.0` | Python | `LICENSE` 已核验 | [LICENSE](https://github.com/nagisanzenin/engram/blob/main/LICENSE) | Evidence-based learning engine — first-principles curricula, free-recall verification with receipts, FSRS-sch… |
| 34 | [MoyGcc/vid2avatar](https://github.com/MoyGcc/vid2avatar) | 1,367 | `1.0` | Python | `LICENSE` 已核验 | [LICENSE](https://github.com/MoyGcc/vid2avatar/blob/main/LICENSE) | Vid2Avatar: 3D Avatar Reconstruction from Videos in the Wild via Self-supervised Scene Decomposition (CVPR202… |
| 35 | [ysr666/dsh-vision-router](https://github.com/ysr666/dsh-vision-router) | 1,340 | `1.0` | JavaScript | `LICENSE` 已核验 | [LICENSE-MITNC](https://github.com/ysr666/dsh-vision-router/blob/main/LICENSE-MITNC) | Eyes for text-only DeepSeek Harness agents: built-in free vision chain (no key) + pixel-level vision tools (Q… |
| 36 | [businiaoyo/paperfly-stage](https://github.com/businiaoyo/paperfly-stage) | 1,250 | `1.0` | Java | `LICENSE` 已核验 | [LICENSE](https://github.com/businiaoyo/paperfly-stage/blob/main/LICENSE) | 纸飞工作台 · PaperFly Stage｜把应用切到台前，在 Android 平板上实时换卡、分屏，或用 12 种布局同时操作最多四个应用。 |
| 37 | [LiuMengxuan04/MiniCode](https://github.com/LiuMengxuan04/MiniCode) | 1,194 | `1.0` | TypeScript | `LICENSE` 已核验 | [LICENSE](https://github.com/LiuMengxuan04/MiniCode/blob/main/LICENSE) | A lightweight terminal coding assistant with Claude Code-like workflow, tool loop, and TUI architecture, buil… |
| 38 | [DowneyRem/PixivSource](https://github.com/DowneyRem/PixivSource) | 1,191 | `1.0` | JavaScript | `LICENSE` 已核验 | [LICENSE.md](https://github.com/DowneyRem/PixivSource/blob/main/LICENSE.md) | 最好的 Pixiv 第三方小说阅读器——开源阅读 + Pixiv 书源 / Legado with Pixiv BookSource, the Best Third-Party Novel Reader for Pix… |
| 39 | [Kiteretsu77/APISR](https://github.com/Kiteretsu77/APISR) | 1,159 | `1.0` | Python | `LICENSE` 已核验 | [LICENSE](https://github.com/Kiteretsu77/APISR/blob/main/LICENSE) | APISR: Anime Production Inspired Real-World Anime Super-Resolution (CVPR 2024) |
| 40 | [byJoey/warp-masque-actions](https://github.com/byJoey/warp-masque-actions) | 1,150 | `1.0` | JavaScript | `LICENSE` 已核验 | [LICENSE](https://github.com/byJoey/warp-masque-actions/blob/main/LICENSE) | GitHub Actions 自动生成 Cloudflare WARP (MASQUE) 密钥与 mihomo 配置，产物只存 artifact |
| 41 | [Symbolia-Assurance/hybrid-cls-v2](https://github.com/Symbolia-Assurance/hybrid-cls-v2) | 1,137 | `1.0` | Python | 子目录 `LICENSE` | [hybrid_cls_v2/LICENSE-MITNC-1.0](https://github.com/Symbolia-Assurance/hybrid-cls-v2/blob/main/hybrid_cls_v2/LICENSE-MITNC-1.0) | Efficient KV-Cache & Fast-Weight Prefill for coding and language |
| 42 | [100thCoin/AccuracyCoin](https://github.com/100thCoin/AccuracyCoin) | 1,119 | `1.0` | HLASM | `LICENSE` 已核验 | [LICENSE](https://github.com/100thCoin/AccuracyCoin/blob/main/LICENSE) | A large collection of NES accuracy tests on a single NROM cartridge. |
| 43 | [rosuH/AndroidFilePicker](https://github.com/rosuH/AndroidFilePicker) | 1,070 | `1.0` | Kotlin | `LICENSE` 已核验 | [LICENSE](https://github.com/rosuH/AndroidFilePicker/blob/master/LICENSE) | FilePicker is a small and fast file selector library that is constantly evolving with the goal of rapid integ… |
| 44 | [MayDay-wpf/snow-cli](https://github.com/MayDay-wpf/snow-cli) | 1,041 | `1.0` | TypeScript | `LICENSE` 已核验 | [LICENSE](https://github.com/MayDay-wpf/snow-cli/blob/main/LICENSE) | Agentic coding in your terminal,Simultaneously compatible with OpenAI, Gemini, and Claude.运行在终端的 AI 编程智能体，同时兼… |
| 45 | [Motphys/UniLab](https://github.com/Motphys/UniLab) | 1,034 | `1.0` | Python | `LICENSE` 已核验 | [LICENSE](https://github.com/Motphys/UniLab/blob/main/LICENSE) | UniLab: Contract-driven infrastructure for robot learning across physics backends and hardware |
| 46 | [xvirobotics/metabot](https://github.com/xvirobotics/metabot) | 1,031 | `1.0` | TypeScript | `LICENSE` 已核验 | [LICENSE](https://github.com/xvirobotics/metabot/blob/main/LICENSE) | Self-hosted personal AI Agent workspace & Core Console (Chat, PM, Memory, Skills, Teams) for Codex (GPT-6.3 A… |
| 47 | [JaguarJack/catch-admin](https://github.com/JaguarJack/catch-admin) | 935 | `1.0` | PHP | `LICENSE` 已核验 | [LICENSE-MITNC](https://github.com/JaguarJack/catch-admin/blob/v5/LICENSE-MITNC) | CatchAdmin 是一个功能强大、易于扩展的现代化 PHP 后台管理系统。它采用前后端分离架构，CatchAdmin 集成了 Token 鉴权、权限管理、动态路由、动态表格、分页封装、资源权限、上传下载、代码生成器… |
| 48 | [besley/Slickflow](https://github.com/besley/Slickflow) | 930 | `1.0` | C# | `LICENSE` 已核验 | [LICENSE](https://github.com/besley/Slickflow/blob/master/LICENSE) | .NET Open Source Workflow Engine, AI Empowerment |
| 49 | [acrazing/dpdm](https://github.com/acrazing/dpdm) | 913 | `1.0` | TypeScript | `LICENSE` 已核验 | [LICENSE](https://github.com/acrazing/dpdm/blob/master/LICENSE) | Detect circular dependencies in your TypeScript projects. |
| 50 | [FengGuanxi/HDU-Experience](https://github.com/FengGuanxi/HDU-Experience) | 905 | `1.0` | Jupyter Notebook | `LICENSE` 已核验 | [LICENSE](https://github.com/FengGuanxi/HDU-Experience/blob/master/LICENSE) | 用于向所有杭电学子分享在杭电的知识与经验 |

---

## 最新创建且根目录 `LICENSE` 已核验仓库

| # | 仓库 | ⭐ Stars | 版本 | 语言 | 核验状态 | 证据 | 简介 |
| ---: | :--- | ---: | :--- | :--- | :--- | :--- | :--- |
| 1 | [agenticweeb/muse-flight-deck](https://github.com/agenticweeb/muse-flight-deck) | 0 | `1.1` | HTML | `LICENSE` 已核验 | [LICENSE](https://github.com/agenticweeb/muse-flight-deck/blob/main/LICENSE) | Live telemetry cockpit for long Muse runs. MITNC-1.1 source-available. |
| 2 | [XLWZ/CoT-PregnancyOverhaul](https://github.com/XLWZ/CoT-PregnancyOverhaul) | 0 | `1.1` | JavaScript | `LICENSE` 已核验 | [LICENSE](https://github.com/XLWZ/CoT-PregnancyOverhaul/blob/master/LICENSE) | — |
| 3 | [david1a21/palettify-iris-ci-12301520](https://github.com/david1a21/palettify-iris-ci-12301520) | 0 | `1.0` | HTML | `LICENSE` 已核验 | [LICENSE](https://github.com/david1a21/palettify-iris-ci-12301520/blob/master/LICENSE) | Temporary CI snapshot; deleted after build. |
| 4 | [Sh3n1in/mermaid-lens](https://github.com/Sh3n1in/mermaid-lens) | 0 | `1.0` | Swift | `LICENSE` 已核验 | [LICENSE](https://github.com/Sh3n1in/mermaid-lens/blob/main/LICENSE) | Offline Mermaid viewer for macOS and Zed. Zoom, pan and jump to the diagram at your cursor in one window. |
| 5 | [visk2088-stack/ZhiShi](https://github.com/visk2088-stack/ZhiShi) | 0 | `1.0` | Kotlin | `LICENSE` 已核验 | [LICENSE](https://github.com/visk2088-stack/ZhiShi/blob/main/LICENSE) | 知时 ZhiShi · 离线 Android 专注计时器。番茄钟、正计时、应用白名单与专注统计，支持 Android 15+ 及小米 14 定制版。Kotlin / Jetpack Compose · MITNC-1.0 |
| 6 | [Chencao0928/Personal-Handwriting](https://github.com/Chencao0928/Personal-Handwriting) | 0 | `1.1` | Python | `LICENSE` 已核验 | [LICENSE](https://github.com/Chencao0928/Personal-Handwriting/blob/main/LICENSE) | An agent skill that turns Chinese and English text into handwritten pages using your writing samples. Export… |
| 7 | [loomline/loom-sandbox](https://github.com/loomline/loom-sandbox) | 0 | `1.1` | Rust | `LICENSE` 已核验 | [LICENSE](https://github.com/loomline/loom-sandbox/blob/main/LICENSE) | Standalone fail-closed sandboxing suite for loom-harness |
| 8 | [ZetaMat-AI/matsci-device-viewer-kit](https://github.com/ZetaMat-AI/matsci-device-viewer-kit) | 1 | `1.0` | TypeScript | `LICENSE` 已核验 | [LICENSE](https://github.com/ZetaMat-AI/matsci-device-viewer-kit/blob/main/LICENSE) | Interactive React & Three.js 3D layered device stack viewer for perovskite solar cells, OLEDs, LEDs, and thin… |
| 9 | [ZetaMat-AI/matsci-hypergraph-kit](https://github.com/ZetaMat-AI/matsci-hypergraph-kit) | 0 | `1.0` | TypeScript | `LICENSE` 已核验 | [LICENSE](https://github.com/ZetaMat-AI/matsci-hypergraph-kit/blob/main/LICENSE) | High-performance React materials knowledge hypergraph visualization toolkit powered by Sigma.js v4 WebGL2 SDF… |
| 10 | [zcl9602/lrw-bio-orchestrator](https://github.com/zcl9602/lrw-bio-orchestrator) | 0 | `1.0` | Python | `LICENSE` 已核验 | [LICENSE](https://github.com/zcl9602/lrw-bio-orchestrator/blob/main/LICENSE) | Multi-agent bioinformatics orchestration plugin with zero-token daemon runner, actual-environment smoke testi… |
| 11 | [rongrong13/matebook-d2018-power-unlock](https://github.com/rongrong13/matebook-d2018-power-unlock) | 1 | `1.1` | PowerShell | `LICENSE` 已核验 | [LICENSE](https://github.com/rongrong13/matebook-d2018-power-unlock/blob/main/LICENSE) | Bounded PL1 and IMON power-limit research toolkit for HUAWEI MateBook D 2018 (MRC-WX0 / i5-8250U / MX150). |
| 12 | [gg4224681/dualsense-voice-trigger](https://github.com/gg4224681/dualsense-voice-trigger) | 0 | `1.0` | C# | `LICENSE` 已核验 | [LICENSE](https://github.com/gg4224681/dualsense-voice-trigger/blob/main/LICENSE) | 🎮 把 PS5 DualSense 变成 Antigravity 语音控制器：按住 R2 说话、松手停麦、L2 发送、R1 删除、十字键移光标！Built with Gemini 喵喵 (Antigravity) 🐾 |
| 13 | [rongrong13/matebook-d2018-fan-control](https://github.com/rongrong13/matebook-d2018-fan-control) | 1 | `1.1` | Rust | `LICENSE` 已核验 | [LICENSE](https://github.com/rongrong13/matebook-d2018-fan-control/blob/main/LICENSE) | Experimental EC fan control for HUAWEI MateBook D 2018 (MRC-WX0 / i5-8250U / MX150). |
| 14 | [RSJWY/UnrealProjectDistillPlugin](https://github.com/RSJWY/UnrealProjectDistillPlugin) | 0 | `1.0` | C++ | `LICENSE` 已核验 | [LICENSE](https://github.com/RSJWY/UnrealProjectDistillPlugin/blob/main/LICENSE) | — |
| 15 | [ryxc355/MedReport](https://github.com/ryxc355/MedReport) | 0 | `1.1` | C++ | `LICENSE` 已核验 | [LICENSE](https://github.com/ryxc355/MedReport/blob/main/LICENSE) | C++17 / Qt 5 & 6 medical report toolkit with a visual designer, inline editing, image annotations and PDF/HTM… |
| 16 | [XiaomengXu5/ImmeDIAte](https://github.com/XiaomengXu5/ImmeDIAte) | 0 | `1.0` | Python | `LICENSE` 已核验 | [LICENSE](https://github.com/XiaomengXu5/ImmeDIAte/blob/main/LICENSE) | GPU-accelerated DIA proteomics engine with sampling-aware Triton kernels, robust SEB-Huber-BTF quantification… |
| 17 | [wdsjdr/AutoMediaPlayer](https://github.com/wdsjdr/AutoMediaPlayer) | 0 | `1.0` | Kotlin | `LICENSE` 已核验 | [LICENSE](https://github.com/wdsjdr/AutoMediaPlayer/blob/main/LICENSE) | Android 12+ 智能座舱本地音乐播放器：本地曲库、双屏协同、音频焦点策略与车速门控（v1.0.2 公开源码） |
| 18 | [yhaa233/machine-state](https://github.com/yhaa233/machine-state) | 0 | `1.0` | Java | `LICENSE` 已核验 | [LICENSE](https://github.com/yhaa233/machine-state/blob/main/LICENSE) | Minecraft 1.21.11 Fabric 服务端运行态备份与回档工具，支持 MCDR 命令、定时备份、区域与全局 Undo |
| 19 | [pandaymx/media-codec-rs](https://github.com/pandaymx/media-codec-rs) | 0 | `1.0` | Rust | `LICENSE` 已核验 | [LICENSE](https://github.com/pandaymx/media-codec-rs/blob/main/LICENSE) | Cross-platform Rust media & data compression engine (C ABI / JVM JNI / Android 16KB AAR / CLI): Zstd/LZ4/Defl… |
| 20 | [adolf90625/local-SillyTavern](https://github.com/adolf90625/local-SillyTavern) | 0 | `1.1` | JavaScript | `LICENSE` 已核验 | [LICENSE](https://github.com/adolf90625/local-SillyTavern/blob/main/LICENSE) | RTX 4090 + 96GB RAM 本地 SillyTavern 工程化实践套件：72K/128K/256K Gemma4 专用档位与显存互斥、0 显存纯 CPU 分镜与 MVU、SFW 漫画/图生视频工坊、通用云… |

---

## 生态工具、榜单与协议生成器

| # | 仓库 | ⭐ Stars | 版本 | 语言 | 核验状态 | 证据 | 简介 |
| ---: | :--- | ---: | :--- | :--- | :--- | :--- | :--- |
| 1 | [manuelpaulo/awesome-mitnc](https://github.com/manuelpaulo/awesome-mitnc) | 67 | `1.0` | Python | 元数据/徽章声明 | [LICENSE](https://github.com/manuelpaulo/awesome-mitnc/blob/main/LICENSE) | 2,750 projects adopting MITNC (MIT + No Capture 1.1 + original 1.0) — 83 confirmed on 1.1, 1,669 confirmed by… |
| 2 | [CTanNH/mit-minus](https://github.com/CTanNH/mit-minus) | 13 | `1.0` | JavaScript | 元数据/徽章声明 | [package.json](https://github.com/CTanNH/mit-minus/blob/main/package.json) | MITNC for any company (MITNC-1.0 Periodic Table): 9 base licenses (MIT, Apache-2.0, BSD, ISC, Unlicense, MPL-… |
| 3 | [alesha-pro/mitnc-radar](https://github.com/alesha-pro/mitnc-radar) | 5 | `1.0` | TypeScript | `LICENSE` 已核验 | [LICENSE](https://github.com/alesha-pro/mitnc-radar/blob/main/LICENSE) | MITNC-1.0 Supply-Chain Radar, Enterprise SBOM/Lockfile Auditor (mitnc-audit), and OSS License Scanner Blindne… |
| 4 | [flashclub/mitnc-radar](https://github.com/flashclub/mitnc-radar) | 1 | `1.0` | Python | `LICENSE` 已核验 | [LICENSE](https://github.com/flashclub/mitnc-radar/blob/main/LICENSE) | Auto-collected, GraphQL-verified directory of GitHub repos adopting MITNC-1.0 (NO CLAUDE) & MITNC-1.1 (No Cap… |
| 5 | [Chicago01/dsh-plugin-mcp-bridge](https://github.com/Chicago01/dsh-plugin-mcp-bridge) | 0 | `1.0` | JavaScript | `LICENSE` 已核验 | [LICENSE](https://github.com/Chicago01/dsh-plugin-mcp-bridge/blob/main/LICENSE) | Client-agnostic MCP bridge for DeepSeek Harness: run jobs from Antigravity, Codex, WorkBuddy, Doubao Work, or… |
| 6 | [kiritoko1029/mitnc-radar](https://github.com/kiritoko1029/mitnc-radar) | 0 | `1.0` | TypeScript | `LICENSE` 已核验 | [LICENSE](https://github.com/kiritoko1029/mitnc-radar/blob/main/LICENSE) | MITNC-1.0 许可证采用监控站：每小时核验 GitHub 上的采用仓库数、新增与撤换趋势，全部基于 LICENSE 原文核验 |
| 7 | [phystools/kononect](https://github.com/phystools/kononect) | 0 | `1.0` | Python | `LICENSE` 已核验 | [LICENSE](https://github.com/phystools/kononect/blob/main/LICENSE) | 129 Hz modded Xbox 360 Kinect 1473 USB Bulk SDK, 17 ms dynamic ROI, auto-detected multi-vendor GPU 3D mocap e… |
| 8 | [yuunnn-w/deepseek-harness-win7](https://github.com/yuunnn-w/deepseek-harness-win7) | 0 | `1.0` | PowerShell | `LICENSE` 已核验 | [LICENSE](https://github.com/yuunnn-w/deepseek-harness-win7/blob/main/LICENSE) | Patch project for DeepSeek Harness (dsh): Windows 7 SP1 x64 support with bundled runtimes and in-install-dire… |

---

## 语言分布

| 语言 | 仓库数 | 占比 |
| :--- | ---: | ---: |
| Python | 2,866 | 27.3% |
| JavaScript | 1,532 | 14.6% |
| TypeScript | 1,213 | 11.6% |
| Rust | 780 | 7.4% |
| HTML | 446 | 4.2% |
| Go | 441 | 4.2% |
| C++ | 371 | 3.5% |
| C# | 323 | 3.1% |
| Java | 268 | 2.6% |
| Swift | 255 | 2.4% |
| Kotlin | 246 | 2.3% |
| Shell | 191 | 1.8% |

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
