# BerriAI/litellm — Eval Card

> 数据快照：2026-05-10
> 仓库：https://github.com/BerriAI/litellm

## Maintenance（维护）

| 指标 | 值 |
|---|---|
| 最后 push | 2026-05-10 |
| 仓库创建 | 2023-07-27 |
| Commits 30d / 90d / 365d / total | 2189 / 7107 / 17224 / 39061 |
| 总 releases | 1321 |
| 最近 release | v1.83.14-stable.patch.3 @ 2026-05-07 |
| Issue 首次人类响应中位 / 均值 | 3.1h / 59.5h（n=18） |
| 近 50 issue 中无人类响应数 | 32/50 |
| PR merge 中位 / 均值 | 1.2h / 6.1h（n=50） |
| Top 3 / Top 10 contributor 占比 | 74.2% / 86.4% |

## Code Substance（实质）

| 指标 | 值 |
|---|---|
| 仓库大小 | 1045.1 MB |
| 主语言 | Python |
| 顶层结构 | .circleci, .devcontainer, .dockerignore, .env.example, .flake8, .git-blame-ignore-revs, .gitattributes, .gitguardian.yaml, .github, .gitignore, .npmrc, .semgrep, AGENTS.md, ARCHITECTURE.md, CLAUDE.md... |
| 顶层 tests/ 目录 | ✅ |
| CI workflows | 51 个 |
| README 长度 | 28783 字节 |
| 初始 commit | 2023-07-27, 22行 / 2文件 |
| 初始 commit message | `Initial commit` |

## Adoption（采用）

### 关注度（heat）

| 指标 | 值 |
|---|---|
| Stars | 46,365 |
| Forks | 7,901 |
| Watchers | 196 |
| Watchers/Stars | 0.42% |
| Forks/Stars | 17.04% |

### 下载与采用数据源（多源加权）

| 来源 | 权重 | 状态 | 数据 | downloads/star/week |
|---|---|---|---|---|
| PyPI (litellm) | 1.0 | ✅ | 108,437,922 weekly | 2338.8 |
| Docker Hub (berriai/litellm) | 0.6 | ❌ N/A | 无镜像 | - |
| GitHub Releases | 0.5 | ⚪ 无 release 资产 | - | - |
| GitHub Clone count | 0.0 | ⚠️ 不可获取 | 公共 API 不开放（仅管理员） | - |

**采用密度档位**：Strong  
**说明**：加权 downloads/star/week ≈ 2338.8（参与计算的源权重和 = 1.0）

## Community（社区）

| 指标 | 值 |
|---|---|
| Mentionable users (含 bot) | 1,463 |
| Top 5 human contributors | ishaan-jaff(15232), yuneng-jiang(2261), Sameerlite(2256), yuneng-berri(822), Chesars(675) |
| Bot contributors (已剔除) | dependabot[bot](79), github-actions[bot](13) |

> 上面的 Top 3 / Top 10 占比已基于剔除 bot 后的 human contributors 计算。

### v2 Outcome 信号（工程闭环 + 真实使用）

| 指标 | 值 | v2 触发 |
|---|---|---|
| PR 外部 review/comment 比例 | 41/50 review · 50/50 comment (100% 任一) | ✅ |
| Issue 真实使用关键词命中 | 17/50 (34%)：production=7, deploy=7, integrate=1, incident=4 | ✅ |
| Issue 低质量（how-to-install 类） | 0/50 (0%) | |

> 关键词类别：production · company_use · deploy · integrate · incident

### 下游引用信号（GitHub 代码搜索）

| 查询 | 命中文件数 |
|---|---|
| Python `from litellm` | 5,440 |
| README mentions of "litellm" | 11,456 |

> 来源：GitHub Search API (`/search/code`)。计数为含查询字符串的代码文件数，含真实使用与教程/示例。

## Differentiation & Trajectory

> 留给人工/agent 主观判断（采样 README、issues、竞品对比）。

## 你的评分（待填）

4 档：**Strong / OK / Weak / Critical**

| 维度 | 评分 | 一句话理由 |
|---|---|---|
| Maintenance | OK | 有在活跃维护，但贡献主要集中在少数人，对社区其他人响应一般，但可能是新issue太多（用户原打分） |
| Code Substance | Strong | 结构完善，有容器化和CI痕迹，说明有完整的部署链路，可能在实际生产中已经使用（用户原打分） |
| Adoption | Strong | PyPI 2339 dl/★/wk（最高）+ 5,440 `from litellm` + 11,456 README 引用 |
| Community | OK（按新规则） | Maintainer 子项 Weak（top3 74.2% 全 BerriAI 系），Adoption Density 子项 Strong → 综合 OK |
| Differentiation |  |  |
| Trajectory（修正） | + | 30d 2189 commits 极快节奏，持续高速增长 |

**总评**（Healthy / Promising / Risky / Avoid）：Healthy

**核心理由（≤2 句）**：活跃维护，使用广泛，总体健康；按新 sub-dim 规则 Community 为 OK（贡献高度集中于单组织）。
