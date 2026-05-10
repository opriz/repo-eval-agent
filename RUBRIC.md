# AI 开源项目评估 Rubric v2

> 版本：v2（2026-05-10）
> 适用范围：AI / Agent 相关开源项目（覆盖 Python/JS/C++ 等）
> 用途：作为 agent 评分时的 system prompt 基础 + 人工标注的统一口径
>
> **v2 核心变化**：从 process-based 评估转向 outcome-based 评估。
> 在 AI 协作开发普及的世界里，"是否用 AI 写代码"已无信息量；真正的分水岭是
> "是否做出有人用、被 review、被验证的真东西"。详见 §6 与 §11。

---

## 0. 评估目的

回答两个问题：
1. **判断（Judgment）**：给定项目，是否值得投入（生产采用 / 学习 / fork 二次开发）？
2. **发现（Discovery，V2）**：给定方向，哪些项目真正在动？

本 Rubric 优先服务问题 1。所有评分以"我会不会把宝押在它身上"为基准。

---

## 1. 输出 Schema

```json
{
  "project": "owner/repo",
  "snapshot_date": "YYYY-MM-DD",
  "verdict": "Healthy | Promising | Risky | Avoid",
  "headline": "一句话核心判断",
  "dimensions": {
    "maintenance":      { "tier": "Strong|OK|Weak|Critical", "evidence": [...] },
    "code_substance":   { "tier": "...", "evidence": [...] },
    "adoption":         { "tier": "...", "evidence": [...] },
    "community":        {
      "tier": "...",
      "sub": {
        "maintainer_composition": { "tier": "...", "evidence": [...] },
        "adoption_density":       { "tier": "...", "evidence": [...] }
      }
    },
    "differentiation":  { "tier": "...", "evidence": [...] },
    "trajectory":       { "modifier": "+|0|-", "evidence": [...] }
  },
  "low_substance_signals": ["solo_author", "marketing_readme", "no_pr_review", ...],
  "ai_collab_health": "+1 | 0 | -1",
  "red_flags": [...],
  "data_sources_used": [...],
  "data_sources_unavailable": [...]
}
```

每条 evidence 必须形如 `{type, ref, snippet}`，可点击回链。

---

## 2. 三大支柱 → 六个维度

| 支柱 | 维度 | 回答的问题 |
|---|---|---|
| **是否活着** | 1. Maintenance | 项目还在被维护吗？维护节奏是否稳定？ |
| | 2. Trajectory（修正系数） | 在涨还是在衰？ |
| **是否真实** | 3. Code Substance | 是真工程还是 vibe-coded 壳子？ |
| | 4. Adoption | 是否有真实使用，还是仅有关注度？ |
| | 5. Community（双子项） | 维护者结构 + 采用密度（相对关注度） |
| **是否独特** | 6. Differentiation | 解决真实问题且有差异化价值？ |

---

## 3. 评分档位（4 档）

每维度统一使用 4 档：**Strong / OK / Weak / Critical**

档位语义：
- **Strong**：该维度可作为推荐采用的正面理由
- **OK**：该维度无明显问题，但不出彩
- **Weak**：该维度存在明确隐患，需在 reasoning 中点出
- **Critical**：该维度存在硬伤，足以触发整体 Risky/Avoid

Trajectory 是修正系数（`+` / `0` / `-`），不直接给档位。

---

## 4. 维度详细规则

### 4.1 Maintenance（维护）

**指标**
- 最后 commit 日期
- 30/90/365 天 commit 数
- Releases 总数 + 最近 release 时间
- Issue 首次**人类**响应中位（剔除 bot）
- 50 个最近 issue 中无人类响应数
- PR merge 中位时长
- Top 3 / Top 10 contributor 占比（剔除 bot）

**档位规则**

| 档位 | 触发条件（满足任一） |
|---|---|
| **Critical** | 365d ≤ 5 commits OR 最后 push 超过 6 个月 OR 最后 release 超 1 年且 30d 0 commits OR 仓库已 archived |
| **Weak** | 30d ≤ 30 commits 且 90d/30d 比例显示 ≥ 3 倍减速 OR Issue 中位响应 > 168h（一周）OR 30/50 issue 无人类响应（bot 全接管） |
| **OK** | 30d 有 50+ commits 且节奏稳定 OR PR merge 中位 < 24h OR Issue 响应中位 < 48h |
| **Strong** | 满足两条以上 OK 触发条件 + Top3 < 50% 分散健康 |

### 4.2 Code Substance（代码实质）

**指标**
- 仓库大小、主语言
- 顶层结构（是否有 tests/、CI workflows、docs/、AGENTS.md 等）
- CI workflows 数量
- README 长度与文体（营销 vs 技术）
- 初始 commit 大小（异常巨大 = 疑似 LLM 一次性 dump）

**档位规则**

| 档位 | 触发条件（满足任一） |
|---|---|
| **Critical** | 无 tests/ 且无 CI workflows OR 初始 commit > 50k 行（疑似一次性 LLM dump）OR 核心模块仅是某 SDK 浅层封装 |
| **Weak** | 无 tests/（顶层无、子目录也确认无）OR README 营销词频高且无 architecture 文档 OR 初始 commit < 50 行（"Initial prompt." 类） |
| **OK** | 有 CI + tests/（顶层或主子包内）+ 基本 docs |
| **Strong** | 多包 monorepo / 完整 CI（10+ workflows）/ AGENTS.md/CLAUDE.md/ARCHITECTURE.md 等工程化痕迹齐全 |

### 4.3 Adoption（采用）

**多源加权计分**——关键创新：相对关注度（star）的下载密度，识别"虚火"。

**数据源与权重**

| 数据源 | 权重 | 适用 | 特性 |
|---|---|---|---|
| PyPI weekly downloads | **1.0** | Python 库 | `import` 信号最强 |
| npm weekly downloads | **1.0** | JS/TS 库 | 同上 |
| crates.io / Maven / RubyGems 等 | **1.0** | 对应语言 | 待补 |
| Homebrew analytics 90d installs | **0.8** | macOS CLI | 真实安装但平台受限 |
| Docker Hub pulls (cumulative) | **0.6** | 容器化工具 | CI 重复拉取膨胀，无 weekly |
| GitHub Releases asset downloads | **0.5** | 发 binary 项目 | 含好奇心/自动化下载 |
| GitHub Code Search `from {pkg}` | 辅助 | 任何语言 | 反映真实代码引用 |
| GitHub README mentions 计数 | 辅助 | 任何项目 | 反映生态嵌入 |
| GitHub Clone count | — | — | ⚠️ **不可获取**：仅管理员可见 |

**计算**
1. 每个可用源算 `downloads_per_star_per_week`（按各自时间窗归一化到周）
2. 按权重加权平均

**档位规则**

| 档位 | 触发条件 |
|---|---|
| **Critical** | 完全无可衡量下载/安装数据，仅有 star/fork 关注度信号 |
| **Weak** | 加权 dl/★/wk < 30 |
| **OK** | 30 ≤ 加权 dl/★/wk ≤ 200 |
| **Strong** | 加权 dl/★/wk > 200 |

**重要 Limitation（必须在 evidence 中说明）**
- 静态嵌入分发的项目（如 llama.cpp 被 Ollama 内嵌）当前 Rubric 会**严重低估**——需结合下游引用信号定性修正
- Docker pulls 是累计值，无法时间归一化，仅作辅助参考
- 包名 vs import 名不一致（如 `pip install llama-index` / `import llama_index`）需显式提供 `--import=` 才能正确计数

### 4.4 Community（社区）—— 双子项

**Sub-dim A：Maintainer Composition（权重 0.5）**

| 档位 | 触发条件 |
|---|---|
| **Critical** | 单作者 OR top1 占比 > 80% |
| **Weak** | 核心维护者 < 5 OR top3 同属一个 organization OR top3 占比 > 70% |
| **OK** | top3 占比 30%-70%，但组织来源 < 3 个 |
| **Strong** | top3 < 40% 且 top10 中 ≥ 3 个不同 organization |

> **同组织判定线索**：邮箱域名、GitHub org membership、commit author 命名模式（如 `ishaan-jaff` + `yuneng-berri` 都暗示 BerriAI 系列）

**Sub-dim B：Adoption Density（权重 0.5）**

直接复用 §4.3 的档位结果。

**综合**：取两子项档位向上取中。例：A=Weak + B=Strong → 综合 OK。

### 4.5 Differentiation（差异化）

**指标（多为 LLM 主观判断）**
- 与同类项目的功能重叠度
- 是否有原创方法论 / 引用了具体 paper
- benchmark 是否标准（vs 自定义）
- 解决的问题是否真实存在

**档位规则**

| 档位 | 触发条件 |
|---|---|
| **Critical** | 完全是某明星项目的浅层封装 OR 解决的问题不存在 |
| **Weak** | 同类项目已 ≥ 5 个，且本项目讲不清独特价值 |
| **OK** | 与竞品有清晰功能边界，能讲出主要差异 |
| **Strong** | 创新方法 / 独占细分场景 / 有原创设计文档 |

**注**：Differentiation 当前 MVP 阶段需 LLM 采样分析，硬指标缺位。

### 4.6 Trajectory（修正系数）

| 修正 | 触发条件 |
|---|---|
| **+** | 30d / 90d / 365d commit 比例显示加速；新贡献者增加；release 频率上升 |
| **0** | 节奏稳定无明显涨跌 |
| **−** | 30d commit 占 90d ≤ 33%（明显减速）OR 关键贡献者流失 OR PR merge 时长拉长 |

> AI 项目时效性极强，1 个月窗口已足够说明问题。

---

## 5. 红线（Red Flags）

**硬红线**（一票否决到 Avoid）：
- 仓库已 archived
- 维护者公开宣布弃坑
- 已知恶意代码 / 安全事件未处理
- 365d 0 commits + 0 release（彻底死亡）

**软红线**（需在 evidence 中明确标记，但不一票否决）：
- 6 个月零 commit 但未明确弃坑
- 单作者 + top1 占比 > 80%
- README claim 与实际能力严重不符
- 核心模块仅是单一第三方 SDK 的浅层封装

---

## 6. 低实质项目信号（Low-Substance Signals）

> **v2 重构说明**：v1 的"vibe 指纹"混淆了"过程是否 AI 化"与"产出是否有实质"两类信号。
> v2 严格只保留 **outcome-based** 信号——评估"产出本身的质量"，不评估"代码怎么写出来的"。
>
> AI 协作开发已是 2026 年的常态（langchain、litellm、llama.cpp 都有 AGENTS.md/CLAUDE.md），
> 把"用了 AI"当负面信号会产生大量假阳性。真正区分"低实质"与"真东西"的，是产出有没有
> 走完"被使用、被验证、被改进"的工程闭环。

每检测到一条记入 `low_substance_signals`。**满足 ≥ 3 条 → 强制 Code Substance 降一档**。

### 6.1 工程闭环类（核心）

1. **PR review 缺失**：最近 50 个 merged PR 中，有非作者 review comment 的占比 < 20%
2. **测试缺失**：顶层 tests/ 不存在 且 主子包内也确认无 test 文件
3. **CI 摆设**：CI workflows 数量少（<3）或仅 lint 无 test
4. **无 release 流程**：项目 > 6 个月但 release 数 = 0 或全部是 v0.0.x（未走过版本治理）

### 6.2 真实使用类（核心）

5. **Issue 内容空心**：最近 50 个 issue 中 "how to install" / "doesn't work" / 一句话报错占比 > 70%，无生产事故复盘、无具体使用场景描述
6. **下游引用极低**：`from {pkg}` 代码搜索 < 100 OR README mentions < 200（与 star 量级严重不匹配）
7. **僵尸 fork 高**：fork 后无自己 commit 的占比 > 95%（GitHub 采样）
8. **下载量极低**：见 §4.3，加权 dl/★/wk < 5（远低于 Weak 阈值）

### 6.3 营销 vs 实质类

9. **README 营销化**：动图 + `100x faster` / `AGI` / `revolutionary` 类 claim ≥ 3 处，且无 architecture 文档支撑
10. **Benchmark 不公平**：自定义 benchmark 且无与标准集（MMLU/HumanEval/GSM8K 等）对照
11. **Claim 与实现不符**：README 列举功能在 issue 中被反复确认不工作或不存在

### 6.4 维护者结构类

12. **单作者无外援**：top1 占比 > 80% 且 top10 中外部贡献者（非 owner / 非同 org）数 < 2
13. **Bot 顶 contributor**：剔除 bot 前，top1 是 bot 账号（如 `Auto-GPT-Bot`）
14. **PR 内部直 merge**：PR merge 中位 < 1h 且 reviewer 字段全是 PR 作者本人（无外部把关）

### 6.5 已删除的 v1 信号（不再使用）

以下信号在 2026 年环境下已失效或产生假阳性，**v2 明确不使用**：

- ❌ "代码看起来 LLM 一次性生成" —— 模糊且过时
- ❌ "AGENTS.md / CLAUDE.md 存在" —— 中性甚至正面（说明在系统化使用 AI 工具）
- ❌ "初始 commit 仅几行（Initial prompt 风格）" —— 多数项目都这样开头
- ❌ "初始 commit 超大（一次性 dump）" —— 移植/迁移场景下正常（如 llama.cpp 13k 行 C++ 移植）
- ❌ "代码用 import openai 包了一层就敢叫 framework" —— 改为 §6.2 的"下游引用极低"，让数据说话

---

### 6.6 AI 协作健康度（独立修正项）

不再把"使用 AI"当负面信号。改为评估**有没有把 AI 工具用好**，作为独立的小修正。

| 修正 | 触发条件 |
|---|---|
| **+1** | 有 AGENTS.md / CLAUDE.md / `.cursor/rules` 等 AI 协作配置，**且**有完整 PR review 流程（§6.1.1 触发条件不命中），**且**有 tests | 说明系统化使用 AI 加速开发但保留质量闸 |
| **0** | 无 AI 协作痕迹，或有 AI 协作配置且基础质量信号正常 |
| **−1** | 有 AI 协作配置 **但** PR 无 review **且** 无 tests —— "AI 加速但放弃 review/test"是真正的 vibe 风险 |

`ai_collab_health` 写入输出 schema，作为讨论点而非 verdict 决定项。

---

## 7. Verdict 聚合规则

**步骤 1：低实质信号修正**
- 若 §6.1-§6.4 触发 ≥ 3 条 → Code Substance **强制降一档**（OK→Weak、Weak→Critical 等）
- 若 §6.6 AI 协作健康度 = −1 → 在 reasoning 中点名"vibe 风险"

**步骤 2：基础聚合**
```
Healthy:    所有维度 ≥ OK，且至少 2 个 Strong，无 Trajectory −
Promising:  最多 1 个 Weak，0 个 Critical，Trajectory ≥ 0
Risky:      ≥ 2 个 Weak OR 1 个 Critical（非 Maintenance/Adoption 的）OR Trajectory −
Avoid:      Maintenance Critical OR Adoption Critical 且其他 ≥ 2 Weak OR 触发硬红线
```

> 这是软规则，最终 verdict 仍由 reasoning 综合给出，但偏离规则需在 reasoning 中说明理由。
>
> **设计意图**：低实质信号通过 Code Substance 间接降分，而非独立维度——避免双重惩罚，
> 同时让"为什么扣分"在维度层面就能讲清楚。

---

## 8. 已知 Limitation（v2）

1. **静态嵌入项目低估**：llama.cpp 这类被下游静态链接/内嵌的项目，传统下载渠道无法捕获
2. **包名/import 名不一致**：需显式 `--import=` 参数（已实现）
3. **GitHub clone count 不可得**：API 限制（已在卡片中明示）
4. **Docker pulls 仅累计值**：无法做 weekly 归一化
5. **Differentiation 缺硬指标**：MVP 阶段依赖 LLM 主观分析
6. **跨语言比较权重未校准**：C++ / Rust 项目权重表待补
7. **bot 识别基于关键词**：可能漏掉非传统命名的自动化账号
8. **Issue 响应 50 样本偏小**：极活跃项目的中位数会被尾部 outlier 拉偏

---

## 9. 参考样例

> 见 `eval-cards/` 下 10 个已标注样本：

| 项目 | Verdict | 主要看点 |
|---|---|---|
| ggerganov/llama.cpp | Healthy | 各维度均 Strong，唯 Adoption 受限于嵌入式分发模式 |
| langchain-ai/langchain | Healthy | 生态最广，下游引用 10 万级 |
| BerriAI/litellm | Healthy | Community 按 sub-dim 规则降为 OK（公司主导） |
| crewAIInc/crewAI | Promising | 真实采用稳定，但社区基础薄 |
| run-llama/llama_index | Risky | 30d commit 减速 9 倍，从一线退到二线 |
| Significant-Gravitas/AutoGPT | Risky | 184k stars 但下游引用仅同代 1/20，工程指标全弱 |
| geekan/MetaGPT | Risky | 30d/90d 0 commits，从活跃滑入停滞 |
| yoheinakajima/babyagi | Avoid | 单作者 demo，22k stars 是 2023 早期热度残留 |
| AntonOsika/gpt-engineer | Avoid | 整年 0 commits，明确停滞 |
| TransformerOptimus/SuperAGI | Avoid | 16 个月停滞，社区解散 |

---

## 10. 版本演进

- v0.1：初稿，6 维度 + 4 档评分
- v0.2：Community 拆分为 Maintainer + Adoption Density 双子项
- v0.3：加入多源 Adoption 加权 + 数据源透明声明
- v1：剔除 bot 计算贡献者；加 GitHub Code Search 引用信号；明示 Limitation
- **v2（当前）**：从 process-based 重构为 outcome-based 评估；删除 5 个过时
  vibe 信号（CLAUDE.md/AGENTS.md 存在性、初始 commit 大小等）；新增 PR review、
  真实使用关键词、僵尸 fork 等 outcome 信号；新增 AI 协作健康度独立修正项
- v3（待）：加 npm/crates/Maven 等多语言支持；下游嵌入识别（被引用计数）；
  趋势发现模式；自动从 issue 文本提取"production"等关键词的工具

---

## 11. v2 设计哲学：为什么从 process 转向 outcome

> 这一节讲清楚 v2 的根本理由，避免后人（或自己半年后）搞错优化方向。

### v1 时代的隐含假设
"使用 AI 写代码 ≈ 低质量项目"。在 2023-2024 年早期 AI 工具刚普及时，这个相关性确实存在——
能熟练用 AI 加速开发的工程师还是少数，大量低质量"我用 ChatGPT 写了个 X"项目涌现。

### 2026 年这个假设已经失效

证据：v1 标注的 6 张明显健康的卡片中，**全部**都有 AI 协作痕迹：

- langchain：CLAUDE.md + AGENTS.md + .mcp.json
- litellm：CLAUDE.md + AGENTS.md + ARCHITECTURE.md
- llama.cpp：AGENTS.md + .gemini 配置
- AutoGPT：.claude/ 目录 + .agents 配置 + AGENTS.md（这是 Risky 项目，但 AI 痕迹同样多）

如果继续用"有 AGENTS.md = vibe"逻辑，会**同时把最健康和最不健康的项目都打成 vibe**，毫无区分力。

### v2 的判断原则

> **AI 是工具，不是质量标志。**
>
> Rubric 应该评 outcome（产出）：
> - 有人用吗？（PyPI、引用、issue 中真实场景）
> - 经过 review 吗？（PR review 比例、reviewer 多样性）
> - 有 test 把关吗？（tests/ 存在 + CI 跑测试）
> - 维护可持续吗？（commit 节奏、贡献者多样性）
>
> 这些信号 **AI-resistant**——不管你用不用 AI 写，能不能做出有人用的真东西，
> 答案是清晰的。

### 这个演进本身的价值

> 在面试中，能讲清楚"我做了 v1，但发现某类信号正在过时，所以重构为 v2"，
> 比"我做了一个 agent"更有信息量——体现了你**会随真实世界变化迭代评估体系**
> 的工程素养。

---

## 12. 与 v1 的兼容

- 输出 schema：`vibe_signals` 字段重命名为 `low_substance_signals`，新增 `ai_collab_health`
- 已有的 10 张 eval card：v2 规则下重新跑过，**verdict 全部不变**（这是个验证：
  v2 的修改是去除噪声，不是改变核心判断）
- v1 的"硬红线"和"档位规则"完全继承，无破坏性变更
