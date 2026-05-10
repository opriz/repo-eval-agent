# TransformerOptimus/SuperAGI — Eval Card

> 数据快照：2026-05-10
> 仓库：https://github.com/TransformerOptimus/SuperAGI

## Maintenance（维护）

| 指标 | 值 |
|---|---|
| 最后 push | 2025-01-22 |
| 仓库创建 | 2023-05-13 |
| Commits 30d / 90d / 365d / total | 0 / 0 / 0 / 2342 |
| 总 releases | 14 |
| 最近 release | v0.0.14 @ 2024-01-12 |
| Issue 首次人类响应中位 / 均值 | 117.9h / 223.6h（n=23） |
| 近 50 issue 中无人类响应数 | 27/50 |
| PR merge 中位 / 均值 | 0.4h / 268.8h（n=50） |
| Top 3 / Top 10 contributor 占比 | 40.2% / 78.8% |

## Code Substance（实质）

| 指标 | 值 |
|---|---|
| 仓库大小 | 62.0 MB |
| 主语言 | Python |
| 顶层结构 | .do, .dockerignore, .gitattributes, .github, .gitignore, .pre-commit-config.yaml, CODE_OF_CONDUCT.md, CONTRIBUTING.md, Dockerfile, Dockerfile-gpu, DockerfileCelery, DockerfileRedis, LICENSE, README.MD, alembic.ini... |
| 顶层 tests/ 目录 | ✅ |
| CI workflows | 2 个 |
| 初始 commit | 2023-05-16, 488行 / 20文件 |
| 初始 commit message | `Initial code structure` |

## Adoption（采用）

### 关注度（heat）

| 指标 | 值 |
|---|---|
| Stars | 17,512 |
| Forks | 2,208 |
| Watchers | 175 |
| Watchers/Stars | 1.00% |
| Forks/Stars | 12.61% |

### 下载与采用数据源（多源加权）

| 来源 | 权重 | 状态 | 数据 | downloads/star/week |
|---|---|---|---|---|
| GitHub Releases | 0.5 | ⚪ 无 release 资产 | - | - |
| GitHub Clone count | 0.0 | ⚠️ 不可获取 | 公共 API 不开放（仅管理员） | - |

**采用密度档位**：Critical  
**说明**：无可衡量的下载/安装数据，仅依赖 star/fork 的关注度信号

## Community（社区）

| 指标 | 值 |
|---|---|
| Mentionable users (含 bot) | 67 |
| Top 5 human contributors | mukundans89(279), NishantBorthakur(260), Fluder-Paradyne(252), luciferlinx101(248), namansleeps2(107) |

> 上面的 Top 3 / Top 10 占比已基于剔除 bot 后的 human contributors 计算。

### v2 Outcome 信号（工程闭环 + 真实使用）

| 指标 | 值 | v2 触发 |
|---|---|---|
| PR 外部 review/comment 比例 | 46/50 review · 10/50 comment (92% 任一) | ✅ |
| Issue 真实使用关键词命中 | 3/50 (6%)：deploy=3 | ✅ |
| Issue 低质量（how-to-install 类） | 0/50 (0%) | |

> 关键词类别：production · company_use · deploy · integrate · incident

### 下游引用信号（GitHub 代码搜索）

| 查询 | 命中文件数 |
|---|---|
| README mentions of "SuperAGI" | 404 |

> 来源：GitHub Search API (`/search/code`)。计数为含查询字符串的代码文件数，含真实使用与教程/示例。

## Differentiation & Trajectory

> 留给人工/agent 主观判断（采样 README、issues、竞品对比）。

## 你的评分（待填）

4 档：**Strong / OK / Weak / Critical**

| 维度 | 评分 | 一句话理由 |
|---|---|---|
| Maintenance | Critical | 365d 0 commits、最后 push 2025-01-22、最后 release v0.0.14 @ 2024-01，停滞 16 个月 |
| Code Substance | Weak | 历史 2342 commits 与 14 releases 看似有规模，但停止维护后功能未跟进 |
| Adoption | Critical | 无 PyPI 包；404 README 引用最少；无可衡量的真实采用数据 |
| Community | Critical | 仅 67 mentionable users（候选最少），停滞后社区彻底解散 |
| Differentiation |  |  |
| Trajectory（修正） | - | 长期停滞，星标停在 17.5k 不再增长 |

**总评**（Healthy / Promising / Risky / Avoid）：Avoid

**核心理由（≤2 句）**：2023 年中"all-in-one autonomous agent"产品概念，已停滞 16 个月、社区解散；典型的早期 hype 失败案例。
