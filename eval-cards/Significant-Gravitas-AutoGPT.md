# Significant-Gravitas/AutoGPT — Eval Card

> 数据快照：2026-05-10
> 仓库：https://github.com/Significant-Gravitas/AutoGPT

## Maintenance（维护）

| 指标 | 值 |
|---|---|
| 最后 push | 2026-05-10 |
| 仓库创建 | 2023-03-16 |
| Commits 30d / 90d / 365d / total | 184 / 671 / 1835 / 8522 |
| 总 releases | 103 |
| 最近 release | autogpt-platform-beta-v0.6.59 @ 2026-05-07 |
| Issue 首次人类响应中位 / 均值 | 29.7h / 79.0h（n=13） |
| 近 50 issue 中无人类响应数 | 37/50 |
| PR merge 中位 / 均值 | 2.5h / 9.2h（n=50） |
| Top 3 / Top 10 contributor 占比 | 36.0% / 72.3% |

## Code Substance（实质）

| 指标 | 值 |
|---|---|
| 仓库大小 | 555.3 MB |
| 主语言 | Python |
| 顶层结构 | .agents, .branchlet.json, .claude, .deepsource.toml, .dockerignore, .gitattributes, .github, .gitignore, .gitleaks.toml, .nvmrc, .pr_agent.toml, .pre-commit-config.yaml, .secrets.baseline, .vscode, AGENTS.md... |
| 顶层 tests/ 目录 | ❌（可能在子目录） |
| CI workflows | 30 个 |
| README 长度 | 11844 字节 |
| 初始 commit | 2023-03-16, 10行 / 1文件 |
| 初始 commit message | `Initial prompt.` |

## Adoption（采用）

### 关注度（heat）

| 指标 | 值 |
|---|---|
| Stars | 184,127 |
| Forks | 46,238 |
| Watchers | 1,531 |
| Watchers/Stars | 0.83% |
| Forks/Stars | 25.11% |

### 下载与采用数据源（多源加权）

| 来源 | 权重 | 状态 | 数据 | downloads/star/week |
|---|---|---|---|---|
| Docker Hub (significantgravitas/auto-gpt) | 0.6 | ✅ | 183,385 cumulative pulls | N/A (累计) |
| GitHub Releases | 0.5 | ⚪ 无 release 资产 | - | - |
| GitHub Clone count | 0.0 | ⚠️ 不可获取 | 公共 API 不开放（仅管理员） | - |

**采用密度档位**：Critical  
**说明**：无可衡量的下载/安装数据，仅依赖 star/fork 的关注度信号

## Community（社区）

| 指标 | 值 |
|---|---|
| Mentionable users (含 bot) | 795 |
| Top 5 human contributors | Pwuts(895), majdyz(870), Swiftyos(518), Torantulino(481), waynehamadi(457) |
| Bot contributors (已剔除) | Auto-GPT-Bot(1076), dependabot[bot](179), seer-by-sentry[bot](17) |

> 上面的 Top 3 / Top 10 占比已基于剔除 bot 后的 human contributors 计算。

### v2 Outcome 信号（工程闭环 + 真实使用）

| 指标 | 值 | v2 触发 |
|---|---|---|
| PR 外部 review/comment 比例 | 44/50 review · 50/50 comment (100% 任一) | ✅ |
| Issue 真实使用关键词命中 | 21/50 (42%)：production=8, company_use=1, deploy=7, integrate=15 | ✅ |
| Issue 低质量（how-to-install 类） | 0/50 (0%) | |

> 关键词类别：production · company_use · deploy · integrate · incident

### 下游引用信号（GitHub 代码搜索）

| 查询 | 命中文件数 |
|---|---|
| README mentions of "AutoGPT" | 4,960 |

> 来源：GitHub Search API (`/search/code`)。计数为含查询字符串的代码文件数，含真实使用与教程/示例。

## Differentiation & Trajectory

> 留给人工/agent 主观判断（采样 README、issues、竞品对比）。

## 你的评分（待填）

4 档：**Strong / OK / Weak / Critical**

| 维度 | 评分 | 一句话理由 |
|---|---|---|
| Maintenance | Weak | 37/50 issue 无人类响应（最差）；剔除 bot 后 Top3 36% 看似健康，但贡献者自动化痕迹重 |
| Code Substance | Weak | 顶层无 tests、初始 commit 仅 10 行（"Initial prompt."）、项目从 scripted agent 转向 platform，目录结构散乱 |
| Adoption | Weak | 无 PyPI；Docker 18.3 万累计 pulls（与 184k stars 接近 1:1，与同期 langchain README 引用 10 万 vs 4960 差距 20 倍）；下游引用规模严重不匹配关注度 |
| Community | Weak | 仅 795 mentionable users（远低于规模相仿项目）；首贡献者 Auto-GPT-Bot 1076 commits 已剔除，但说明项目高度依赖自动化 |
| Differentiation |  |  |
| Trajectory（修正） | - | 已从原始 agent 概念漂移到 platform 产品，原愿景失焦 |

**总评**（Healthy / Promising / Risky / Avoid）：Risky

**核心理由（≤2 句）**：史上最高 star 但下游引用规模仅同代项目 1/20，工程与采用严重不匹配；已偏离原始定位转型 platform。
