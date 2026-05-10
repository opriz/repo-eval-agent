# ggerganov/llama.cpp — Eval Card

> 数据快照：2026-05-10
> 仓库：https://github.com/ggerganov/llama.cpp

## Maintenance（维护）

| 指标 | 值 |
|---|---|
| 最后 push | 2026-05-10 |
| 仓库创建 | 2023-03-10 |
| Commits 30d / 90d / 365d / total | 355 / 1121 / 3762 / 9094 |
| 总 releases | 6034 |
| 最近 release | b9093 @ 2026-05-09 |
| Issue 首次人类响应中位 / 均值 | 2.4h / 5.4h（n=30） |
| 近 50 issue 中无人类响应数 | 20/50 |
| PR merge 中位 / 均值 | 17.6h / 24.0h（n=50） |
| Top 3 / Top 10 contributor 占比 | 40.1% / 63.5% |

## Code Substance（实质）

| 指标 | 值 |
|---|---|
| 仓库大小 | 386.5 MB |
| 主语言 | C++ |
| 顶层结构 | .clang-format, .clang-tidy, .devops, .dockerignore, .ecrc, .editorconfig, .flake8, .gemini, .gitattributes, .github, .gitignore, .gitmodules, .pi, .pre-commit-config.yaml, AGENTS.md... |
| 顶层 tests/ 目录 | ✅ |
| CI workflows | 37 个 |
| README 长度 | 30229 字节 |
| 初始 commit | 2023-03-10, 13094行 / 9文件 |
| 初始 commit message | `Initial release` |

## Adoption（采用）

### 关注度（heat）

| 指标 | 值 |
|---|---|
| Stars | 109,308 |
| Forks | 18,024 |
| Watchers | 706 |
| Watchers/Stars | 0.65% |
| Forks/Stars | 16.49% |

### 下载与采用数据源（多源加权）

| 来源 | 权重 | 状态 | 数据 | downloads/star/week |
|---|---|---|---|---|
| Homebrew (llama.cpp) | 0.8 | ✅ | 81,673 installs/90d (~6,282/wk) | 0.06 |
| GitHub Releases (recent 5) | 0.5 | ✅ | 22,775 downloads | N/A (一次性) |
| GitHub Clone count | 0.0 | ⚠️ 不可获取 | 公共 API 不开放（仅管理员） | - |

**采用密度档位**：Weak  
**说明**：加权 downloads/star/week ≈ 0.1（参与计算的源权重和 = 0.8）

## Community（社区）

| 指标 | 值 |
|---|---|
| Mentionable users (含 bot) | 1,657 |
| Top 5 human contributors | ggerganov(1744), ngxson(435), JohannesGaessler(372), slaren(362), jeffbolznv(271) |

> 上面的 Top 3 / Top 10 占比已基于剔除 bot 后的 human contributors 计算。

### v2 Outcome 信号（工程闭环 + 真实使用）

| 指标 | 值 | v2 触发 |
|---|---|---|
| PR 外部 review/comment 比例 | 46/50 review · 19/50 comment (92% 任一) | ✅ |
| Issue 真实使用关键词命中 | 19/50 (38%)：production=10, company_use=1, deploy=1, integrate=4, incident=10 | ✅ |
| Issue 低质量（how-to-install 类） | 1/50 (2%) | |

> 关键词类别：production · company_use · deploy · integrate · incident

### 下游引用信号（GitHub 代码搜索）

| 查询 | 命中文件数 |
|---|---|
| README mentions of "llama.cpp" | 19,456 |

> 来源：GitHub Search API (`/search/code`)。计数为含查询字符串的代码文件数，含真实使用与教程/示例。

## Differentiation & Trajectory

> 留给人工/agent 主观判断（采样 README、issues、竞品对比）。

## 你的评分（待填）

4 档：**Strong / OK / Weak / Critical**

| 维度 | 评分 | 一句话理由 |
|---|---|---|
| Maintenance | Strong | Issue 中位响应 2.4h、Top3 仅 40%、6000+ releases，最健康的维护节奏 |
| Code Substance | Strong | 37 CI workflows、tests/ 完备、初始 commit 13k 行 C++ 移植正常 |
| Adoption | OK ⚠️ | 直接下载源（Homebrew 0.06 dl/★/wk + Releases 2.2万）远低于阈值，但 19,456 README 引用证明被 Ollama/LM Studio 等大量下游嵌入；当前 Rubric 在静态嵌入项目上覆盖不足 |
| Community | Strong | 1657 贡献者、Top3 40% 分散健康，作者 ggerganov 主导且大量外部 contributor |
| Differentiation |  |  |
| Trajectory（修正） | + | 30d/90d/365d commit 比例稳定，持续增长无衰退迹象 |

**总评**（Healthy / Promising / Risky / Avoid）：Healthy

**核心理由（≤2 句）**：维护节奏与社区分布最健康，README 引用 1.9 万确认其作为本地推理底层的事实标准地位；直接下载量低反映其分发模式（被嵌入），非真实弱点。
