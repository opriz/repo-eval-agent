#!/usr/bin/env python3
"""
Agent v0: apply RUBRIC.md to an eval card and produce a verdict JSON.

Backend: OpenRouter (OpenAI-compatible). Reads key from ~/.config/openrouter/key
or OPENROUTER_API_KEY env. Model selectable via --model.

Usage:
  python3 run_agent.py eval-cards/langchain-ai-langchain.md
  python3 run_agent.py --all                       # run all cards
  python3 run_agent.py --all --model=anthropic/claude-sonnet-4.5
  python3 run_agent.py --compare                   # compare prior agent runs vs human verdicts

Outputs go to agent-runs/<card>.json
"""
import json
import os
import re
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUBRIC = ROOT / "RUBRIC.md"
CARDS_DIR = ROOT / "eval-cards"
RUNS_DIR = ROOT / "agent-runs"
DEFAULT_MODEL = os.environ.get("MODEL", "anthropic/claude-sonnet-4.5")
KEY_PATH = Path.home() / ".config" / "openrouter" / "key"


def get_key() -> str:
    k = os.environ.get("OPENROUTER_API_KEY")
    if k:
        return k.strip()
    if KEY_PATH.exists():
        raw = KEY_PATH.read_text().strip()
        # Support both `sk-or-...` and `API_KEY=sk-or-...` formats
        if "=" in raw:
            raw = raw.split("=", 1)[1].strip().strip('"').strip("'")
        return raw
    sys.exit("No OpenRouter key. Set OPENROUTER_API_KEY or place at ~/.config/openrouter/key")


def call_llm(model: str, system: str, user: str, max_tokens: int = 3000) -> str:
    payload = {
        "model": model,
        "cache_control": {"type": "ephemeral", "ttl": "1h"},
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "max_tokens": max_tokens,
        "temperature": 0.1,
    }
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps(payload).encode(),
        headers={
            "Authorization": f"Bearer {get_key()}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/repo-eval-agent",
            "X-Title": "repo-eval-agent",
        },
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        data = json.loads(r.read())
    if "error" in data:
        raise RuntimeError(f"API error: {data['error']}")
    return data["choices"][0]["message"]["content"]


def extract_card_data(card_text: str) -> str:
    """Strip the human scoring section to avoid leakage into agent input."""
    parts = card_text.split("## 你的评分")
    return parts[0].rstrip()


def extract_human_verdict(card_text: str) -> dict:
    """Parse the human-filled verdict + dimensions from the card."""
    out = {"verdict": None, "dimensions": {}}
    m = re.search(r"\*\*总评\*\*[^：]*：\s*(\w+)", card_text)
    if m:
        out["verdict"] = m.group(1)
    # Parse the scoring table
    section = card_text.split("## 你的评分")[-1] if "## 你的评分" in card_text else ""
    for line in section.splitlines():
        m = re.match(r"\|\s*(Maintenance|Code Substance|Adoption|Community|Differentiation|Trajectory[^|]*)\s*\|\s*([^|]+?)\s*\|", line)
        if m:
            dim = m.group(1).strip()
            tier = m.group(2).strip()
            if tier and tier not in ("Strong", "OK", "Weak", "Critical", "+", "0", "-", "+ / 0 / -"):
                tier = tier.split()[0] if tier else None
            if tier in ("Strong", "OK", "Weak", "Critical", "+", "0", "-"):
                out["dimensions"][dim] = tier
    return out


def build_prompt(rubric: str, card_data: str) -> tuple[str, str]:
    system = (
        "You are a strict open-source project evaluator. You will be given a project's "
        "objective metrics card and a Rubric document. Apply the Rubric strictly to score "
        "the project. Output ONLY a JSON object matching the schema in §1 of the Rubric, "
        "with no prose before or after the JSON. Use English keys but Chinese values for "
        "evidence/reasoning fields where natural.\n\n"
        "RUBRIC:\n\n" + rubric
    )
    user = (
        "Apply the Rubric to the project below. Output ONLY a JSON object.\n\n"
        "Required top-level fields: project, snapshot_date, verdict, headline, dimensions, "
        "low_substance_signals, ai_collab_health, red_flags, data_sources_used, "
        "data_sources_unavailable.\n\n"
        "For each dimension, include {tier, evidence: [string]}. For Trajectory use "
        "{modifier: '+'|'0'|'-', evidence}. For Community include the sub object.\n\n"
        "Project card:\n\n" + card_data
    )
    return system, user


def parse_json_response(text: str) -> dict:
    # Strip markdown fences if present
    text = re.sub(r"^```(?:json)?\s*", "", text.strip())
    text = re.sub(r"\s*```\s*$", "", text)
    # Extract first JSON object
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        raise ValueError(f"No JSON found in: {text[:200]}")
    return json.loads(m.group(0))


def run_one(card_path: Path, model: str) -> dict:
    rubric = RUBRIC.read_text()
    card_text = card_path.read_text()
    card_data = extract_card_data(card_text)
    system, user = build_prompt(rubric, card_data)
    print(f"  → calling {model}...", file=sys.stderr)
    raw = call_llm(model, system, user)
    parsed = parse_json_response(raw)
    parsed["_raw_response"] = raw
    parsed["_model"] = model
    return parsed


def compare(model_filter: str | None = None):
    """Compare agent verdicts vs human verdicts."""
    rows = []
    for card_path in sorted(CARDS_DIR.glob("*.md")):
        run_path = RUNS_DIR / (card_path.stem + ".json")
        if not run_path.exists():
            continue
        agent = json.loads(run_path.read_text())
        if model_filter and agent.get("_model") != model_filter:
            continue
        human = extract_human_verdict(card_path.read_text())
        rows.append({
            "project": card_path.stem,
            "human_verdict": human["verdict"],
            "agent_verdict": agent.get("verdict"),
            "match": human["verdict"] == agent.get("verdict"),
            "human_dims": human["dimensions"],
            "agent_dims": {k: (v.get("tier") if isinstance(v, dict) else v) for k, v in agent.get("dimensions", {}).items()},
        })
    print("\n=== Verdict Comparison ===\n")
    print(f"{'Project':<40} {'Human':<12} {'Agent':<12} {'Match'}")
    print("-" * 75)
    matches = 0
    for r in rows:
        ok = "✓" if r["match"] else "✗"
        if r["match"]:
            matches += 1
        print(f"{r['project']:<40} {(r['human_verdict'] or '-'):<12} {(r['agent_verdict'] or '-'):<12} {ok}")
    print("-" * 75)
    print(f"Verdict agreement: {matches}/{len(rows)} = {matches/len(rows)*100:.0f}%" if rows else "No runs found")
    return rows


def main():
    args = sys.argv[1:]
    model = DEFAULT_MODEL
    run_all = False
    do_compare = False
    targets = []
    for a in args:
        if a == "--all":
            run_all = True
        elif a == "--compare":
            do_compare = True
        elif a.startswith("--model="):
            model = a.split("=", 1)[1]
        elif not a.startswith("--"):
            targets.append(Path(a))

    if do_compare:
        compare()
        return

    if run_all:
        targets = sorted(CARDS_DIR.glob("*.md"))
    if not targets:
        sys.exit("Specify a card path, --all, or --compare")

    RUNS_DIR.mkdir(exist_ok=True)
    for t in targets:
        if not t.exists():
            print(f"Skip (not found): {t}", file=sys.stderr)
            continue
        print(f"Running {t.name}...", file=sys.stderr)
        try:
            result = run_one(t, model)
        except Exception as e:
            print(f"  ✗ failed: {e}", file=sys.stderr)
            continue
        out_path = RUNS_DIR / (t.stem + ".json")
        out_path.write_text(json.dumps(result, indent=2, ensure_ascii=False))
        print(f"  ✓ {out_path.name}: verdict = {result.get('verdict', '?')}", file=sys.stderr)
        if run_all:
            time.sleep(2)


if __name__ == "__main__":
    main()
