# crewAIInc/crewAI — Eval Card

> 数据快照：2026-05-10
> 仓库：https://github.com/crewAIInc/crewAI

## Maintenance（维护）

| 指标 | 值 |
|---|---|
| 最后 push | 2026-05-09 |
| 仓库创建 | 2023-10-27 |
| Commits 30d / 90d / 365d / total | 152 / 424 / 977 / 2391 |
| 总 releases | 187 |
| 最近 release | 1.14.5a4 @ 2026-05-08 |
| Issue 首次人类响应中位 / 均值 | 6.6h / 30.7h（n=28） |
| 近 50 issue 中无人类响应数 | 22/50 |
| PR merge 中位 / 均值 | 0.2h / 4.8h（n=50） |
| Top 3 / Top 10 contributor 占比 | 58.2% / 84.6% |

## Code Substance（实质）

| 指标 | 值 |
|---|---|
| 仓库大小 | 227.0 MB |
| 主语言 | Python |
| 顶层结构 | .editorconfig, .env.test, .github, .gitignore, .pre-commit-config.yaml, .python-version, LICENSE, README.md, conftest.py, docs, lib, pyproject.toml, uv.lock |
| 顶层 tests/ 目录 | ❌（可能在子目录） |
| CI workflows | 14 个 |
| README 长度 | 34984 字节 |
| 初始 commit | 2023-10-27, 1行 / 1文件 |
| 初始 commit message | `first commit` |

## Adoption（采用）

### 关注度（heat）

| 指标 | 值 |
|---|---|
| Stars | 51,046 |
| Forks | 7,055 |
| Watchers | 366 |
| Watchers/Stars | 0.72% |
| Forks/Stars | 13.82% |

### 下载与采用数据源（多源加权）

| 来源 | 权重 | 状态 | 数据 | downloads/star/week |
|---|---|---|---|---|
| PyPI (crewai) | 1.0 | ✅ | 2,004,252 weekly | 39.3 |
| GitHub Releases | 0.5 | ⚪ 无 release 资产 | - | - |
| GitHub Clone count | 0.0 | ⚠️ 不可获取 | 公共 API 不开放（仅管理员） | - |

**采用密度档位**：OK  
**说明**：加权 downloads/star/week ≈ 39.3（参与计算的源权重和 = 1.0）

## Community（社区）

| 指标 | 值 |
|---|---|
| Mentionable users (含 bot) | 323 |
| Top 5 human contributors | joaomdmoura(581), greysonlalonde(455), lorenzejay(204), bhancockio(145), lucasgomide(136) |
| Bot contributors (已剔除) | devin-ai-integration[bot](45), dependabot[bot](6) |

> 上面的 Top 3 / Top 10 占比已基于剔除 bot 后的 human contributors 计算。

### v2 Outcome 信号（工程闭环 + 真实使用）

| 指标 | 值 | v2 触发 |
|---|---|---|
| PR 外部 review/comment 比例 | 50/50 review · 11/50 comment (100% 任一) | ✅ |
| Issue 真实使用关键词命中 | 32/50 (64%)：production=14, deploy=9, integrate=23, incident=4 | ✅ |
| Issue 低质量（how-to-install 类） | 0/50 (0%) | |

> 关键词类别：production · company_use · deploy · integrate · incident

### 下游引用信号（GitHub 代码搜索）

| 查询 | 命中文件数 |
|---|---|
| Python `from crewai` | 4,096 |
| README mentions of "crewAI" | 12,976 |

> 来源：GitHub Search API (`/search/code`)。计数为含查询字符串的代码文件数，含真实使用与教程/示例。

## Differentiation & Trajectory

> 留给人工/agent 主观判断（采样 README、issues、竞品对比）。

## 你的评分（待填）

4 档：**Strong / OK / Weak / Critical**

| 维度 | 评分 | 一句话理由 |
|---|---|---|
| Maintenance | OK | 30d/90d commit 比例稳定、Issue 6.6h 中位响应不错；PR 0.2h 中位偏快暗示内部自动合并、Top3 58.2% 偏集中 |
| Code Substance | OK | uv.lock + 14 CI workflows 现代化，但顶层无 tests、README 35k 篇幅偏营销 |
| Adoption | OK | PyPI 39.3 dl/★/wk + 4,096 `from crewai` + 12,976 README 引用，760 万月下载稳定 |
| Community | Weak | 仅 323 mentionable users（候选最少）+ Top3 58.2% 公司主导，开放社区基础薄 |
| Differentiation |  |  |
| Trajectory（修正） | 0 | commit 节奏稳定无明显涨跌 |

**总评**（Healthy / Promising / Risky / Avoid）：Promising

**核心理由（≤2 句）**：真实采用稳定增长，但社区基础薄、贡献者高度集中，更像由公司推动的产品而非开放生态。
