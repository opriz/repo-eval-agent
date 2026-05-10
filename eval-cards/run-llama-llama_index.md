# run-llama/llama_index — Eval Card

> 数据快照：2026-05-10
> 仓库：https://github.com/run-llama/llama_index

## Maintenance（维护）

| 指标 | 值 |
|---|---|
| 最后 push | 2026-05-09 |
| 仓库创建 | 2022-11-02 |
| Commits 30d / 90d / 365d / total | 33 / 297 / 1352 / 7768 |
| 总 releases | 493 |
| 最近 release | v0.14.21 @ 2026-04-21 |
| Issue 首次人类响应中位 / 均值 | 29.1h / 60.5h（n=22） |
| 近 50 issue 中无人类响应数 | 28/50 |
| PR merge 中位 / 均值 | 15.4h / 85.4h（n=50） |
| Top 3 / Top 10 contributor 占比 | 54.4% / 72.9% |

## Code Substance（实质）

| 指标 | 值 |
|---|---|
| 仓库大小 | 437.5 MB |
| 主语言 | Python |
| 顶层结构 | .github, .gitignore, .pre-commit-config.yaml, .readthedocs.yaml, CHANGELOG.md, CITATION.cff, CODE_OF_CONDUCT.md, CONTRIBUTING.md, LICENSE, Makefile, README.md, RELEASE_HEAD.md, SECURITY.md, STALE.md, docs.config.mjs... |
| 顶层 tests/ 目录 | ❌（可能在子目录） |
| CI workflows | 14 个 |
| README 长度 | 13365 字节 |
| 初始 commit | 2022-11-02, 1行 / 1文件 |
| 初始 commit message | `first commit` |

## Adoption（采用）

### 关注度（heat）

| 指标 | 值 |
|---|---|
| Stars | 49,275 |
| Forks | 7,377 |
| Watchers | 273 |
| Watchers/Stars | 0.55% |
| Forks/Stars | 14.97% |

### 下载与采用数据源（多源加权）

| 来源 | 权重 | 状态 | 数据 | downloads/star/week |
|---|---|---|---|---|
| PyPI (llama-index) | 1.0 | ✅ | 2,786,927 weekly | 56.6 |
| GitHub Releases (recent 5) | 0.5 | ✅ | 82 downloads | N/A (一次性) |
| GitHub Clone count | 0.0 | ⚠️ 不可获取 | 公共 API 不开放（仅管理员） | - |

**采用密度档位**：OK  
**说明**：加权 downloads/star/week ≈ 56.6（参与计算的源权重和 = 1.0）

## Community（社区）

| 指标 | 值 |
|---|---|
| Mentionable users (含 bot) | 1,862 |
| Top 5 human contributors | logan-markewich(1280), jerryjliu(922), Disiok(210), nerdai(169), masci(157) |
| Bot contributors (已剔除) | dependabot[bot](473), github-actions[bot](18) |

> 上面的 Top 3 / Top 10 占比已基于剔除 bot 后的 human contributors 计算。

### v2 Outcome 信号（工程闭环 + 真实使用）

| 指标 | 值 | v2 触发 |
|---|---|---|
| PR 外部 review/comment 比例 | 21/50 review · 7/50 comment (42% 任一) | ✅ |
| Issue 真实使用关键词命中 | 27/50 (54%)：production=5, company_use=3, deploy=2, integrate=19, incident=4 | ✅ |
| Issue 低质量（how-to-install 类） | 0/50 (0%) | |

> 关键词类别：production · company_use · deploy · integrate · incident

### 下游引用信号（GitHub 代码搜索）

| 查询 | 命中文件数 |
|---|---|
| Python `from llama_index` | 5,500 |
| README mentions of "llama_index" | 3,304 |

> 来源：GitHub Search API (`/search/code`)。计数为含查询字符串的代码文件数，含真实使用与教程/示例。

## Differentiation & Trajectory

> 留给人工/agent 主观判断（采样 README、issues、竞品对比）。

## 你的评分（待填）

4 档：**Strong / OK / Weak / Critical**

| 维度 | 评分 | 一句话理由 |
|---|---|---|
| Maintenance | Weak | 30d 仅 33 commit vs 90d 297（明显减速），PR 合并均值 85h、Issue 中位 29h |
| Code Substance | OK | 14 CI workflows、有 STALE.md 等治理文件，但顶层无 tests，工程化中等 |
| Adoption | OK | PyPI 56.6 dl/★/wk + 5,500 `from llama_index` + 3,304 README 引用 |
| Community | OK | 1862 mentionable users 基数不错，Top3 54.4% 偏集中（去 bot 后 logan-markewich + jerryjliu 主导） |
| Differentiation |  |  |
| Trajectory（修正） | - | 近 30 天 commit 仅占 90 天的 11%，明显减速；PR merge 时长拉长 |

**总评**（Healthy / Promising / Risky / Avoid）：Risky

**核心理由（≤2 句）**：用量基础尚可，但近期 commit 与 PR 节奏明显减速，呈现从一线退到二线的趋势。
