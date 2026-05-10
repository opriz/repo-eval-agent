#!/usr/bin/env python3
"""Run agent_loop on all eval cards, saving outputs to agent-runs/v1/."""
import json
import re
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from agent_loop import run_agent  # type: ignore

CARDS = ROOT / "eval-cards"
RUNS = ROOT / "agent-runs"
V1_DIR = RUNS / "v1"
TRACES_V1 = V1_DIR / "traces"
V1_DIR.mkdir(exist_ok=True)
TRACES_V1.mkdir(exist_ok=True)


# Hints for repos where pypi/import names differ from defaults
HINTS = {
    "langchain-ai/langchain":            {"pypi": "langchain"},
    "BerriAI/litellm":                   {"pypi": "litellm"},
    "ggerganov/llama.cpp":               {"brew": "llama.cpp"},
    "run-llama/llama_index":             {"pypi": "llama-index", "import_name": "llama_index"},
    "Significant-Gravitas/AutoGPT":      {"docker": "significantgravitas/auto-gpt"},
    "crewAIInc/crewAI":                  {"pypi": "crewai"},
    "yoheinakajima/babyagi":             {"pypi": "babyagi"},
    "AntonOsika/gpt-engineer":           {"pypi": "gpt-engineer", "import_name": "gpt_engineer"},
    "geekan/MetaGPT":                    {"pypi": "metagpt"},
    "Aider-AI/aider":                    {"pypi": "aider-chat", "import_name": "aider"},
    "OpenHands/OpenHands":               {"pypi": "openhands-ai", "import_name": "openhands"},
    "microsoft/autogen":                 {"pypi": "autogen-agentchat", "import_name": "autogen_agentchat"},
    "vercel/ai":                         {"npm": "ai"},
    "openai/openai-agents-python":       {"pypi": "openai-agents", "import_name": "agents"},
    "stanfordnlp/dspy":                  {"pypi": "dspy", "import_name": "dspy"},
}


def parse_repo(card_path: Path) -> tuple[str, str] | None:
    text = card_path.read_text()
    m = re.search(r"github\.com/([\w.-]+)/([\w.-]+?)(?:[\s/)?#]|$)", text)
    if not m:
        return None
    return m.group(1), m.group(2)


def main():
    targets = sorted(CARDS.glob("*.md"))
    print(f"Running v1 on {len(targets)} repos", file=sys.stderr)

    for i, card in enumerate(targets, 1):
        parsed = parse_repo(card)
        if not parsed:
            print(f"[{i}/{len(targets)}] skip {card.stem} (no URL)", file=sys.stderr)
            continue
        owner, repo = parsed
        target = f"{owner}/{repo}"
        out = V1_DIR / f"{owner}-{repo}.json"
        if out.exists():
            print(f"[{i}/{len(targets)}] skip {target} (already in v1/)", file=sys.stderr)
            continue
        extra = HINTS.get(target, {})
        print(f"\n[{i}/{len(targets)}] === {target} ===", file=sys.stderr)
        try:
            t0 = time.time()
            result = run_agent(owner, repo, model=__import__("agent_loop").DEFAULT_MODEL, extra_args=extra, run_critic=True)
            elapsed = time.time() - t0
            out.write_text(json.dumps(result, indent=2, ensure_ascii=False))
            # Move trace to v1/traces/
            trace_src = RUNS / "traces" / f"{owner}-{repo}.json"
            if trace_src.exists():
                shutil.move(str(trace_src), str(TRACES_V1 / f"{owner}-{repo}.json"))
            print(f"  ✓ {result.get('verdict')} ({result.get('_turns')} turns, "
                  f"${result.get('_usage', {}).get('estimated_cost_usd', 0)}, {elapsed:.0f}s)",
                  file=sys.stderr)
        except Exception as e:
            print(f"  ✗ failed: {e}", file=sys.stderr)
        time.sleep(2)


if __name__ == "__main__":
    main()
