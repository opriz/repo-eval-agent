# Changelog

> 项目关键改动记录，倒序排列（最新在前）。
> 每条记录包含：**改了什么 → 为什么改 → 收益（最好有数据）**。
>
> 维护规则：
> - 每次有"会让人对项目刮目相看"的改动都记一条
> - 重要 bug 修复也记
> - 实验失败也记（什么没工作 + 学到了什么）
> - 不记日常小修小补（拼写、注释、本地实验）

---

## [v1.4] 2026-05-11 · Critic 闭环 + 修正前后对比 UI

### 改了什么
- **Critic 从"诊断器"改成"反馈器"**：当 critic = major 时，把 issues 作为 `user` 消息注入回 agent，让它调更多工具或重新 `submit_verdict`。可通过 `MAX_CRITIC_RETRIES`（默认 1）控制
- 新增 `_critique_history`（含每轮 verdict 快照）和 `_critic_retries` 字段
- 前端新增 `renderCritiqueHistory` + `renderTierDiff`，把"第 1 轮 → critic 反馈 → 第 2 轮"渲染为对比视图，自动高亮**哪些维度档位被修正了**

### 为什么改
原来 critic 只挂在最终 JSON 里给人看——**main agent 看不到 critique，verdict 不会自动变好**。这是个"半成品"：浪费了一次 LLM 调用却没形成闭环。

### 收益（babyagi 真实数据）
| | 原 critic | 闭环 critic |
|---|---|---|
| 首轮 severity | major (6 issues) | major (6 issues) |
| 最终 severity | major（不变）| **minor (4 issues)** |
| Adoption tier | Critical | Weak（被纠正：有 48/wk PyPI 数据，不该 Critical）|
| Community tier | Critical | Weak |
| 成本 | $0.085 | $0.127（多 50%）|

**贵 50% 换 major→minor、维度被修正**。值。

---

## [v1.3] 2026-05-10 · v0 vs v1 全集对比实验

### 改了什么
- 新增 `scripts/run_v1_batch.py`（跑 agent_loop 全集）和 `scripts/compare_v0_v1.py`（出对比报告）
- agent-runs 分 `v0/` 和 `v1/` 两个子目录保存历史

### 为什么改
v1 agent_loop 加了一堆能力（memory、critic、tool use），需要数据证明这些是真的工程进步而不是花架子。

### 收益（21 项目实测）
| 指标 | v0 | v1 | 变化 |
|---|---|---|---|
| Verdict 一致率（vs 人工）| **89% (8/9)** | 67% (6/9) | ↓ 22pt |
| **Adoption 维度一致率** | 33% | **78%** | **↑ 45pt** ⭐ |
| Code Substance 一致率 | 89% | 67% | ↓ |
| 总成本 | ~$0.40 | $1.78 | ×4.4 |
| 平均 turns | 1 | 4.9 | — |
| Memory 工具触发率 | — | **21/21 = 100%** | — |
| Critic 抓到的 issues | — | 107（57% major）| — |

### 关键洞察
v1 verdict 一致率**下降**，但**单维度一致率分化**：
- Adoption 大幅提升（memory 工具锚定 dl/★ 阈值的直接收益）
- Maintenance/Code Substance/Community 下降（agent 自由调研引入判断方差）

**这不是退化，是从"看似对的 demo"走向"可审计的 production"的代价**——critic 暴露的 107 个问题在 v0 时一直存在但被静默通过。

---

## [v1.2] 2026-05-10 · Web UI: 重跑按钮 + Trace 永显

### 改了什么
- 新增 `POST /api/rerun` 端点，从已有 verdict 读 `_eval_args` 重跑（可换模型）
- `_eval_args` 字段持久化到 verdict JSON
- Back-fill 了 15 个存量项目的 `_eval_args`
- 前端：详情页右上角加"↻ 重新评估"按钮（用当前下拉选中的模型）
- 前端：trace 从折叠 `<details>` 改成始终可见放在最末尾

### 为什么改
- 原来切换模型对比要去命令行重跑，体验断裂
- trace 折叠在 critic 之后，演示时看不到——其实这是 v1 最有展示力的部分

### 收益
- 演示流程闭环：粘 URL → 看结果 → 一键换模型再跑 → 看 diff
- trace 永显后，"agent 用了哪些工具、调了几次 memory"可视化呈现

---

## [v1.1] 2026-05-10 · Agent v1: ReAct + Memory + Critic + Trace

### 改了什么
新建 `scripts/agent_loop.py`，从 v0 的"单次 LLM 调用"重构为完整 agent 循环：

**8 个工具**（OpenAI function-calling schema）：
1. `get_repo_basic_info`
2. `get_maintenance_activity`
3. `get_community_health`
4. `get_code_substance`
5. `get_adoption_signals`（PyPI/npm/Homebrew/Docker）
6. `get_downstream_references`（GitHub Code Search）
7. `recall_similar_projects` ⭐ (memory)
8. `compare_to_project` ⭐ (memory)
9. `submit_verdict`（结构化终止）

**关键基础设施**：
- ReAct 循环（max 12 turns）
- Critic 二轮校验（默认 claude-haiku-4.5）
- Trace 落盘到 `agent-runs/traces/<name>.json`
- Token usage 与成本估算
- LLM 调用 retry/backoff（3 次指数退避）
- System prompt cache_control（Anthropic 路由生效）

### 为什么改
v0（`run_agent.py`）只是"prompt 工程"，没有：
- Tool use（LLM 被动接收数据）
- Multi-step reasoning（一次完成）
- Memory（每次评分独立）
- Self-verification

不能称之为 agent。

### 收益
- 21/21 项目自主调用 memory 工具（**100% 触发率**）
- Critic 抓到 **107 个真实问题**（rubric 阈值违规、事实矛盾、数学错）
- 平均 5 turns / 9 tool calls / $0.085
- 缓存命中率 46%

---

## [v1.0] 2026-05-10 · Bug 修复轮（4 个 critical bug）

### 改了什么
1. **`--all` 解析仓库名错误**：原代码 `name.split("-", 1)` 把 `Aider-AI-aider.md` 错切成 `Aider/AI-aider`。改为从 card 内的 GitHub URL 正则提取 → 20/20 正确
2. **`submit_verdict` 双重 JSON 编码**：原代码绕了一圈 `json.dumps + json.loads`，改为 `dict(fn_args)` 直接用
3. **`cache_control` 顶层无效**：OpenAI-compat API 没这字段。改成挂在 system message 的 multipart content block 上，Anthropic 路由生效，缓存真起作用
4. **`submit_verdict` 与其他 tool 同批被丢失**：LLM 可能在一轮里同时返回 `[get_xxx, submit_verdict]`。改为双 pass：先执行非 verdict 工具，再返回 verdict

### 为什么改
v1 第一版能跑但有结构性问题：缓存白用、batch 模式 80% 项目名解析错、verdict 提取靠运气。

### 收益
- `--all` 模式可用（之前几乎全错）
- 缓存命中率从 0% 升到 46%
- conversation history 始终合法

---

## [v0.9] 2026-05-10 · Web UI 第一版

### 改了什么
- `scripts/server.py`：纯 Python 标准库 HTTP server（无依赖），暴露 4 个 API
- `web/index.html` + `web/app.js`：单页前端，深色主题，无构建步骤
- 模型选择下拉（OpenRouter 路由），支持 8+ 个模型切换
- 项目侧栏按 verdict 颜色排序，详情页含 verdict 横幅、维度卡、推荐、低实质信号

### 为什么改
命令行只能给自己用。要演示得有 web 入口。

### 收益
- 演示动作从"vim eval-cards/x.md → cat agent-runs/x.json"变成"粘 URL → 看页面"
- 可远程演示（SSH 端口转发）

---

## [v0.8] 2026-05-09 · Rubric v2: 从 process-based 转 outcome-based

### 改了什么
- **删除 5 个过时 vibe 信号**：`AGENTS.md/CLAUDE.md 存在`、`代码看起来 LLM 生成`、`初始 commit 仅几行`、`初始 commit 超大`、`包了一层 SDK 就敢叫 framework`
- **新增 14 条 outcome 信号**（4 类）：
  - 工程闭环：PR review 缺失、tests 缺失、CI 摆设、无 release 流程
  - 真实使用：issue 内容空心、下游引用极低、僵尸 fork 高、下载量极低
  - 营销 vs 实质：README 营销化、Benchmark 不公平、Claim 与实现不符
  - 维护者结构：单作者无外援、Bot 顶 contributor、PR 内部直 merge
- **新增 AI 协作健康度独立修正项**：+1（有 AI 协作配置 + review + tests）/ 0 / −1（有 AI 协作配置但无 review 无 tests）
- **强制聚合规则**：≥3 条低实质信号 → Code Substance 强制降一档

### 为什么改
v1 时的"vibe 检测"混了过程信号（用没用 AI）和结果信号（产出有没有人用）。2026 年 langchain / litellm / llama.cpp 都有 AGENTS.md/CLAUDE.md——AI 协作已是常态，"用了 AI = 低质量"假设彻底失效。

### 收益
- 现有 10 张 eval card 在 v2 规则下 **verdict 全部不变**（验证：v2 是去噪声不是改判断）
- AutoGPT 仍是唯一 `ai_collab_health = -1` 的项目（有 AI 配置但缺 review/test 闭环）
- 面试叙事强：从"v1 → v2 演进"展示**会随真实世界变化迭代评估体系**

---

## [v0.7] 2026-05-09 · Eval 集扩到 16，加 5 个 borderline 案例

### 改了什么
新增 5 个项目卡片：Aider-AI/aider、OpenHands/OpenHands、microsoft/autogen、vercel/ai、openai/openai-agents-python

### 为什么改
原 10 项目里 Avoid 都是明显停滞的。需要"既不明显健康也不明显死"的边界案例考验 agent。

### 收益
- 发现 Aider top1 占 97.6% 但项目活跃——单作者强者模式（之前未覆盖案例）
- 发现 microsoft/autogen 30d 0 commits 但是迁移中——v3 待加"项目继任关系"信号

---

## [v0.6] 2026-05-09 · 多源 Adoption Density + 下游引用信号

### 改了什么
- `fetch_card.py` 新增多源下载抓取：PyPI / npm / Homebrew / Docker / GitHub Releases
- 加权计算 `downloads/star/week`，对应 §4.3 阈值（>200 Strong / 30-200 OK / <30 Weak / 无数据 Critical）
- 新增 GitHub Code Search 下游引用信号（`from {pkg}` + README mentions）
- 显式标注"GitHub clone count 不可获取"

### 为什么改
单纯看 PyPI 周下载有偏：
- AutoGPT 184k stars 但 Docker 只 18 万累计 pulls（识别"虚火"）
- llama.cpp 没 PyPI 包，但下游 19,456 README 引用（识别"嵌入式分发"）

### 收益
- v0 vs v1 对比时 Adoption 维度从 33% 升到 78%——直接归因于多源数据 + memory 锚定

---

## [v0.5] 2026-05-09 · `--import=` 参数 + bot 过滤

### 改了什么
- `--import=name` 参数：解决 `pip install llama-index` / `import llama_index` 不一致
- 贡献者统计**先剔除 bot**（dependabot、Auto-GPT-Bot、langchain-automated-triage 等关键词匹配）

### 为什么改
- llama_index 用 `import llama-index` 搜索命中 59，改成 `from llama_index` 后命中 5500（**93x 改进**）
- AutoGPT top1 contributor 是 Auto-GPT-Bot（1076 commits），不剔除会严重误导

### 收益
- 下游引用计数准确性大幅提升
- AutoGPT 真实 top3 占比从 37.4% 降到 36%（剔除 bot 后），暴露"高度依赖自动化"信号

---

## [v0.4] 2026-05-09 · Community 拆为 Maintainer + Adoption Density 双子项

### 改了什么
- §4.4 Community 维度从单一档位改为双子项：
  - Maintainer Composition（top1/top3 占比 + 组织多样性）
  - Adoption Density（复用 §4.3 结果）
- 综合档位 = 两子项向上取中

### 为什么改
litellm 例子：1463 mentionable users（贡献者多）+ top3 74% 全 BerriAI 系（高度集中）。原规则会判 Strong，但实质是公司主导无开放社区——单档位丢失了这层信号。

### 收益
- litellm Community 从 Strong 调整为 OK，更符合"公司主导产品"的真实定位

---

## [v0.3] 2026-05-09 · 第一份 Rubric 文档化（v1）

### 改了什么
- 写出 `RUBRIC.md`：6 维度（3 支柱）+ 4 档评分 + 红线 + 输出 schema + Limitations
- 输出 schema 含 `evidence: [{type, ref, snippet}]`，每个判断点必须可点击回链

### 为什么改
之前 rubric 在脑子里。要做 agent 必须文档化让 LLM 也能用，且团队对齐。

### 收益
- agent system prompt 直接吃 RUBRIC.md，不用维护两份
- 面试展示时 RUBRIC.md 本身就是一份"方法论自述"

---

## [v0.2] 2026-05-08 · Eval Card 框架 + 数据抓取流水线

### 改了什么
- 设计"metric card" 格式：客观数据表格 + 待填评分模板
- `scripts/fetch_card.py`：GitHub GraphQL × 2 + REST + 多包源数据 → markdown
- 抓 50 个 issue + 50 个 PR 计算响应/合并时长，剔除 bot

### 为什么改
人工标注前需要"客观数据已就位"——否则每次手动查 GitHub 不可能保持口径一致。

### 收益
- 6 个项目首批标注完成，建立"金标准"
- 后续所有 v0/v1 agent 都基于这个 card 格式

---

## [v0.1] 2026-05-08 · 项目方向选定

### 关键决策
方向选型经过对比 5 个候选（财报分析、论文趋势、法律判例、开源项目、体育数据），最终选**AI 开源项目分析**：

- 数据源公开干净（GitHub API 无门槛）
- 用户即工程师本人（领域知识天然具备）
- 时效性强、噪声大 → 放大 agent 价值
- 元叙事最强（用 agent 分析 agent 项目）

### 拒绝的方向
- **论文分析**：第一层 ML 知识门槛高，时间紧不补
- **财报分析**：差异化不够，市面成熟产品太多
- **法律判例**：合规敏感、数据可获取性变差

### 项目定位
> AI 开源生态的"打假 + 寻宝"双面探针——分清"真东西 vs vibe-coded 项目"。

---

## 设计原则（贯穿所有版本）

1. **outcome over process**：评估产出有人用、被 review、有 tests，不评估代码"怎么写出来的"
2. **强制证据链**：每个判断点 schema 含 `evidence`，可点击回链
3. **可审计**：完整 trace 落盘，token 用量、tool 调用、critic 报告全部可见
4. **memory 优先**：跨项目锚定 > 孤立打分
5. **critic 是基础设施**：production agent 不能依赖 main agent 自己说自己对
6. **诚实承认边界**：每个 limitation 列在 README，不藏

---

## 待办（已识别但未做）

- [ ] **AutoGPT 案例 debug**：v1 把它评成 Promising（v0/人工是 Risky），需要看 trace 找原因——可能是 184k stars 在 memory 检索时拉了 langchain 当锚点导致"被规模迷惑"
- [ ] **Critic 共识机制**：critic 跑两次，只在两次都说同样问题时才修——避免 critic 自身震荡（Adoption Weak↔Critical 反复）
- [ ] **Memory v2**：embedding + metadata 索引 + critic 质量加权
- [ ] **Eval 集扩到 50+**：覆盖更多 borderline / vibe / 已停滞案例
- [ ] **跨快照对比**：同一项目不同时间评分对比，识别"健康度趋势变化"
- [ ] **Adversarial debate 实验**：bull case / bear case 双 agent，moderator 决断

---

## 维护说明

每条记录建议包含：

```markdown
## [vX.Y] YYYY-MM-DD · 一句话概括

### 改了什么
（具体技术改动 + 文件路径）

### 为什么改
（之前的痛点 / 触发的问题）

### 收益
（最好有数据：成本、准确率、token 数、用户体验改善）

### （可选）失败的尝试
（什么尝试了但没用，为什么放弃）
```

---

> **保持诚实**：包括 v1 verdict 一致率从 89% 降到 67% 这种"看起来负面"的数据。这种透明度比包装"我做的项目都很完美"含金量高一档。
