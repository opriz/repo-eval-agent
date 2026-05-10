const VERDICTS_ORDER = { "Healthy": 0, "Promising": 1, "Risky": 2, "Avoid": 3 };
const DIMS = ["maintenance", "code_substance", "adoption", "community", "differentiation", "trajectory"];
const DIM_LABELS = {
  maintenance: "Maintenance",
  code_substance: "Code Substance",
  adoption: "Adoption",
  community: "Community",
  differentiation: "Differentiation",
  trajectory: "Trajectory",
};

let activeProject = null;

async function loadModels() {
  try {
    const r = await fetch("/api/models");
    const data = await r.json();
    const sel = document.getElementById("model-select");
    sel.innerHTML = "";
    for (const m of data.options || []) {
      const opt = document.createElement("option");
      opt.value = m;
      opt.textContent = m;
      if (m === data.default) opt.selected = true;
      sel.appendChild(opt);
    }
  } catch (e) {
    console.warn("loadModels failed:", e);
  }
}

async function loadProjects() {
  const r = await fetch("/api/projects");
  const list = await r.json();
  list.sort((a, b) => {
    const va = VERDICTS_ORDER[a.verdict] ?? 99;
    const vb = VERDICTS_ORDER[b.verdict] ?? 99;
    if (va !== vb) return va - vb;
    return a.name.localeCompare(b.name);
  });
  const container = document.getElementById("project-list");
  container.innerHTML = "";
  for (const p of list) {
    const el = document.createElement("div");
    el.className = "project-item";
    el.dataset.name = p.name;
    el.innerHTML = `
      <span class="verdict-dot verdict-${p.verdict || ""}"></span>
      <span class="name" title="${escapeHtml(p.headline || "")}">${escapeHtml(p.project)}</span>
    `;
    el.addEventListener("click", () => selectProject(p.name));
    if (p.name === activeProject) el.classList.add("active");
    container.appendChild(el);
  }
}

async function selectProject(name) {
  activeProject = name;
  document.querySelectorAll(".project-item").forEach(el => {
    el.classList.toggle("active", el.dataset.name === name);
  });
  const r = await fetch(`/api/projects/${encodeURIComponent(name)}`);
  if (!r.ok) { showError("加载失败"); return; }
  renderDetail(await r.json());
}

function tierClass(t) {
  if (!t) return "";
  if (t === "+") return "tier-PLUS";
  if (t === "-") return "tier-MINUS";
  if (t === "0") return "tier-ZERO";
  return `tier-${t}`;
}

function renderDimRow(dimKey, dim) {
  if (!dim) return `<div class="dim-row"><div class="dim-name">${DIM_LABELS[dimKey]}</div><div></div><div class="ev">—</div></div>`;
  const tier = dim.tier || dim.modifier || "";
  let evHtml = "";
  if (Array.isArray(dim.evidence) && dim.evidence.length) {
    evHtml = `<ul>${dim.evidence.map(e => {
      if (typeof e === "string") return `<li>${escapeHtml(e)}</li>`;
      if (e && typeof e === "object") {
        const txt = e.snippet || e.ref || JSON.stringify(e);
        return `<li>${escapeHtml(txt)}</li>`;
      }
      return `<li>${escapeHtml(String(e))}</li>`;
    }).join("")}</ul>`;
  }
  // Sub-dimension (community)
  if (dim.sub) {
    evHtml += `<div style="margin-top:6px; font-size:12px; opacity:0.85">`;
    for (const [k, v] of Object.entries(dim.sub)) {
      const sTier = v.tier || "";
      evHtml += `<div>↳ <strong>${escapeHtml(k)}</strong>: <span class="tier-badge ${tierClass(sTier)}">${sTier}</span></div>`;
    }
    evHtml += `</div>`;
  }
  return `
    <div class="dim-row">
      <div class="dim-name">${DIM_LABELS[dimKey]}</div>
      <div><span class="tier-badge ${tierClass(tier)}">${tier || "—"}</span></div>
      <div class="ev">${evHtml || "—"}</div>
    </div>`;
}

function renderRecommendations(run) {
  const recs = [];
  const dims = run.dimensions || {};
  const verdict = run.verdict;

  if (verdict === "Avoid") {
    recs.push({title: "❌ 不建议采用", detail: "存在 Maintenance 或 Adoption Critical 信号，或触发硬红线。考虑替代方案。"});
  } else if (verdict === "Risky") {
    recs.push({title: "⚠️ 谨慎采用", detail: "存在多个 Weak 维度或维护节奏减速，仅在了解风险的前提下用于非关键路径。"});
  } else if (verdict === "Promising") {
    recs.push({title: "🟡 看好但观察", detail: "真实采用基础已建立，但社区/分布尚浅。可用于试点项目，持续关注后续节奏。"});
  } else if (verdict === "Healthy") {
    recs.push({title: "✅ 可以采用", detail: "工程基础与采用规模均健康，可作为生产候选。"});
  }

  // Dimension-specific advice
  const maint = dims.maintenance || {};
  if (maint.tier === "Critical") recs.push({title: "维护已基本停止", detail: "30/90/365 天 commit 数极低或仓库长期未推送，未来无新功能预期。"});
  else if (maint.tier === "Weak") recs.push({title: "维护节奏存在隐患", detail: "Issue 响应慢或被 bot 接管、PR 节奏不稳定，需关注后续是否恶化。"});

  const community = dims.community || {};
  const sub = community.sub || {};
  if (sub.maintainer_composition?.tier === "Weak" || sub.maintainer_composition?.tier === "Critical") {
    recs.push({title: "贡献者高度集中", detail: "Top3 贡献占比偏高或来自单一组织，存在 bus factor 风险。fork/二次开发前需评估。"});
  }

  const adopt = dims.adoption || {};
  if (adopt.tier === "Critical") recs.push({title: "采用数据严重不足", detail: "无可衡量的下载/安装数据，star 数与真实使用严重不匹配，可能是高关注低使用项目。"});
  else if (adopt.tier === "Weak") recs.push({title: "采用规模有限", detail: "下载量与关注度比偏低。适合学习参考，但生产采用前需评估生态成熟度。"});

  if (run.ai_collab_health === -1) {
    recs.push({title: "Vibe 风险信号", detail: "项目使用 AI 协作工具但缺少 PR review 与 tests，工程闭环不完整。"});
  } else if (run.ai_collab_health === 1) {
    recs.push({title: "AI 协作成熟", detail: "系统化使用 AI 加速开发但保留 review 与 test 质量闸，加分项。"});
  }

  if ((run.low_substance_signals || []).length >= 3) {
    recs.push({title: `已触发 ${run.low_substance_signals.length} 条低实质信号`, detail: "Code Substance 已根据 Rubric §7 强制降一档。"});
  }

  return recs.map(r => `
    <div class="rec-item">
      <div class="rec-title">${escapeHtml(r.title)}</div>
      <div class="rec-detail">${escapeHtml(r.detail)}</div>
    </div>
  `).join("");
}

function renderUsage(usage) {
  if (!usage) return "";
  const cacheRate = usage.prompt_tokens > 0
    ? Math.round((usage.cached_tokens / usage.prompt_tokens) * 100)
    : 0;
  return `
    <div class="usage-stats">
      <span><span class="stat-label">turns:</span> <span class="stat-value">${usage.turns ?? "?"}</span></span>
      <span><span class="stat-label">tokens:</span> <span class="stat-value">${(usage.total_tokens ?? 0).toLocaleString()}</span></span>
      <span><span class="stat-label">cached:</span> <span class="stat-value">${cacheRate}%</span></span>
      <span><span class="stat-label">cost:</span> <span class="stat-value">$${(usage.estimated_cost_usd ?? 0).toFixed(3)}</span></span>
    </div>
  `;
}

const SEV_LABEL = {
  ok: "✓ 通过校验",
  minor: "⚠ 次要问题",
  major: "✗ 重大问题",
  skipped: "—— 校验未运行",
};

function renderCritique(c) {
  if (!c) return "";
  const sev = c.severity || "skipped";
  const sevLabel = SEV_LABEL[sev] || sev;
  const issues = c.issues || [];
  return `
    <div class="critique ${sev}">
      <div class="critique-title">Critic 自我校验：${escapeHtml(sevLabel)}</div>
      ${issues.length === 0 ? '<div style="color:var(--text-dim);font-size:13px">未发现问题</div>' : ""}
      ${issues.map(i => `<div class="critique-issue">${escapeHtml(typeof i === "string" ? i : JSON.stringify(i))}</div>`).join("")}
    </div>
  `;
}

function renderTierDiff(beforeVerdict, afterVerdict) {
  if (!beforeVerdict || !afterVerdict) return "";
  const beforeDims = beforeVerdict.dimensions || {};
  const afterDims = afterVerdict.dimensions || {};
  const changes = [];
  for (const dim of DIMS) {
    const b = beforeDims[dim] || {};
    const a = afterDims[dim] || {};
    const bt = b.tier || b.modifier || null;
    const at = a.tier || a.modifier || null;
    if (bt !== at) changes.push({ dim, before: bt, after: at });
  }

  // Also check headline / verdict change
  const verdictChanged = beforeVerdict.verdict !== afterVerdict.verdict;

  if (changes.length === 0 && !verdictChanged) {
    return `<div class="dim-diff"><div class="dim-diff-empty">维度档位与 verdict 均未变化（仅修正了 evidence / headline / formatting）</div></div>`;
  }

  let html = `<div class="dim-diff"><div class="dim-diff-title">📊 修正前后对比</div>`;
  if (verdictChanged) {
    html += `<div class="dim-diff-row">
      <span class="dim-name">Verdict</span>
      <span class="tier-badge tier-${beforeVerdict.verdict || ''}">${escapeHtml(beforeVerdict.verdict || '-')}</span>
      <span class="arrow">→</span>
      <span class="tier-badge tier-${afterVerdict.verdict || ''}">${escapeHtml(afterVerdict.verdict || '-')}</span>
    </div>`;
  }
  for (const c of changes) {
    html += `<div class="dim-diff-row">
      <span class="dim-name">${DIM_LABELS[c.dim] || c.dim}</span>
      <span class="tier-badge ${tierClass(c.before)}">${escapeHtml(c.before || '-')}</span>
      <span class="arrow">→</span>
      <span class="tier-badge ${tierClass(c.after)}">${escapeHtml(c.after || '-')}</span>
    </div>`;
  }
  html += `</div>`;
  return html;
}

function renderCritiqueStep(label, sev, issues) {
  const sevClass = sev || "skipped";
  return `
    <div class="critique-step ${sevClass}">
      <div class="step-head">
        <span class="step-label">${escapeHtml(label)}</span>
        <span class="step-badge ${sevClass}">${escapeHtml(SEV_LABEL[sev] || sev || "—")}</span>
        <span style="color:var(--text-dim);font-size:12px">${(issues || []).length} 个 issue</span>
      </div>
      ${(issues || []).map(i => `<div class="critique-issue">${escapeHtml(typeof i === "string" ? i : JSON.stringify(i))}</div>`).join("")}
    </div>
  `;
}

function renderCritiqueHistory(history, finalRun) {
  // No history or only one pass: fall back to simple rendering
  if (!Array.isArray(history) || history.length <= 1) {
    return renderCritique(finalRun._critique);
  }

  // Multi-step: render each retry stacked
  let html = `<div class="critique-history">`;
  for (let i = 0; i < history.length; i++) {
    const h = history[i];
    const label = i === 0 ? `第 ${i + 1} 轮（初次提交）` : `第 ${i + 1} 轮（critic-retry 后）`;
    html += renderCritiqueStep(label, h.severity, h.issues);

    // Between two consecutive entries: show what changed
    if (i < history.length - 1) {
      const before = h.verdict_snapshot;
      const after = history[i + 1].verdict_snapshot || finalRun;
      html += `<div class="diff-arrow">↓ critic 反馈触发 agent 修正 ↓</div>`;
      html += renderTierDiff(before, after);
    }
  }
  html += `</div>`;
  return html;
}

function compactJson(obj, max = 600) {
  let s;
  try { s = JSON.stringify(JSON.parse(obj)); } catch { s = String(obj); }
  return s.length > max ? s.slice(0, max) + "… (+" + (s.length - max) + " chars)" : s;
}

function renderTrace(trace) {
  if (!trace || !Array.isArray(trace.messages)) return "";
  const messages = trace.messages;
  const usageLog = trace.usage_log || [];

  // Group messages by turn (each assistant message starts a turn)
  const turns = [];
  let currentTurn = null;
  for (const m of messages) {
    if (m.role === "assistant") {
      if (currentTurn) turns.push(currentTurn);
      currentTurn = { assistant: m, tools: [] };
    } else if (m.role === "tool") {
      if (currentTurn) currentTurn.tools.push(m);
    }
  }
  if (currentTurn) turns.push(currentTurn);

  let html = "";
  turns.forEach((t, idx) => {
    const usage = usageLog[idx] || {};
    const promptTok = usage.prompt_tokens || 0;
    const compTok = usage.completion_tokens || 0;
    const cached = (usage.prompt_tokens_details || {}).cached_tokens || 0;
    const cacheTag = cached > 0 ? ` · cached ${cached}` : "";
    const tcs = t.assistant.tool_calls || [];

    // Build tool blocks
    let toolBlocks = "";
    for (const tc of tcs) {
      const fn = tc.function || {};
      const name = fn.name || "?";
      let argsStr = "";
      try { argsStr = JSON.stringify(JSON.parse(fn.arguments || "{}"), null, 2); } catch { argsStr = fn.arguments || ""; }
      // Find matching tool result
      const matchTool = t.tools.find(tm => tm.tool_call_id === tc.id);
      const resultStr = matchTool ? compactJson(matchTool.content, 500) : "(no result captured)";
      const isVerdict = name === "submit_verdict";
      toolBlocks += `
        <div class="trace-tool ${isVerdict ? 'verdict' : ''}">
          <div class="tool-name">${escapeHtml(name)}${isVerdict ? " ✓" : ""}</div>
          <div class="tool-args">args: ${escapeHtml(argsStr.length > 400 ? argsStr.slice(0, 400) + "…" : argsStr)}</div>
          ${!isVerdict ? `<div class="tool-result">↳ ${escapeHtml(resultStr)}</div>` : ""}
        </div>
      `;
    }

    const textContent = t.assistant.content;
    const textBlock = textContent && typeof textContent === "string" && textContent.trim()
      ? `<div class="trace-assistant-text">"${escapeHtml(textContent.slice(0, 300))}${textContent.length > 300 ? "…" : ""}"</div>`
      : "";

    html += `
      <div class="trace-turn">
        <div class="trace-turn-head">
          <span class="turn-label">Turn ${idx + 1}</span>
          <span class="turn-meta">${tcs.length} tool call${tcs.length === 1 ? '' : 's'} · ${promptTok}+${compTok} tokens${cacheTag}</span>
        </div>
        ${textBlock}
        ${toolBlocks}
      </div>
    `;
  });

  return html;
}

function renderDetail(d) {
  const main = document.getElementById("detail");
  const run = d.agent_run || {};
  const verdict = run.verdict || "—";
  const project = run.project || d.name;

  let html = `
    <div class="verdict-banner ${verdict}">
      <div class="verdict-label">${verdict}</div>
      <div class="headline">${escapeHtml(run.headline || "—")}</div>
    </div>
    <div class="meta">
      <strong>${escapeHtml(project)}</strong>
      ${project.includes("/") ? `· <a href="https://github.com/${project}" target="_blank">GitHub ↗</a>` : ""}
      · 模型 <code>${escapeHtml(run._model || "?")}</code>
      ${run._tool_calls ? `· ${run._tool_calls} tool calls / ${run._turns} turns` : ""}
      <button class="rerun-btn" id="rerun-btn" data-name="${escapeHtml(d.name || "")}">↻ 重新评估</button>
    </div>

    ${renderUsage(run._usage)}

    <div class="badge-row">
      ${run.ai_collab_health !== undefined ? `<span class="badge ${run.ai_collab_health > 0 ? 'pos' : run.ai_collab_health < 0 ? 'neg' : ''}">AI 协作健康度: ${run.ai_collab_health > 0 ? '+' : ''}${run.ai_collab_health}</span>` : ""}
      ${(run.low_substance_signals || []).length ? `<span class="badge neg">低实质信号: ${run.low_substance_signals.length}</span>` : `<span class="badge pos">无低实质信号</span>`}
      ${(run.red_flags || []).length ? `<span class="badge neg">红线: ${run.red_flags.length}</span>` : ""}
      ${run._critique ? `<span class="badge ${run._critique.severity === 'ok' ? 'pos' : run._critique.severity === 'major' ? 'neg' : ''}">Critic: ${escapeHtml(run._critique.severity)}</span>` : ""}
    </div>

    <h2 class="section">维度评分</h2>
    <div class="dimensions">
      ${DIMS.map(k => renderDimRow(k, (run.dimensions || {})[k])).join("")}
    </div>

    <h2 class="section">建议</h2>
    <div class="recommendations">${renderRecommendations(run)}</div>
  `;

  if ((run.low_substance_signals || []).length) {
    html += `<h2 class="section">低实质信号</h2>`;
    for (const s of run.low_substance_signals) {
      html += `<div class="signal-row bad">${escapeHtml(typeof s === "string" ? s : JSON.stringify(s))}</div>`;
    }
  }

  if (run.red_flags && run.red_flags.length) {
    html += `<h2 class="section">红线 / Red Flags</h2>`;
    for (const f of run.red_flags) {
      html += `<div class="signal-row bad">${escapeHtml(typeof f === "string" ? f : JSON.stringify(f))}</div>`;
    }
  }

  if (run._critique) {
    const retries = run._critic_retries || 0;
    const titleSuffix = retries > 0 ? `（${retries} 次修正）` : "";
    html += `
      <h2 class="section" style="display:flex;align-items:center;flex-wrap:wrap">
        <span>自我校验（Critic）${titleSuffix}</span>
        <button class="iterate-btn" id="iterate-btn" data-name="${escapeHtml(d.name || "")}" title="再跑一轮 critic：如果发现 major 问题则触发 agent 修正一次">
          ↻ 再迭代一轮
        </button>
      </h2>
    `;
    if (Array.isArray(run._critique_history) && run._critique_history.length > 1) {
      html += renderCritiqueHistory(run._critique_history, run);
    } else {
      html += renderCritique(run._critique);
    }
  } else if (d.trace) {
    // Verdict exists but no _critique — allow manual trigger anyway
    html += `
      <h2 class="section" style="display:flex;align-items:center;flex-wrap:wrap">
        <span>自我校验（Critic）</span>
        <button class="iterate-btn" id="iterate-btn" data-name="${escapeHtml(d.name || "")}" title="还未跑过 critic，手动触发">
          ↻ 触发 critic
        </button>
      </h2>
      <div style="color:var(--text-dim);font-size:13px;padding:8px 0">未跑过自我校验。点击上方按钮触发。</div>
    `;
  }

  if (d.card_md) {
    html += `<details><summary>查看原始 metric card (markdown)</summary><pre>${escapeHtml(d.card_md)}</pre></details>`;
  }
  html += `<details><summary>查看 agent 完整输出 JSON</summary><pre>${escapeHtml(JSON.stringify(run, null, 2))}</pre></details>`;

  // Trace at the very bottom, always expanded
  if (d.trace) {
    const msgCount = (d.trace.messages || []).length;
    html += `
      <h2 class="section" style="margin-top:28px">
        推理轨迹（Trace）
        <span style="font-weight:normal;text-transform:none;color:var(--text-dim);font-size:12px;letter-spacing:0">
          · ${msgCount} 条消息 · ${(d.trace.usage_log || []).length} 轮 LLM 调用
        </span>
      </h2>
      <div>${renderTrace(d.trace)}</div>
    `;
  }

  main.innerHTML = html;

  // Wire up buttons (re-bound each render since innerHTML replaces them)
  const rerunBtn = document.getElementById("rerun-btn");
  if (rerunBtn) rerunBtn.addEventListener("click", handleRerun);
  const iterateBtn = document.getElementById("iterate-btn");
  if (iterateBtn) iterateBtn.addEventListener("click", handleIterate);
}

async function handleIterate(e) {
  const btn = e.currentTarget;
  const name = btn.dataset.name;
  if (!name) return;
  btn.disabled = true;
  btn.textContent = "↻ 校验中…";
  const sel = document.getElementById("model-select");
  const model = sel ? sel.value : null;
  const toast = showInfo(`正在跑一轮 critic（如发现 major 会触发修正），约 30-60 秒…`);

  try {
    const r = await fetch("/api/critic-iterate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, model }),
    });
    const data = await r.json();
    toast.remove();
    if (!r.ok || data.error) {
      showError(data.error || "迭代失败");
      if (data.stderr) console.error(data.stderr);
      return;
    }
    activeProject = data.name;
    await loadProjects();
    renderDetail(data);
    const result = data.iteration_result;
    const sev = data.new_severity || "?";
    if (result === "no_revision_needed") {
      showInfo(`本轮 critic = ${sev}，verdict 未修改`);
    } else if (result === "revised") {
      showInfo(`本轮 critic 触发修正：${data.issues_addressed} 个 issue → 新 severity = ${sev}`);
    }
  } catch (err) {
    toast.remove();
    showError("迭代请求失败: " + err.message);
  } finally {
    btn.disabled = false;
    btn.textContent = "↻ 再迭代一轮";
  }
}

async function handleRerun(e) {
  const btn = e.currentTarget;
  const name = btn.dataset.name;
  if (!name) return;
  btn.disabled = true;
  btn.textContent = "↻ 评估中…";
  const sel = document.getElementById("model-select");
  const model = sel ? sel.value : null;
  const toast = showInfo(`正在用 ${model || "默认模型"} 重新评估 ${name}，约 30-90 秒…`);

  try {
    const r = await fetch("/api/rerun", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, model }),
    });
    const data = await r.json();
    toast.remove();
    if (!r.ok || data.error) {
      showError(data.error || "重跑失败");
      if (data.stderr) console.error(data.stderr);
      return;
    }
    activeProject = data.name;
    await loadProjects();
    renderDetail(data);
  } catch (err) {
    toast.remove();
    showError("重跑请求失败: " + err.message);
  } finally {
    btn.disabled = false;
    btn.textContent = "↻ 重新评估";
  }
}

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, m => ({
    '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'
  }[m]));
}

function showError(msg) {
  const t = document.createElement("div");
  t.className = "toast error";
  t.textContent = msg;
  document.body.appendChild(t);
  setTimeout(() => t.remove(), 5000);
}

function showInfo(msg) {
  const t = document.createElement("div");
  t.className = "toast";
  t.textContent = msg;
  document.body.appendChild(t);
  return t;
}

document.getElementById("eval-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const input = document.getElementById("repo-input");
  const btn = document.getElementById("eval-btn");
  const repo = input.value.trim();
  if (!repo) return;

  btn.disabled = true;
  btn.textContent = "评估中…";
  const toast = showInfo("正在抓取 GitHub 数据并调用 agent，约 30-90 秒…");

  const model = document.getElementById("model-select").value;
  try {
    const r = await fetch("/api/evaluate", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({repo_url: repo, model})
    });
    const data = await r.json();
    toast.remove();
    if (!r.ok || data.error) {
      showError(data.error || "评估失败");
      if (data.stderr) console.error(data.stderr);
      return;
    }
    activeProject = data.name;
    await loadProjects();
    renderDetail(data);
    input.value = "";
  } catch (err) {
    toast.remove();
    showError("请求失败: " + err.message);
  } finally {
    btn.disabled = false;
    btn.textContent = "评估";
  }
});

loadModels();
loadProjects();
