# AntonOsika/gpt-engineer — Eval Card

> 数据快照：2026-05-10
> 仓库：https://github.com/AntonOsika/gpt-engineer
> ⚠️ **ARCHIVED** — 仓库已归档

## Maintenance（维护）

| 指标 | 值 |
|---|---|
| 最后 push | 2025-05-14 |
| 仓库创建 | 2023-04-29 |
| Commits 30d / 90d / 365d / total | 0 / 0 / 0 / 1648 |
| 总 releases | 21 |
| 最近 release | v0.3.1 @ 2024-06-06 |
| Issue 首次人类响应中位 / 均值 | 13.0h / 49.6h（n=42） |
| 近 50 issue 中无人类响应数 | 8/50 |
| PR merge 中位 / 均值 | 0.3h / 77.3h（n=50） |
| Top 3 / Top 10 contributor 占比 | 54.1% / 82.2% |

## Code Substance（实质）

| 指标 | 值 |
|---|---|
| 仓库大小 | 20.0 MB |
| 主语言 | Python |
| 顶层结构 | .dockerignore, .env.template, .github, .gitignore, .pre-commit-config.yaml, .readthedocs.yaml, Acknowledgements.md, DISCLAIMER.md, GOVERNANCE.md, LICENSE, MANIFEST.in, Makefile, README.md, ROADMAP.md, TERMS_OF_USE.md... |
| 顶层 tests/ 目录 | ✅ |
| CI workflows | 4 个 |
| README 长度 | 7857 字节 |
| 初始 commit | 2023-04-29, 1行 / 1文件 |
| 初始 commit message | `first commit` |

## Adoption（采用）

### 关注度（heat）

| 指标 | 值 |
|---|---|
| Stars | 55,217 |
| Forks | 7,329 |
| Watchers | 527 |
| Watchers/Stars | 0.95% |
| Forks/Stars | 13.27% |

### 下载与采用数据源（多源加权）

| 来源 | 权重 | 状态 | 数据 | downloads/star/week |
|---|---|---|---|---|
| PyPI (gpt-engineer) | 1.0 | ❌ N/A | 未找到包 | - |
| GitHub Releases | 0.5 | ⚪ 无 release 资产 | - | - |
| GitHub Clone count | 0.0 | ⚠️ 不可获取 | 公共 API 不开放（仅管理员） | - |

**采用密度档位**：Critical  
**说明**：无可衡量的下载/安装数据，仅依赖 star/fork 的关注度信号

## Community（社区）

| 指标 | 值 |
|---|---|
| Mentionable users (含 bot) | 103 |
| Top 5 human contributors | ATheorell(420), AntonOsika(293), similato87(144), TheoMcCabe(127), captivus(96) |
| Bot contributors (已剔除) | sweep-ai-deprecated[bot](6), dependabot[bot](2) |

> 上面的 Top 3 / Top 10 占比已基于剔除 bot 后的 human contributors 计算。

### v2 Outcome 信号（工程闭环 + 真实使用）

| 指标 | 值 | v2 触发 |
|---|---|---|
| PR 外部 review/comment 比例 | 15/50 review · 18/50 comment (36% 任一) | ✅ |
| Issue 真实使用关键词命中 | 6/50 (12%)：company_use=1, deploy=1, integrate=3, incident=1 | ✅ |
| Issue 低质量（how-to-install 类） | 1/50 (2%) | |

> 关键词类别：production · company_use · deploy · integrate · incident

### 下游引用信号（GitHub 代码搜索）

| 查询 | 命中文件数 |
|---|---|
| Python `from gpt_engineer` | 314 |
| README mentions of "gpt-engineer" | 776 |

> 来源：GitHub Search API (`/search/code`)。计数为含查询字符串的代码文件数，含真实使用与教程/示例。

## Differentiation & Trajectory

> 留给人工/agent 主观判断（采样 README、issues、竞品对比）。

## 你的评分（待填）

4 档：**Strong / OK / Weak / Critical**

| 维度 | 评分 | 一句话理由 |
|---|---|---|
| Maintenance | Critical | 整整 365 天 0 commits、最后 push 2025-05-14、最后 release v0.3.1 已 2024-06，明确停滞 |
| Code Substance | OK | 1648 commits 与 21 releases 历史完整，但已无新工程活动 |
| Adoption | Weak | PyPI 周下载 299（≈0 dl/★/wk），314 `from gpt_engineer` + 776 README，反映历史采用 |
| Community | Weak | 仅 103 mentionable users、Top3 54.1%，停止维护后社区已散 |
| Differentiation |  |  |
| Trajectory（修正） | - | 整整一年无新 commit，从早期热门转向遗弃 |

**总评**（Healthy / Promising / Risky / Avoid）：Avoid

**核心理由（≤2 句）**：2023 年代码生成 agent 早期标杆，但已停止维护一整年；现有功能可能仍可用，但无未来路径，不建议新项目采用。
