#!/usr/bin/env python3
"""Compare v0 (single-shot LLM) vs v1 (ReAct + critic + memory) outputs.

Reads from agent-runs/v0/*.json and agent-runs/v1/*.json, plus human ground-truth
verdicts from eval-cards/*.md. Prints a multi-section report.
"""
import json
import re
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CARDS = ROOT / "eval-cards"
V0 = ROOT / "agent-runs" / "v0"
V1 = ROOT / "agent-runs" / "v1"

DIMS = ["maintenance", "code_substance", "adoption", "community", "differentiation", "trajectory"]


def parse_human(card_text: str) -> dict:
    out = {"verdict": None, "dimensions": {}}
    m = re.search(r"\*\*总评\*\*[^：]*：\s*([A-Za-z]+)", card_text)
    if m:
        out["verdict"] = m.group(1)
    section = card_text.split("## 你的评分")[-1] if "## 你的评分" in card_text else ""
    key_map = {"Maintenance": "maintenance", "Code Substance": "code_substance",
               "Adoption": "adoption", "Community": "community", "Differentiation": "differentiation"}
    for line in section.splitlines():
        m = re.match(r"\|\s*(Maintenance|Code Substance|Adoption|Community|Differentiation|Trajectory[^|]*)\s*\|\s*([^|]+?)\s*\|", line)
        if m:
            dim_raw = m.group(1).strip()
            tier = m.group(2).strip()
            dim = "trajectory" if dim_raw.startswith("Trajectory") else key_map.get(dim_raw, dim_raw)
            for tok in tier.split():
                if tok in ("Strong", "OK", "Weak", "Critical", "+", "0", "-"):
                    out["dimensions"][dim] = tok
                    break
                m2 = re.match(r"(Strong|OK|Weak|Critical)", tok)
                if m2:
                    out["dimensions"][dim] = m2.group(1)
                    break
    return out


def get_dim_tier(run: dict, dim: str) -> str | None:
    d = (run.get("dimensions") or {}).get(dim) or {}
    return d.get("tier") or d.get("modifier")


def load_set(d: Path) -> dict[str, dict]:
    out = {}
    for f in sorted(d.glob("*.json")):
        try:
            out[f.stem] = json.loads(f.read_text())
        except Exception:
            pass
    return out


def main():
    v0 = load_set(V0)
    v1 = load_set(V1)
    cards = {f.stem: parse_human(f.read_text()) for f in sorted(CARDS.glob("*.md"))}
    keys = sorted(set(v0) | set(v1) | set(cards))

    rows = []
    for k in keys:
        h = cards.get(k, {})
        a = v0.get(k, {})
        b = v1.get(k, {})
        rows.append({
            "name": k,
            "human": h.get("verdict"),
            "v0": a.get("verdict"),
            "v1": b.get("verdict"),
            "v0_dims": {d: get_dim_tier(a, d) for d in DIMS},
            "v1_dims": {d: get_dim_tier(b, d) for d in DIMS},
            "human_dims": h.get("dimensions", {}),
            "v1_critique": (b.get("_critique") or {}).get("severity"),
            "v1_issues": len((b.get("_critique") or {}).get("issues", []) or []),
            "v0_model": a.get("_model"),
            "v1_model": b.get("_model"),
            "v1_turns": b.get("_turns"),
            "v1_tool_calls": b.get("_tool_calls"),
            "v1_cost": (b.get("_usage") or {}).get("estimated_cost_usd"),
            "v1_total_tokens": (b.get("_usage") or {}).get("total_tokens"),
            "v1_cached_tokens": (b.get("_usage") or {}).get("cached_tokens"),
            "v1_used_memory_tools": "_trace_path" in b,  # placeholder; refined below
        })

    # ── Verdict 一致率 ────────────────────────────────────────────────────────
    print("\n" + "=" * 84)
    print("Verdict 比对（vs human ground truth）")
    print("=" * 84)
    print(f"{'project':<38} {'human':<10} {'v0':<10} {'v1':<10} {'critic':<8}")
    print("-" * 84)
    for r in rows:
        h, a, b = r["human"] or "-", r["v0"] or "-", r["v1"] or "-"
        h0 = "✓" if h == a else ("✗" if h and a else " ")
        h1 = "✓" if h == b else ("✗" if h and b else " ")
        print(f"{r['name']:<38} {h:<10} {a + ' ' + h0:<10} {b + ' ' + h1:<10} {r['v1_critique'] or '-':<8}")

    n_with_human = sum(1 for r in rows if r["human"])
    v0_match = sum(1 for r in rows if r["human"] and r["human"] == r["v0"])
    v1_match = sum(1 for r in rows if r["human"] and r["human"] == r["v1"])
    print("-" * 84)
    print(f"verdict 一致率：v0 {v0_match}/{n_with_human} = {v0_match/n_with_human*100:.0f}%, "
          f"v1 {v1_match}/{n_with_human} = {v1_match/n_with_human*100:.0f}%")

    # ── 维度一致率 ────────────────────────────────────────────────────────────
    print("\n" + "=" * 84)
    print("维度档位 一致率（仅在 human 已标的条目上对比）")
    print("=" * 84)
    print(f"{'dimension':<20} {'v0':<14} {'v1':<14}")
    print("-" * 84)
    for d in DIMS:
        v0_n = v0_ok = v1_n = v1_ok = 0
        for r in rows:
            ht = r["human_dims"].get(d)
            if not ht:
                continue
            a = r["v0_dims"].get(d)
            b = r["v1_dims"].get(d)
            if a:
                v0_n += 1
                if a == ht:
                    v0_ok += 1
            if b:
                v1_n += 1
                if b == ht:
                    v1_ok += 1
        v0_str = f"{v0_ok}/{v0_n} ({v0_ok/v0_n*100:.0f}%)" if v0_n else "-"
        v1_str = f"{v1_ok}/{v1_n} ({v1_ok/v1_n*100:.0f}%)" if v1_n else "-"
        print(f"{d:<20} {v0_str:<14} {v1_str:<14}")

    # ── Critic severity 分布 ──────────────────────────────────────────────────
    print("\n" + "=" * 84)
    print("Critic severity 分布（v1 only）")
    print("=" * 84)
    sev_count: dict[str, int] = {}
    issue_total = 0
    for r in rows:
        s = r["v1_critique"]
        if not s:
            continue
        sev_count[s] = sev_count.get(s, 0) + 1
        issue_total += r["v1_issues"]
    for s, c in sorted(sev_count.items()):
        print(f"  {s}: {c}")
    if sev_count:
        n = sum(sev_count.values())
        print(f"  total issues raised: {issue_total} (avg {issue_total/n:.1f}/run)")

    # ── 成本与效率 ────────────────────────────────────────────────────────────
    print("\n" + "=" * 84)
    print("v1 成本/效率")
    print("=" * 84)
    costs = [r["v1_cost"] for r in rows if r["v1_cost"] is not None]
    turns = [r["v1_turns"] for r in rows if r["v1_turns"] is not None]
    tool_calls = [r["v1_tool_calls"] for r in rows if r["v1_tool_calls"] is not None]
    tokens = [r["v1_total_tokens"] for r in rows if r["v1_total_tokens"] is not None]
    cached = [r["v1_cached_tokens"] for r in rows if r["v1_cached_tokens"] is not None]

    def fmt(label, vals, prec=2):
        if not vals:
            print(f"  {label}: n/a"); return
        print(f"  {label}: median={statistics.median(vals):.{prec}f}, "
              f"mean={statistics.mean(vals):.{prec}f}, min={min(vals):.{prec}f}, max={max(vals):.{prec}f}")

    fmt("cost USD", costs, 3)
    fmt("turns", turns, 1)
    fmt("tool calls", tool_calls, 1)
    fmt("total tokens", tokens, 0)
    fmt("cached tokens", cached, 0)
    if tokens and cached:
        cache_rate = sum(cached) / sum(tokens) * 100
        print(f"  overall cache hit rate: {cache_rate:.0f}%")

    total_v1_cost = sum(costs) if costs else 0
    print(f"  TOTAL v1 cost (whole eval set): ${total_v1_cost:.2f}")

    # ── Memory 工具触发率 ────────────────────────────────────────────────────
    print("\n" + "=" * 84)
    print("Memory 工具触发率（v1）— 看 trace 里调过 recall_similar_projects/compare_to_project 没")
    print("=" * 84)
    used_memory = 0
    n_with_trace = 0
    traces_dir = ROOT / "agent-runs" / "v1" / "traces"
    for r in rows:
        tp = traces_dir / f"{r['name']}.json"
        if not tp.exists():
            continue
        n_with_trace += 1
        try:
            t = json.loads(tp.read_text())
        except Exception:
            continue
        for m in t.get("messages", []):
            if m.get("role") != "assistant":
                continue
            for tc in m.get("tool_calls", []) or []:
                if tc.get("function", {}).get("name") in ("recall_similar_projects", "compare_to_project"):
                    used_memory += 1
                    break
            else:
                continue
            break
    print(f"  调用 memory 工具的 run: {used_memory}/{n_with_trace}")

    print("\n" + "=" * 84)


if __name__ == "__main__":
    main()
