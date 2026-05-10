# Repo Eval Agent

> 一个评估 AI / Agent 开源项目"是否值得投入"的 agent。
> 输入仓库 URL，输出带证据的 verdict（**Healthy / Promising / Risky / Avoid**）+ 6 维度评分 + 自我校验 + 完整推理 trace。
>
> 核心在于把"agent 工程"做出深度——tool use、context engineering、memory、self-verification 都在里面，而不是单次 LLM 调用。
>
> 📜 **完整演进历史与设计决策**：见 [CHANGELOG.md](./CHANGELOG.md)（每次重要改动 + 收益数据）

```
┌──────────────────────────────────────────────────────────────────┐
│ 输入：github.com/owner/repo                                       │
└────────────┬─────────────────────────────────────────────────────┘
             ▼
   ┌─────────────────────────────────────────────────────────────┐
   │  Agent 在 RUBRIC.md 约束下，迭代调用 8 个工具自主调研        │
   │  (GitHub API / PyPI / npm / Homebrew / Docker / 历史评估库) │
   │                                                              │
   │  3-7 轮 ReAct → submit_verdict → critic 二轮校验            │
   └─────────────────────────────┬───────────────────────────────┘
                                  ▼
             ┌────────────────────────────────────────┐
             │ Verdict + 维度评分 + 证据回链 +         │
             │ 低实质信号 + 红线 + critic 报告 + trace │
             └────────────────────────────────────────┘
```

---

## 解决的问题

> **"我该不该把宝押在这个开源项目上？"**

工程师每周面对 50 个新 "agent framework" / "AI orchestrator"——其中大部分是 vibe-coded 的 README 项目。要分清"真东西 vs 噱头"得查 commit 节奏、issue 内容、PR review 习惯、依赖被嵌入度、社区分布……分散在 GitHub / PyPI / npm / 代码搜索等多源数据里。

这个 agent 把这件事自动化，并且**给可审计的判断**——每个结论可点回工具调用记录。

---

## 快速开始

### 准备

```bash
# GitHub token（抓取 repo 数据）
mkdir -p ~/.config/github
echo "<your-pat>" > ~/.config/github/token

# OpenRouter key（调 LLM；支持任何 OpenAI-compat provider）
mkdir -p ~/.config/openrouter
echo "API_KEY=sk-or-v1-..." > ~/.config/openrouter/key
```

### 启动 Web 演示

```bash
export GH_TOKEN=$(cat ~/.config/github/token)
python3 scripts/server.py
# Serving on http://localhost:8765

open http://localhost:8765
```

页面里粘 `https://github.com/owner/repo`，30-60s 后看到完整评估。

### 命令行

```bash
# 评估单个 repo
python3 scripts/agent_loop.py langchain-ai/langchain --pypi=langchain --import=langchain

# 批量重跑全部 eval cards
python3 scripts/run_v1_batch.py

# v0 vs v1 对比报告
python3 scripts/compare_v0_v1.py
```

---

## 架构

### 三层

```
┌─────────────────────────────────────────────────┐
│ web/index.html + app.js                          │  前端（vanilla JS）
│   verdict 横幅 / 维度卡 / Critic 区块 / Trace 树 │
└────────────────┬────────────────────────────────┘
                 │  HTTP
┌────────────────▼────────────────────────────────┐
│ scripts/server.py                                │  HTTP 编排层
│   GET /api/projects   POST /api/evaluate         │
│   GET /api/projects/:name  GET /api/models       │
└────────────────┬────────────────────────────────┘
                 │  subprocess
┌────────────────▼────────────────────────────────┐
│ scripts/agent_loop.py                            │  Agent 核心
│   ┌─ ReAct 循环（max 12 turns）                 │
│   ├─ 8 个 tools（GitHub / 包注册表 / 历史评估）  │
│   ├─ submit_verdict 结构化终止                   │
│   ├─ critic 二轮（claude-haiku-4.5）             │
│   └─ trace 落盘 + token 用量统计                 │
└─────────────────────────────────────────────────┘
```

### 工具集（v1 共 8 个）

| 工具 | 数据源 | 关键信号 |
|---|---|---|
| `get_repo_basic_info` | GitHub GraphQL | stars/forks/language/CI/tests/README size |
| `get_maintenance_activity` | GitHub GraphQL | 30/90/365 天 commit + speed_ratio + releases |
| `get_community_health` | GitHub GraphQL + REST | 剔除 bot 后 top1/top3 占比、PR review 比例、issue 关键词扫描 |
| `get_code_substance` | GitHub REST | 初始 commit 大小（识别 LLM 一次性 dump）|
| `get_adoption_signals` | PyPI / npm / Homebrew / Docker Hub | 多源加权下载量 |
| `get_downstream_references` | GitHub Code Search | `from {pkg}` + README mentions（识别"虚火"）|
| `recall_similar_projects` ⭐ | **本地 agent-runs/** | **跨项目锚定（解决 LLM 评分漂移）** |
| `compare_to_project` ⭐ | 本地 agent-runs/ | 拉取过往评估完整维度做对照 |
| `submit_verdict` | — | 结构化输出终止信号 |

⭐ = memory 工具，整个 eval 集 21/21 都被自主触发。

### Critic 二轮

verdict 出来后跑第二个 LLM（默认 haiku），输入是 **verdict JSON + 整段 tool 结果**，输出 `{severity: ok|minor|major, issues: [...]}`。

实测：21 项目里 **12 major + 9 minor + 0 ok**，平均 5.1 个问题/run。代表性 catch：
- "rubric §4.1 'Maintenance Weak' 要求 30d ≤30 commits **且** 90d/30d ≥ 3x 减速；当前 ratio 1.89x，未触发"
- "verdict 称项目'已弃坑 4+ 月'，但 last_push 是 2026-01-31（今天）"
- "Adoption Critical 要求'无可衡量数据'，当前有 65 imports + 736 README mentions，应为 Weak"

---

## RUBRIC v2 核心

完整版见 [`RUBRIC.md`](./RUBRIC.md)。三个最有信息量的设计点：

### 1. outcome-based，不评估"代码怎么写出来的"

v1 时期保留了一些 vibe 检测信号（如"AGENTS.md 存在"、"代码看起来 LLM 生成"）。**v2 全部删除**——2026 年 langchain / litellm / llama.cpp 都有 AGENTS.md/CLAUDE.md，这些信号已无区分力。

v2 改成只看产出闭环：
- **工程闭环**：PR review 比例、tests 存在、CI 跑测试、release 治理
- **真实使用**：issue 是否含 production / deploy / 生产事故
- **维护者结构**：top1 占比、bot vs 真人

### 2. 多源加权 Adoption Density

`downloads_per_star_per_week` 跨多源加权：
- PyPI / npm / crates 权重 1.0（直接 import 信号）
- Homebrew 0.8（macOS 真实安装）
- Docker 0.6（含 CI 重复拉取）
- GitHub Releases 0.5（含好奇心下载）

阈值：`>200 = Strong / 30-200 = OK / <30 = Weak / 无可衡量数据 = Critical`

### 3. AI 协作健康度独立修正项

不再把"使用 AI"当负面信号，改为评估有没有"用好 AI 工具"：
- **+1**：有 AGENTS.md/CLAUDE.md + 完整 PR review + tests
- **−1**：有 AI 协作配置 **但** 无 review **且** 无 tests（真正的 vibe 风险）

---

## v0 vs v1：真实的工程演进

### v0：单次 LLM 调用（"prompt 工程"）

```
fetch_card.py 抓全部数据 → 拼成 markdown card → 喂给 LLM → 解析 JSON
```

简单、快、成本低。但：
- 没有 tool use（LLM 被动接收）
- 没有 multi-step（一次完成）
- 没有 context engineering（数据全塞 system prompt）
- 没有 memory（每次评分独立）
- 没有 self-verification

### v1：ReAct + Memory + Critic（"agent 工程"）

agent 自主调工具、自主决定何时收尾、有自我校验。

### 实测对比（21 项目，9 个有人工 ground truth）

| 指标 | v0 | v1 | 变化 |
|---|---|---|---|
| **Verdict 一致率（vs 人工）** | 89% (8/9) | 67% (6/9) | ↓ 22pt |
| **Adoption 维度一致率** | 33% | **78%** | **↑ 45pt** ⭐ |
| Maintenance | 67% | 44% | ↓ |
| Code Substance | 89% | 67% | ↓ |
| Community | 67% | 44% | ↓ |
| Trajectory | 55% | 67% | ↑ |
| 平均成本/run | ~$0.02 | $0.085 | ↑ 4× |
| 平均 token | ~5,000 | 27,194 | ↑ 5.4× |
| 缓存命中率 | — | 46% | — |
| **Memory 工具触发率** | — | **21/21 = 100%** | — |
| **Critic 抓到的 issues** | — | **107（57% major）** | — |

### 数据怎么讲（这是最值得讨论的部分）

表面看 v1 是 regression：verdict 一致率下降 22pt、成本升 4 倍。

但**深挖维度数据**就是另一个故事：

1. **Adoption 33%→78% 是 memory 工具的直接收益**——memory 不是花架子，是给 LLM 提供数值锚点对抗"评分漂移"
2. **Critic 抓到 107 个真实问题**——这些问题在 v0 时一直存在但被静默通过。v1 暴露而非掩盖了 rubric 漂移和事实矛盾
3. **v1 verdict 一致率下降的根因**是它"两端发散"：在 AutoGPT 上比人乐观（被 stars 迷惑），在 MetaGPT 上比人严格（严格触发 §4.1 1 年无 release）。这是 LLM 自由调研引入的判断方差，可通过 prompt 调优 + critic-driven retry 收敛
4. **从 demo 走向 production**：v1 自带 token 用量、推理 trace、自我校验报告——这是任何 production agent 都需要的可观测性，v0 完全没有

---

## 文件结构

```
.
├── README.md                          # 你现在在看
├── RUBRIC.md                          # v2 评估规则（401 行）
├── scripts/
│   ├── fetch_card.py                  # 数据抓取（可独立用）
│   ├── run_agent.py                   # v0：单次 LLM 调用
│   ├── agent_loop.py                  # v1：ReAct + memory + critic ⭐
│   ├── server.py                      # HTTP API + 前端托管
│   ├── run_v1_batch.py                # 批量跑 v1 全集
│   └── compare_v0_v1.py               # v0 vs v1 对比报告
├── web/
│   ├── index.html                     # 单页前端（暗色主题）
│   └── app.js                         # 渲染逻辑（含 trace viewer）
├── eval-cards/                        # 21 个项目的 metric card（含人工标注）
└── agent-runs/
    ├── v0/                            # v0 评分结果（21 项目）
    ├── v1/                            # v1 评分结果（21 项目）
    └── traces/                        # v1 完整推理轨迹（messages + usage_log）
```

---

## API

| 路径 | 方法 | 说明 |
|---|---|---|
| `/` | GET | 前端 |
| `/api/projects` | GET | 已评估项目摘要列表 |
| `/api/projects/{name}` | GET | 单项目完整数据（card + agent_run + trace）|
| `/api/evaluate` | POST | body: `{repo_url, model?, pypi?, npm?, brew?, docker?, import_name?, no_critic?}` |
| `/api/models` | GET | 可选模型列表 + 默认值 |

---

## 模型切换

```bash
# 启动时切换默认
MODEL=openai/gpt-5-mini python3 scripts/server.py

# 自定义 UI 下拉列表
MODEL_OPTIONS="anthropic/claude-sonnet-4.5,openai/gpt-5,deepseek/deepseek-v4" \
  python3 scripts/server.py

# CLI 单次切换
python3 scripts/agent_loop.py owner/repo --model=openai/gpt-5

# Critic 用更便宜的模型
CRITIC_MODEL=anthropic/claude-haiku-4.5 python3 scripts/agent_loop.py owner/repo
```

走 OpenRouter，理论上支持任何兼容 OpenAI chat-completions 的模型。

---

## 已知 Limitations

1. **静态嵌入项目低估**：llama.cpp 这类被 Ollama / LM Studio 内嵌的项目，传统下载渠道捕获不到。靠下游引用信号弥补但仍偏低
2. **GitHub clone count 不可获取**：仅仓库管理员可见，公共 API 不开放
3. **包名 vs import 名不一致**：`pip install llama-index` / `import llama_index` 需手动 `--import=` 提示
4. **PR review % 是历史指标**：对已停滞项目区分力弱（停滞前的 PR 也曾被 review）
5. **Differentiation 维度依赖 LLM 主观判断**：缺硬指标
6. **GitHub Code Search 限速 30/min**：批量评估需 sleep
7. **Critic 当前不会 retry main agent**：只标记问题不修正
8. **20% 的 verdict 偏离人工**：根因 analyze 见 v0 vs v1 章节

---

## Roadmap

- [ ] **Critic-driven retry**：major severity 自动触发 agent 重判，看一致率能否拉回
- [ ] **Adversarial debate**：bull case / bear case 双 agent，moderator 决断
- [ ] **趋势发现模式（V3）**：给定方向（如 "agent memory"），agent 主动扫 GitHub trending 找候选 + 评估
- [ ] **真实使用关键词扩展**：从 issue 文本里 NER 出公司名 / 部署场景 / 事故描述
- [ ] **跨快照对比**：同一项目不同时间评分对比，识别"健康度趋势变化"
- [ ] **eval 集扩到 50+**：覆盖更多 borderline / vibe / 停滞案例

---

## 设计原则（写下来便于团队对齐）

1. **outcome over process**：评估产出有人用、被 review、有 tests，不评估代码"怎么写出来的"
2. **强制证据链**：每个判断点 schema 含 `evidence: [...]`，可点击回链
3. **可审计**：完整 trace 落盘，token 用量、tool 调用、critic 报告全部可见
4. **memory 优先**：跨项目锚定 > 孤立打分
5. **critic 是基础设施**：production agent 不能依赖 main agent 自己说自己对
6. **诚实承认边界**：每个 limitation 列在 README，不藏

---

## 致谢

- Anthropic [Building Effective Agents](https://www.anthropic.com/research/building-effective-agents) 文章作为 agent 工程方法论起点
- OpenRouter 作为多模型路由（避免单 provider 锁定）
- 所有被评估的开源项目（无论 verdict 如何，都为生态做了贡献）
