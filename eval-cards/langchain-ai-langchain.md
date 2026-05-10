# langchain-ai/langchain — Eval Card

> 数据快照：2026-05-10
> 仓库：https://github.com/langchain-ai/langchain

## Maintenance（维护）

| 指标 | 值 |
|---|---|
| 最后 push | 2026-05-10 |
| 仓库创建 | 2022-10-17 |
| Commits 30d / 90d / 365d / total | 223 / 656 / 2592 / 15907 |
| 总 releases | 1246 |
| 最近 release | langchain==1.2.18 @ 2026-05-08 |
| Issue 首次人类响应中位 / 均值 | 14.5h / 33.4h（n=16） |
| 近 50 issue 中无人类响应数 | 34/50 |
| PR merge 中位 / 均值 | 4.9h / 8.3h（n=50） |
| Top 3 / Top 10 contributor 占比 | 39.2% / 72.8% |

## Code Substance（实质）

| 指标 | 值 |
|---|---|
| 仓库大小 | 538.3 MB |
| 主语言 | Python |
| 顶层结构 | .devcontainer, .dockerignore, .editorconfig, .gitattributes, .github, .gitignore, .markdownlint.json, .mcp.json, .pre-commit-config.yaml, .vscode, AGENTS.md, CITATION.cff, CLAUDE.md, LICENSE, README.md... |
| 顶层 tests/ 目录 | ❌（可能在子目录） |
| CI workflows | 22 个 |
| README 长度 | 6088 字节 |
| 初始 commit | 2022-10-24, 1796行 / 64文件 |
| 初始 commit message | `initial commit` |

## Adoption（采用）

### 关注度（heat）

| 指标 | 值 |
|---|---|
| Stars | 136,282 |
| Forks | 22,526 |
| Watchers | 866 |
| Watchers/Stars | 0.64% |
| Forks/Stars | 16.53% |

### 下载与采用数据源（多源加权）

| 来源 | 权重 | 状态 | 数据 | downloads/star/week |
|---|---|---|---|---|
| PyPI (langchain) | 1.0 | ✅ | 57,224,599 weekly | 419.9 |
| GitHub Releases | 0.5 | ⚪ 无 release 资产 | - | - |
| GitHub Clone count | 0.0 | ⚠️ 不可获取 | 公共 API 不开放（仅管理员） | - |

**采用密度档位**：Strong  
**说明**：加权 downloads/star/week ≈ 419.9（参与计算的源权重和 = 1.0）

## Community（社区）

| 指标 | 值 |
|---|---|
| Mentionable users (含 bot) | 3,909 |
| Top 5 human contributors | baskaryan(1398), hwchase17(1235), ccurme(1023), mdrxy(756), eyurtsev(754) |
| Bot contributors (已剔除) | dependabot[bot](235), langchain-model-profile-bot[bot](40) |

> 上面的 Top 3 / Top 10 占比已基于剔除 bot 后的 human contributors 计算。

### v2 Outcome 信号（工程闭环 + 真实使用）

| 指标 | 值 | v2 触发 |
|---|---|---|
| PR 外部 review/comment 比例 | 10/50 review · 12/50 comment (24% 任一) | ✅ |
| Issue 真实使用关键词命中 | 33/50 (66%)：production=19, integrate=27 | ✅ |
| Issue 低质量（how-to-install 类） | 0/50 (0%) | |

> 关键词类别：production · company_use · deploy · integrate · incident

### 下游引用信号（GitHub 代码搜索）

| 查询 | 命中文件数 |
|---|---|
| Python `from langchain` | 32,600 |
| README mentions of "langchain" | 103,744 |

> 来源：GitHub Search API (`/search/code`)。计数为含查询字符串的代码文件数，含真实使用与教程/示例。

## Differentiation & Trajectory

> 留给人工/agent 主观判断（采样 README、issues、竞品对比）。

## 你的评分（待填）

4 档：**Strong / OK / Weak / Critical**

| 维度 | 评分 | 一句话理由 |
|---|---|---|
| Maintenance | OK | PR 4.9h 快速合并、Top3 仅 39.2% 分散健康；但 34/50 issue 被 bot 接管是隐忧 |
| Code Substance | Strong | Monorepo 多包结构、22 CI workflows、AGENTS.md/CLAUDE.md/MCP 齐全 |
| Adoption | Strong | PyPI 419.9 dl/★/wk + 32,600 `from langchain` + 103,744 README 引用，全场最高 |
| Community | Strong | 3909 mentionable users、Top3 39.2% 分散度最好 |
| Differentiation |  |  |
| Trajectory（修正） | 0 | S 型增长进入平台期但规模巨大 |

**总评**（Healthy / Promising / Risky / Avoid）：Healthy

**核心理由（≤2 句）**：生态最广、采用最深、贡献者基础最厚；隐忧是 API 频繁 breaking 与 bot 接管 issue。
