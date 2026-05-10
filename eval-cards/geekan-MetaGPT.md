# geekan/MetaGPT — Eval Card

> 数据快照：2026-05-10
> 仓库：https://github.com/geekan/MetaGPT

## Maintenance（维护）

| 指标 | 值 |
|---|---|
| 最后 push | 2026-01-21 |
| 仓库创建 | 2023-06-30 |
| Commits 30d / 90d / 365d / total | 0 / 0 / 14 / 6367 |
| 总 releases | 22 |
| 最近 release | v0.8.2 @ 2025-03-02 |
| Issue 首次人类响应中位 / 均值 | 730.9h / 614.8h（n=46） |
| 近 50 issue 中无人类响应数 | 4/50 |
| PR merge 中位 / 均值 | 4.1h / 316.2h（n=50） |
| Top 3 / Top 10 contributor 占比 | 47.0% / 78.4% |

## Code Substance（实质）

| 指标 | 值 |
|---|---|
| 仓库大小 | 179.7 MB |
| 主语言 | Python |
| 顶层结构 | .coveragerc, .devcontainer, .dockerignore, .gitattributes, .github, .gitignore, .pre-commit-config.yaml, Dockerfile, LICENSE, MANIFEST.in, README.md, SECURITY.md, config, docs, examples... |
| 顶层 tests/ 目录 | ✅ |
| CI workflows | 5 个 |
| README 长度 | 8215 字节 |
| 初始 commit | 2023-06-30, 7220行 / 204文件 |
| 初始 commit message | `init project` |

## Adoption（采用）

### 关注度（heat）

| 指标 | 值 |
|---|---|
| Stars | 67,840 |
| Forks | 8,634 |
| Watchers | 912 |
| Watchers/Stars | 1.34% |
| Forks/Stars | 12.73% |

### 下载与采用数据源（多源加权）

| 来源 | 权重 | 状态 | 数据 | downloads/star/week |
|---|---|---|---|---|
| PyPI (metagpt) | 1.0 | ✅ | 8,078 weekly | 0.1 |
| GitHub Releases | 0.5 | ⚪ 无 release 资产 | - | - |
| GitHub Clone count | 0.0 | ⚠️ 不可获取 | 公共 API 不开放（仅管理员） | - |

**采用密度档位**：Weak  
**说明**：加权 downloads/star/week ≈ 0.1（参与计算的源权重和 = 1.0）

## Community（社区）

| 指标 | 值 |
|---|---|
| Mentionable users (含 bot) | 113 |
| Top 5 human contributors | geekan(888), garylin2099(767), better629(541), stellaHSR(296), seehi(291) |

> 上面的 Top 3 / Top 10 占比已基于剔除 bot 后的 human contributors 计算。

### v2 Outcome 信号（工程闭环 + 真实使用）

| 指标 | 值 | v2 触发 |
|---|---|---|
| PR 外部 review/comment 比例 | 22/50 review · 12/50 comment (44% 任一) | ✅ |
| Issue 真实使用关键词命中 | 13/50 (26%)：production=1, company_use=1, deploy=5, integrate=8, incident=1 | ✅ |
| Issue 低质量（how-to-install 类） | 0/50 (0%) | |

> 关键词类别：production · company_use · deploy · integrate · incident

### 下游引用信号（GitHub 代码搜索）

| 查询 | 命中文件数 |
|---|---|
| Python `from metagpt` | 1,220 |
| README mentions of "MetaGPT" | 1,044 |

> 来源：GitHub Search API (`/search/code`)。计数为含查询字符串的代码文件数，含真实使用与教程/示例。

## Differentiation & Trajectory

> 留给人工/agent 主观判断（采样 README、issues、竞品对比）。

## 你的评分（待填）

4 档：**Strong / OK / Weak / Critical**

| 维度 | 评分 | 一句话理由 |
|---|---|---|
| Maintenance | Weak | 30d/90d 0 commits，365d 仅 14；Issue 中位响应 730h（最差），最后 release 已超 1 年 |
| Code Substance | OK | 6367 commits 与 22 releases 工程基础不错，但已停止迭代 |
| Adoption | OK | PyPI 周下载 8078（≈0.1 dl/★/wk）；1220 `from metagpt` + 1044 README 引用，比同类停滞项目高 |
| Community | OK | 113 mentionable users 偏少，但 Top3 47% 比 stalled 同类好；中文社区有沉淀 |
| Differentiation |  |  |
| Trajectory（修正） | - | 已基本停止 commit 与 release，从活跃滑入停滞中 |

**总评**（Healthy / Promising / Risky / Avoid）：Risky

**核心理由（≤2 句）**：曾活跃的 multi-agent 框架，但近一年明显停止迭代；历史下游引用基础尚在，可学习但不建议在生产中长期依赖。
