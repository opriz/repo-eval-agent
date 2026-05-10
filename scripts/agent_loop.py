#!/usr/bin/env python3
"""
Agent v1: tool-based evaluation loop.

Instead of consuming a pre-built eval card, the agent actively explores
the target repo using tools, gathers evidence across turns, and produces
a verdict when it decides it has enough information.

Architecture:
  while turn < max_turns:
      LLM receives messages + tool definitions
      → if LLM returns tool_calls: execute them, append results, continue
      → if LLM returns text content: parse verdict JSON, done

Usage:
  GH_TOKEN=... python3 agent_loop.py owner/repo [--pypi=name] [--npm=name] [--brew=name] [--docker=ns/img]
  python3 agent_loop.py --from-card eval-cards/foo.md   # fallback: pre-fetched card
"""

import json
import os
import re
import statistics
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
RUNS_DIR = ROOT / "agent-runs"
RUBRIC_PATH = ROOT / "RUBRIC.md"
DEFAULT_MODEL = os.environ.get("MODEL", "anthropic/claude-sonnet-4.5")
MAX_TURNS = 12

GQL_URL = "https://api.github.com/graphql"
REST_BASE = "https://api.github.com"
BOT_KEYWORDS = ("bot", "triage", "automated", "dependabot", "codecov", "vercel", "renovate")


def _gh_token() -> str:
    """Lazy-load GH token from env or file."""
    t = os.environ.get("GH_TOKEN", "")
    if t:
        return t.strip()
    token_path = Path.home() / ".config" / "github" / "token"
    if token_path.exists():
        return token_path.read_text().strip()
    return ""


# ── OpenRouter API ──────────────────────────────────────────────────────────

def get_key() -> str:
    k = os.environ.get("OPENROUTER_API_KEY")
    if k:
        return k.strip()
    key_path = Path.home() / ".config" / "openrouter" / "key"
    if key_path.exists():
        raw = key_path.read_text().strip()
        if "=" in raw:
            raw = raw.split("=", 1)[1].strip().strip('"').strip("'")
        return raw
    sys.exit("No OpenRouter key. Set OPENROUTER_API_KEY or place at ~/.config/openrouter/key")


def call_llm(model: str, messages: list, tools: list | None = None) -> dict:
    """Call OpenRouter chat completions. Returns the full response JSON.

    For Anthropic-routed models, the system message is sent as a multipart
    content block with cache_control to enable prompt caching across turns.
    Other providers ignore cache_control silently.
    """
    # Inject cache_control on the system message (Anthropic prompt caching).
    # Only the first message; others are short and not worth caching.
    cached_messages = []
    for i, m in enumerate(messages):
        if i == 0 and m.get("role") == "system" and isinstance(m.get("content"), str):
            cached_messages.append({
                "role": "system",
                "content": [
                    {"type": "text", "text": m["content"], "cache_control": {"type": "ephemeral"}}
                ],
            })
        else:
            cached_messages.append(m)

    payload = {
        "model": model,
        "messages": cached_messages,
        "max_tokens": 4096,
        "temperature": 0.1,
    }
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"

    last_err: Exception | None = None
    for attempt in range(3):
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
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                data = json.loads(r.read())
            if "error" in data:
                # API-level errors that retry won't help with (auth, bad model)
                err_msg = str(data["error"])
                if any(s in err_msg.lower() for s in ("auth", "invalid", "not found", "bad request")):
                    raise RuntimeError(f"API error: {data['error']}")
                last_err = RuntimeError(f"API error: {data['error']}")
            else:
                return data
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            last_err = e
        if attempt < 2:
            wait = 2 ** attempt
            print(f"    ⚠ LLM call failed ({last_err}); retrying in {wait}s", file=sys.stderr)
            time.sleep(wait)
    raise RuntimeError(f"LLM call failed after 3 attempts: {last_err}")


# ── Tool implementations ────────────────────────────────────────────────────

def _gql(query: str) -> dict:
    req = urllib.request.Request(
        GQL_URL,
        data=json.dumps({"query": query}).encode(),
        headers={
            "Authorization": f"Bearer {_gh_token()}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def _rest(path: str) -> dict | list:
    req = urllib.request.Request(
        f"{REST_BASE}{path}",
        headers={"Authorization": f"Bearer {_gh_token()}"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def _is_bot(name: str | None) -> bool:
    if not name:
        return True
    return any(k in name.lower() for k in BOT_KEYWORDS)


def tool_get_repo_basic_info(owner: str, repo: str) -> str:
    """Fetch stars, forks, language, archived status, root file tree."""
    q = f"""{{
      repository(owner:"{owner}", name:"{repo}") {{
        stargazerCount forkCount watchers {{ totalCount }}
        diskUsage primaryLanguage {{ name }}
        pushedAt createdAt isArchived
        mentionableUsers {{ totalCount }}
        readme: object(expression: "HEAD:README.md") {{ ... on Blob {{ byteSize }} }}
        root: object(expression: "HEAD:") {{ ... on Tree {{ entries {{ name type }} }} }}
        ci: object(expression: "HEAD:.github/workflows") {{ ... on Tree {{ entries {{ name }} }} }}
      }}
    }}"""
    data = _gql(q)["data"]["repository"]
    if not data:
        return json.dumps({"error": "repo not found or token lacks access"}, ensure_ascii=False)

    root_entries = (data.get("root") or {}).get("entries", []) or []
    has_tests = any(e["name"].lower() in ("tests", "test") and e["type"] == "tree" for e in root_entries)
    ci_count = len((data.get("ci") or {}).get("entries", []) or [])
    readme_size = data.get("readme", {}).get("byteSize", 0) if data.get("readme") else 0

    return json.dumps({
        "stars": data["stargazerCount"],
        "forks": data["forkCount"],
        "watchers": data["watchers"]["totalCount"],
        "primary_language": (data.get("primaryLanguage") or {}).get("name", "N/A"),
        "disk_usage_mb": round(data["diskUsage"] / 1024, 1),
        "created_at": data["createdAt"][:10],
        "last_push": data["pushedAt"][:10],
        "archived": data.get("isArchived", False),
        "mentionable_users": data["mentionableUsers"]["totalCount"],
        "top_level_dirs": [e["name"] for e in root_entries if e["type"] == "tree"][:20],
        "has_tests_dir": has_tests,
        "ci_workflows_count": ci_count,
        "readme_bytes": readme_size,
    }, ensure_ascii=False)


def tool_get_maintenance_activity(owner: str, repo: str) -> str:
    """Fetch commit counts and release history."""
    now = datetime.now(timezone.utc)
    d30 = (now - timedelta(days=30)).strftime("%Y-%m-%dT00:00:00Z")
    d90 = (now - timedelta(days=90)).strftime("%Y-%m-%dT00:00:00Z")
    d365 = (now - timedelta(days=365)).strftime("%Y-%m-%dT00:00:00Z")

    q = f"""{{
      repository(owner:"{owner}", name:"{repo}") {{
        defaultBranchRef {{ target {{ ... on Commit {{
          last30: history(since: "{d30}") {{ totalCount }}
          last90: history(since: "{d90}") {{ totalCount }}
          last365: history(since: "{d365}") {{ totalCount }}
          total: history {{ totalCount }}
        }} }} }}
        releases(first: 20, orderBy: {{field: CREATED_AT, direction: DESC}}) {{
          totalCount nodes {{ createdAt tagName }}
        }}
      }}
    }}"""
    data = _gql(q)["data"]["repository"]
    if not data:
        return json.dumps({"error": "repo not found"})

    head = data["defaultBranchRef"]["target"]
    releases = data["releases"]
    last_release = releases["nodes"][0] if releases["nodes"] else None

    # Speed ratio: 30d/(90d/3) — >1 means accelerating
    c30 = head["last30"]["totalCount"]
    c90 = head["last90"]["totalCount"]
    ratio = round(c30 / (c90 / 3), 2) if c90 > 0 else None

    return json.dumps({
        "commits_30d": c30,
        "commits_90d": c90,
        "commits_365d": head["last365"]["totalCount"],
        "commits_total": head["total"]["totalCount"],
        "speed_ratio_30d_vs_90d_avg": ratio,
        "release_count": releases["totalCount"],
        "last_release": {
            "tag": last_release["tagName"],
            "date": last_release["createdAt"][:10],
        } if last_release else None,
    }, ensure_ascii=False)


def tool_get_community_health(owner: str, repo: str) -> str:
    """Fetch contributors, issue response stats, and PR review depth."""
    # Contributors via REST
    contrib_raw = _rest(f"/repos/{owner}/{repo}/contributors?per_page=100")
    if isinstance(contrib_raw, list):
        humans = [c for c in contrib_raw if not _is_bot(c.get("login"))]
        bots = [c for c in contrib_raw if _is_bot(c.get("login"))]
    else:
        humans, bots = [], []

    total = sum(c["contributions"] for c in humans) if humans else 0
    top3_pct = round(sum(c["contributions"] for c in humans[:3]) / total * 100, 1) if total else 0
    top1_pct = round(humans[0]["contributions"] / total * 100, 1) if humans and total else 0

    # Issues + PRs via GraphQL
    q = f"""{{
      repository(owner:"{owner}", name:"{repo}") {{
        issues(first: 50, states: CLOSED, orderBy: {{field: CREATED_AT, direction: DESC}}) {{
          nodes {{
            createdAt author {{ login }}
            title bodyText
            comments(first: 5) {{ nodes {{ createdAt author {{ login }} }} }}
          }}
        }}
        pullRequests(first: 50, states: MERGED, orderBy: {{field: CREATED_AT, direction: DESC}}) {{
          nodes {{
            createdAt mergedAt
            author {{ login }}
            reviews(first: 10) {{ nodes {{ author {{ login }} state }} }}
            comments(first: 10) {{ nodes {{ author {{ login }} }} }}
          }}
        }}
      }}
    }}"""
    data = _gql(q)["data"]["repository"]
    issues = (data or {}).get("issues", {}).get("nodes", []) or []
    prs = (data or {}).get("pullRequests", {}).get("nodes", []) or []

    # Issue response times (human, non-author)
    resp_times = []
    no_human = 0
    for i in issues:
        author = (i.get("author") or {}).get("login")
        created = datetime.fromisoformat(i["createdAt"].replace("Z", "+00:00"))
        found = False
        for c in (i.get("comments", {}).get("nodes", []) or []):
            ca = (c.get("author") or {}).get("login")
            if _is_bot(ca) or ca == author:
                continue
            ct = datetime.fromisoformat(c["createdAt"].replace("Z", "+00:00"))
            resp_times.append((ct - created).total_seconds() / 3600)
            found = True
            break
        if not found:
            no_human += 1

    # PR review depth
    pr_total = 0
    pr_with_external = 0
    for p in prs:
        if not p.get("mergedAt"):
            continue
        pr_total += 1
        author = (p.get("author") or {}).get("login")
        has_ext = False
        for rv in (p.get("reviews", {}).get("nodes", []) or []):
            ra = (rv.get("author") or {}).get("login")
            if ra and ra != author and not _is_bot(ra):
                has_ext = True
                break
        if not has_ext:
            for cm in (p.get("comments", {}).get("nodes", []) or []):
                ca = (cm.get("author") or {}).get("login")
                if ca and ca != author and not _is_bot(ca):
                    has_ext = True
                    break
        if has_ext:
            pr_with_external += 1

    # Issue quality scan
    real_kw = ["production", "prod", "deploy", "integrate", "crash", "panic", "oom", "memory leak",
               "生产", "部署", "线上", "集成", "接入", "崩溃", "宕机"]
    low_kw = ["how to install", "doesn't work", "can't install", "can't run", "怎么装", "装不上"]
    real_hits = 0
    low_hits = 0
    for i in issues:
        body = (i.get("title", "") + " " + (i.get("bodyText", "") or "")).lower()
        if any(k in body for k in real_kw):
            real_hits += 1
        if any(k in body for k in low_kw):
            low_hits += 1

    return json.dumps({
        "human_contributors": len(humans),
        "bot_contributors": len(bots),
        "top1_contrib_pct": top1_pct,
        "top3_contrib_pct": top3_pct,
        "top5_humans": [f"{c['login']}({c['contributions']})" for c in humans[:5]],
        "top3_bots": [f"{b['login']}({b['contributions']})" for b in bots[:3]] if bots else [],
        "issue_response": {
            "median_hours": round(statistics.median(resp_times), 1) if resp_times else None,
            "mean_hours": round(statistics.mean(resp_times), 1) if resp_times else None,
            "with_human_response": len(resp_times),
            "no_human_in_first_5": no_human,
            "total_sampled": len(issues),
        },
        "pr_review_depth": {
            "merged_prs_sampled": pr_total,
            "with_external_review_or_comment": pr_with_external,
            "external_pct": round(pr_with_external / pr_total * 100, 0) if pr_total else 0,
        },
        "issue_quality": {
            "with_real_usage_keywords": real_hits,
            "low_quality_how_to_install": low_hits,
            "total_sampled": len(issues),
        },
    }, ensure_ascii=False)


def tool_get_code_substance(owner: str, repo: str) -> str:
    """Fetch initial commit info (size, message)."""
    # Get total commit count first to find first commit
    q_count = f"""{{ repository(owner:"{owner}", name:"{repo}") {{
      defaultBranchRef {{ target {{ ... on Commit {{ history {{ totalCount }} }} }} }}
    }} }}"""
    data = _gql(q_count)["data"]["repository"]
    if not data:
        return json.dumps({"error": "repo not found"})

    total = data["defaultBranchRef"]["target"]["history"]["totalCount"]
    try:
        last_page = _rest(f"/repos/{owner}/{repo}/commits?per_page=1&page={total}")
        if isinstance(last_page, list) and last_page:
            sha = last_page[0]["sha"]
            init = _rest(f"/repos/{owner}/{repo}/commits/{sha}")
            return json.dumps({
                "initial_commit": {
                    "date": init["commit"]["author"]["date"][:10],
                    "sha": sha[:7],
                    "additions": init.get("stats", {}).get("additions"),
                    "deletions": init.get("stats", {}).get("deletions"),
                    "files_changed": len(init.get("files", [])),
                    "message": init["commit"]["message"].split("\n")[0][:100],
                }
            }, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"initial_commit": None, "error": str(e)})
    return json.dumps({"initial_commit": None})


def tool_get_adoption_signals(pypi: str = "", npm: str = "", brew: str = "", docker: str = "") -> str:
    """Fetch download stats from package registries."""
    out = {}

    if pypi:
        try:
            req = urllib.request.Request(
                f"https://pypistats.org/api/packages/{pypi}/recent",
                headers={"User-Agent": "Mozilla/5.0 repo-eval-agent"},
            )
            with urllib.request.urlopen(req, timeout=15) as r:
                data = json.loads(r.read())["data"]
                out["pypi"] = {
                    "package": pypi,
                    "last_week": data.get("last_week", 0),
                    "last_month": data.get("last_month", 0),
                }
        except Exception as e:
            out["pypi"] = {"package": pypi, "error": str(e)}

    if npm:
        try:
            req = urllib.request.Request(
                f"https://api.npmjs.org/downloads/point/last-week/{npm}",
                headers={"User-Agent": "Mozilla/5.0 repo-eval-agent"},
            )
            with urllib.request.urlopen(req, timeout=15) as r:
                data = json.loads(r.read())
                out["npm"] = {"package": npm, "last_week": data.get("downloads", 0)}
        except Exception as e:
            out["npm"] = {"package": npm, "error": str(e)}

    if brew:
        try:
            req = urllib.request.Request(
                f"https://formulae.brew.sh/api/formula/{brew}.json",
                headers={"User-Agent": "Mozilla/5.0 repo-eval-agent"},
            )
            with urllib.request.urlopen(req, timeout=15) as r:
                data = json.loads(r.read())
                analytics = data.get("analytics", {}).get("install", {})
                out["homebrew"] = {
                    "formula": brew,
                    "installs_30d": list(analytics.get("30d", {}).values())[0] if analytics.get("30d") else None,
                    "installs_90d": list(analytics.get("90d", {}).values())[0] if analytics.get("90d") else None,
                    "installs_365d": list(analytics.get("365d", {}).values())[0] if analytics.get("365d") else None,
                }
        except Exception as e:
            out["homebrew"] = {"formula": brew, "error": str(e)}

    if docker:
        try:
            parts = docker.split("/", 1)
            ns, img = parts if len(parts) == 2 else ("library", parts[0])
            req = urllib.request.Request(
                f"https://hub.docker.com/v2/repositories/{ns}/{img}/",
                headers={"User-Agent": "Mozilla/5.0 repo-eval-agent"},
            )
            with urllib.request.urlopen(req, timeout=15) as r:
                data = json.loads(r.read())
                out["docker"] = {
                    "image": f"{ns}/{img}",
                    "pull_count": data.get("pull_count"),
                    "last_updated": data.get("last_updated"),
                }
        except Exception as e:
            out["docker"] = {"image": docker, "error": str(e)}

    return json.dumps(out, ensure_ascii=False)


def tool_get_downstream_references(owner: str, repo: str, pypi_name: str = "", npm_name: str = "", import_name: str = "") -> str:
    """Search GitHub code for downstream usage signals."""
    out = {}

    def search_count(query: str) -> int | str:
        try:
            req = urllib.request.Request(
                f"{REST_BASE}/search/code?q={quote(query)}&per_page=1",
                headers={
                    "Authorization": f"Bearer {_gh_token()}",
                    "Accept": "application/vnd.github+json",
                },
            )
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read()).get("total_count", "error")
        except Exception as e:
            return str(e)

    if pypi_name or import_name:
        py_name = import_name or pypi_name.replace("-", "_")
        q = f'"from {py_name}" language:Python'
        out[f"python_from_{py_name}"] = search_count(q)

    if npm_name:
        q = f'"{npm_name}" filename:package.json'
        out[f"npm_package_json_{npm_name}"] = search_count(q)

    # README mentions
    q = f'"{repo}" filename:README.md'
    out[f"readme_mentions_{repo}"] = search_count(q)

    return json.dumps(out, ensure_ascii=False)


# ── Memory tools (read past evaluations as anchors) ─────────────────────────

def _load_past_runs(exclude: str | None = None) -> list[dict]:
    """Load all past agent-run JSONs, except the one being currently re-evaluated."""
    out = []
    for p in sorted(RUNS_DIR.glob("*.json")):
        try:
            d = json.loads(p.read_text())
        except Exception:
            continue
        if exclude and (d.get("project") == exclude or p.stem == exclude.replace("/", "-")):
            continue
        out.append(d)
    return out


def _summarize_past_run(d: dict) -> dict:
    """Extract a compact comparable summary from a past run."""
    dims = d.get("dimensions", {}) or {}

    def t(name):
        v = dims.get(name) or {}
        return v.get("tier") or v.get("modifier")

    return {
        "project": d.get("project", "?"),
        "verdict": d.get("verdict"),
        "headline": d.get("headline", "")[:140],
        "tiers": {
            "maintenance": t("maintenance"),
            "code_substance": t("code_substance"),
            "adoption": t("adoption"),
            "community": t("community"),
            "differentiation": t("differentiation"),
            "trajectory": t("trajectory"),
        },
        "ai_collab_health": d.get("ai_collab_health", 0),
        "low_substance_count": len(d.get("low_substance_signals") or []),
    }


def tool_recall_similar_projects(query: str = "", verdict_filter: str = "", k: int = 5) -> str:
    """Find past evaluations to anchor scoring decisions."""
    runs = _load_past_runs(exclude=getattr(tool_recall_similar_projects, "_current_target", None))
    summaries = [_summarize_past_run(d) for d in runs]

    if verdict_filter:
        summaries = [s for s in summaries if s.get("verdict") == verdict_filter]

    q = (query or "").lower().strip()
    if q:
        terms = [t for t in re.split(r"\s+", q) if t]

        def score(s: dict) -> int:
            blob = (s.get("headline", "") + " " + s.get("project", "")).lower()
            return sum(1 for t in terms if t in blob)
        summaries = sorted(summaries, key=score, reverse=True)
        # If nothing matched, surface that fact
        if summaries and score(summaries[0]) == 0:
            return json.dumps({
                "matched": [],
                "all_available": [s["project"] for s in summaries[:k]],
                "note": "No keyword overlap with query; showing top projects unfiltered. Refine query or use verdict_filter.",
            }, ensure_ascii=False)

    return json.dumps({
        "count": len(summaries[:k]),
        "results": summaries[:k],
    }, ensure_ascii=False)


def tool_compare_to_project(project: str) -> str:
    """Show the full dimension breakdown for a past evaluated project."""
    target = project.strip()
    for p in RUNS_DIR.glob("*.json"):
        try:
            d = json.loads(p.read_text())
        except Exception:
            continue
        if d.get("project") == target or p.stem == target.replace("/", "-"):
            return json.dumps(_summarize_past_run(d), ensure_ascii=False)
    return json.dumps({"error": f"no past evaluation found for '{target}'"}, ensure_ascii=False)


# ── Tool registry ───────────────────────────────────────────────────────────

TOOL_REGISTRY = {
    "get_repo_basic_info": tool_get_repo_basic_info,
    "get_maintenance_activity": tool_get_maintenance_activity,
    "get_community_health": tool_get_community_health,
    "get_code_substance": tool_get_code_substance,
    "get_adoption_signals": tool_get_adoption_signals,
    "get_downstream_references": tool_get_downstream_references,
    "recall_similar_projects": tool_recall_similar_projects,
    "compare_to_project": tool_compare_to_project,
}


def execute_tool(name: str, args: dict) -> str:
    fn = TOOL_REGISTRY.get(name)
    if not fn:
        return json.dumps({"error": f"unknown tool: {name}"})
    try:
        return fn(**args)
    except Exception as e:
        return json.dumps({"error": f"tool execution failed: {e}"}, ensure_ascii=False)


# ── Tool definitions (OpenAI-compatible JSON Schema) ────────────────────────

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "get_repo_basic_info",
            "description": "Get repo overview: stars, forks, language, archived status, creation date, last push, top-level directory structure, tests/ presence, CI workflow count, README size.",
            "parameters": {
                "type": "object",
                "properties": {
                    "owner": {"type": "string", "description": "GitHub owner or org name"},
                    "repo": {"type": "string", "description": "Repository name"},
                },
                "required": ["owner", "repo"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_maintenance_activity",
            "description": "Get commit counts (30d/90d/365d/total), commit speed ratio, release count, and last release date. Core data for Maintenance dimension.",
            "parameters": {
                "type": "object",
                "properties": {
                    "owner": {"type": "string"},
                    "repo": {"type": "string"},
                },
                "required": ["owner", "repo"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_community_health",
            "description": "Get human vs bot contributor breakdown, top-N contributor concentration, issue first-response times, PR external review rate, and issue content quality scan. Core data for Community dimension and low-substance signals.",
            "parameters": {
                "type": "object",
                "properties": {
                    "owner": {"type": "string"},
                    "repo": {"type": "string"},
                },
                "required": ["owner", "repo"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_code_substance",
            "description": "Get initial commit size, date, and message. Use to detect one-shot LLM dumps (>50k lines) or placeholder commits (<50 lines).",
            "parameters": {
                "type": "object",
                "properties": {
                    "owner": {"type": "string"},
                    "repo": {"type": "string"},
                },
                "required": ["owner", "repo"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_adoption_signals",
            "description": "Fetch download/install statistics from PyPI, npm, Homebrew, Docker Hub. Provide whichever package names are known; leave empty strings for unknown ones. Returns weekly/monthly download counts for density calculation.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pypi": {"type": "string", "description": "PyPI package name, e.g. 'langchain'"},
                    "npm": {"type": "string", "description": "npm package name, e.g. 'ai'"},
                    "brew": {"type": "string", "description": "Homebrew formula name, e.g. 'llama.cpp'"},
                    "docker": {"type": "string", "description": "Docker Hub image, e.g. 'langchain/langchain'"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_downstream_references",
            "description": "Search GitHub code for real-world usage: 'from X import' for Python packages, package.json mentions for JS packages, and README mentions of the repo name. Returns file counts as adoption validation signals.",
            "parameters": {
                "type": "object",
                "properties": {
                    "owner": {"type": "string"},
                    "repo": {"type": "string"},
                    "pypi_name": {"type": "string", "description": "PyPI package name for import search"},
                    "npm_name": {"type": "string", "description": "npm package name for package.json search"},
                    "import_name": {"type": "string", "description": "Python import name if different from PyPI name, e.g. 'llama_index' for 'llama-index'"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "recall_similar_projects",
            "description": "Look up past evaluations to anchor your scoring. Use BEFORE finalizing a tier when you want a comparable case (e.g., 'similar Python AI framework around 50k stars'). Returns up to k summaries with verdict, headline, dimension tiers — useful to avoid scoring drift across runs.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Free-text query, e.g. 'Python agent framework, slowing maintenance, 50k stars'. Matches against past projects' headlines and names."},
                    "verdict_filter": {"type": "string", "enum": ["", "Healthy", "Promising", "Risky", "Avoid"], "description": "Optional: only return past projects with this verdict (e.g., to find a clear Risky anchor)."},
                    "k": {"type": "integer", "description": "Max results (default 5)."},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "compare_to_project",
            "description": "Fetch the full past evaluation for one specific project (by 'owner/repo'). Use to compare your in-progress scoring against a known anchor: 'is this project really worse than langchain on Adoption?'",
            "parameters": {
                "type": "object",
                "properties": {
                    "project": {"type": "string", "description": "owner/repo, e.g. 'langchain-ai/langchain'"},
                },
                "required": ["project"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "submit_verdict",
            "description": "Submit the final evaluation after all evidence is gathered. Call this when you have scored every dimension (Maintenance, Code Substance, Adoption, Community with sub-dimensions, Differentiation, Trajectory). Output the complete JSON verdict.",
            "parameters": {
                "type": "object",
                "properties": {
                    "project": {"type": "string", "description": "owner/repo"},
                    "snapshot_date": {"type": "string", "description": "YYYY-MM-DD"},
                    "verdict": {"type": "string", "enum": ["Healthy", "Promising", "Risky", "Avoid"]},
                    "headline": {"type": "string", "description": "One-line summary judgment"},
                    "dimensions": {
                        "type": "object",
                        "properties": {
                            "maintenance": {
                                "type": "object",
                                "properties": {
                                    "tier": {"type": "string", "enum": ["Strong", "OK", "Weak", "Critical"]},
                                    "evidence": {"type": "array", "items": {"type": "string"}},
                                },
                                "required": ["tier", "evidence"],
                            },
                            "code_substance": {
                                "type": "object",
                                "properties": {
                                    "tier": {"type": "string", "enum": ["Strong", "OK", "Weak", "Critical"]},
                                    "evidence": {"type": "array", "items": {"type": "string"}},
                                },
                                "required": ["tier", "evidence"],
                            },
                            "adoption": {
                                "type": "object",
                                "properties": {
                                    "tier": {"type": "string", "enum": ["Strong", "OK", "Weak", "Critical"]},
                                    "evidence": {"type": "array", "items": {"type": "string"}},
                                },
                                "required": ["tier", "evidence"],
                            },
                            "community": {
                                "type": "object",
                                "properties": {
                                    "tier": {"type": "string", "enum": ["Strong", "OK", "Weak", "Critical"]},
                                    "sub": {
                                        "type": "object",
                                        "properties": {
                                            "maintainer_composition": {
                                                "type": "object",
                                                "properties": {
                                                    "tier": {"type": "string", "enum": ["Strong", "OK", "Weak", "Critical"]},
                                                    "evidence": {"type": "array", "items": {"type": "string"}},
                                                },
                                                "required": ["tier", "evidence"],
                                            },
                                            "adoption_density": {
                                                "type": "object",
                                                "properties": {
                                                    "tier": {"type": "string", "enum": ["Strong", "OK", "Weak", "Critical"]},
                                                    "evidence": {"type": "array", "items": {"type": "string"}},
                                                },
                                                "required": ["tier", "evidence"],
                                            },
                                        },
                                        "required": ["maintainer_composition", "adoption_density"],
                                    },
                                },
                                "required": ["tier", "sub"],
                            },
                            "differentiation": {
                                "type": "object",
                                "properties": {
                                    "tier": {"type": "string", "enum": ["Strong", "OK", "Weak", "Critical"]},
                                    "evidence": {"type": "array", "items": {"type": "string"}},
                                },
                                "required": ["tier", "evidence"],
                            },
                            "trajectory": {
                                "type": "object",
                                "properties": {
                                    "modifier": {"type": "string", "enum": ["+", "0", "-"]},
                                    "evidence": {"type": "array", "items": {"type": "string"}},
                                },
                                "required": ["modifier", "evidence"],
                            },
                        },
                        "required": ["maintenance", "code_substance", "adoption", "community", "differentiation", "trajectory"],
                    },
                    "low_substance_signals": {"type": "array", "items": {"type": "string"}},
                    "ai_collab_health": {"type": "integer", "enum": [-1, 0, 1]},
                    "red_flags": {"type": "array", "items": {"type": "string"}},
                    "data_sources_used": {"type": "array", "items": {"type": "string"}},
                    "data_sources_unavailable": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["project", "snapshot_date", "verdict", "headline", "dimensions", "low_substance_signals", "ai_collab_health", "red_flags", "data_sources_used", "data_sources_unavailable"],
            },
        },
    },
]


# ── System prompt ───────────────────────────────────────────────────────────

def build_system_prompt(rubric_text: str, owner: str, repo: str, extra_args: dict) -> str:
    """Build the system prompt: rubric rules + tool usage instructions."""
    return f"""You are a rigorous open-source AI project evaluator. Your task is to evaluate {owner}/{repo}
and produce a verdict (Healthy / Promising / Risky / Avoid) with dimension-level scores.

You have access to tools that fetch live data from GitHub and package registries.
Use them to gather evidence before submitting your verdict. Do NOT guess —
call tools for every dimension you need data for.

## Evaluation rubric (condensed)

The full rubric is below. Key rules:

### Maintenance
- Critical: 365d ≤ 5 commits, last push > 6mo, archived
- Weak: 30d ≤ 30 commits & 3x slowdown, issue response > 168h
- OK: 30d 50+ commits, stable rhythm
- Strong: 2+ OK triggers & top3 < 50%

### Code Substance
- Critical: no tests/ & no CI, initial commit > 50k lines
- Weak: no tests/, marketing-heavy README
- OK: CI + tests + basic docs
- Strong: monorepo / 10+ CI workflows / AGENTS.md/ARCHITECTURE.md

### Adoption (multi-source weighted downloads/star/week)
- Critical: no measurable download data
- Weak: < 30
- OK: 30-200
- Strong: > 200
Source weights: PyPI/npm 1.0, Homebrew 0.8, Docker 0.6

### Community (two sub-dimensions)
- Maintainer Composition: Critical if single author or top1 > 80%
- Adoption Density: reuses Adoption tier

### Differentiation (LLM judgment)
- Critical: shallow wrapper of another project
- Weak: 5+ similar projects, unclear unique value
- OK: clear functional boundary vs competitors
- Strong: original methodology, exclusive niche

### Trajectory (modifier)
- +: accelerating commits, new contributors, rising release frequency
- 0: stable
- -: 30d < 33% of 90d avg, key contributors leaving

### Low-substance signals (≥ 3 triggers Code Substance downgrade)
- PR review missing (<20% external), no tests, CI decoration
- Issues low quality (>70% "how to install"), downstream refs very low
- Marketing README, unfair benchmarks, claims don't match reality
- Solo author, bot top contributor, PR internal merge

### Red lines (hard → Avoid)
- Archived, publicly abandoned, known malware, 365d 0 commits + 0 releases

### AI collaboration health (separate modifier, +1/0/-1)
- +1: AI config present + PR review + tests
- -1: AI config present but no review & no tests

### Verdict aggregation
- Healthy: all ≥ OK, ≥ 2 Strong, trajectory ≠ -
- Promising: ≤ 1 Weak, 0 Critical, trajectory ≥ 0
- Risky: ≥ 2 Weak OR 1 Critical (non-maintenance/adoption) OR trajectory -
- Avoid: Maintenance Critical OR Adoption Critical + ≥ 2 other Weak OR hard red line

## Process
1. Call get_repo_basic_info to get an overview
2. Call get_maintenance_activity, get_community_health, get_code_substance
3. If package names are known ({extra_args}), call get_adoption_signals and get_downstream_references
4. For borderline tier decisions, call recall_similar_projects to anchor against past evaluations
5. Score all dimensions based on the data
6. Call submit_verdict with the complete JSON

{extra_args_str(extra_args)}

## Notes
- The condensed rubric above is sufficient for tier assignment. Cite actual numbers from tool results in evidence strings — do not paraphrase or round excessively.
- When uncertain at a tier boundary, prefer the lower (stricter) tier and explain in evidence.
"""


def extra_args_str(args: dict) -> str:
    parts = []
    if args.get("pypi"):
        parts.append(f"PyPI package: `{args['pypi']}`")
    if args.get("npm"):
        parts.append(f"npm package: `{args['npm']}`")
    if args.get("brew"):
        parts.append(f"Homebrew formula: `{args['brew']}`")
    if args.get("docker"):
        parts.append(f"Docker image: `{args['docker']}`")
    if args.get("import_name"):
        parts.append(f"Python import name: `{args['import_name']}` (note: different from PyPI name)")
    if parts:
        return "Known package identifiers:\n" + "\n".join(f"- {p}" for p in parts)
    return ""


# ── Agent loop ──────────────────────────────────────────────────────────────

def _save_trace(name: str, messages: list, usage_log: list) -> Path:
    trace_dir = RUNS_DIR / "traces"
    trace_dir.mkdir(exist_ok=True)
    p = trace_dir / f"{name}.json"
    p.write_text(json.dumps({
        "messages": messages,
        "usage_log": usage_log,
    }, indent=2, ensure_ascii=False))
    return p


def _aggregate_usage(usage_log: list) -> dict:
    """Sum tokens across turns and add a rough cost estimate."""
    total_prompt = sum(u.get("prompt_tokens", 0) for u in usage_log)
    total_completion = sum(u.get("completion_tokens", 0) for u in usage_log)
    total_cached = sum((u.get("prompt_tokens_details") or {}).get("cached_tokens", 0) for u in usage_log)
    # Sonnet 4.5 pricing as a default heuristic; users can recompute.
    # uncached input $3/1M, cached input $0.30/1M, output $15/1M
    uncached_prompt = max(total_prompt - total_cached, 0)
    cost = uncached_prompt * 3e-6 + total_cached * 0.3e-6 + total_completion * 15e-6
    return {
        "turns": len(usage_log),
        "prompt_tokens": total_prompt,
        "cached_tokens": total_cached,
        "completion_tokens": total_completion,
        "total_tokens": total_prompt + total_completion,
        "estimated_cost_usd": round(cost, 4),
    }


def _agent_session(messages: list, model: str, usage_log: list, start_turn: int = 1) -> tuple[dict, int, int]:
    """Run the agent loop until submit_verdict is called.

    Mutates `messages` and `usage_log` in place. Returns (verdict_args, tool_call_count, last_turn_number).
    Raises RuntimeError if no verdict is submitted within MAX_TURNS.
    """
    tool_call_count = 0
    for turn in range(start_turn, start_turn + MAX_TURNS):
        print(f"  [turn {turn}] calling LLM...", file=sys.stderr, end=" ")
        t0 = time.time()
        resp = call_llm(model, messages, TOOL_SCHEMAS)
        elapsed = time.time() - t0

        choice = resp["choices"][0]
        msg = choice["message"]

        # Check cache stats
        usage = resp.get("usage", {}) or {}
        usage_log.append(usage)
        cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0)
        cache_info = f"(cached: {cached} tokens)" if cached else ""

        # Tool calls?
        if msg.get("tool_calls"):
            tool_calls = msg["tool_calls"]
            names = [tc["function"]["name"] for tc in tool_calls]
            print(f"{len(tool_calls)} tool call(s): {names} {cache_info} ({elapsed:.1f}s)", file=sys.stderr)

            # Append assistant message with tool calls
            messages.append({
                "role": "assistant",
                "content": msg.get("content"),
                "tool_calls": [
                    {
                        "id": tc["id"],
                        "type": "function",
                        "function": tc["function"],
                    }
                    for tc in tool_calls
                ],
            })

            # Process non-verdict tools first; record verdict if present (return after).
            verdict_call = None
            for tc in tool_calls:
                fn_name = tc["function"]["name"]
                try:
                    fn_args = json.loads(tc["function"]["arguments"])
                except json.JSONDecodeError as e:
                    print(f"    └ {fn_name}: BAD ARGS ({e}); skipping", file=sys.stderr)
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc["id"],
                        "content": json.dumps({"error": f"invalid arguments JSON: {e}"}),
                    })
                    continue
                tool_call_count += 1

                if fn_name == "submit_verdict":
                    # Defer; emit a tool result so the message history stays valid.
                    verdict_call = (tc["id"], fn_args)
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc["id"],
                        "content": json.dumps({"status": "verdict accepted"}),
                    })
                    continue

                # Execute regular tool
                result = execute_tool(fn_name, fn_args)
                result_preview = result[:120] + "..." if len(result) > 120 else result
                print(f"    └ {fn_name}: {result_preview}", file=sys.stderr)

                messages.append({
                    "role": "tool",
                    "tool_call_id": tc["id"],
                    "content": result,
                })

            # If verdict was submitted this turn, return raw args + counts.
            if verdict_call is not None:
                _, fn_args = verdict_call
                print(f"  ✓ verdict submitted ({elapsed:.1f}s)", file=sys.stderr)
                return fn_args, tool_call_count, turn
        else:
            # No tool calls — LLM might have produced verdict directly
            content = msg.get("content", "")
            print(f"text response {cache_info} ({elapsed:.1f}s)", file=sys.stderr)
            # Try to extract JSON from text fallback (rare)
            try:
                json_match = re.search(r"\{.*\}", content, re.DOTALL)
                if json_match:
                    parsed = json.loads(json_match.group(0))
                    return parsed, tool_call_count, turn
            except json.JSONDecodeError:
                pass
            messages.append({"role": "assistant", "content": content})
            messages.append({"role": "user", "content": "Please call submit_verdict with the complete evaluation JSON, or continue gathering data with tools."})

    raise RuntimeError(f"Agent did not produce verdict after {MAX_TURNS} turns")


def run_agent(owner: str, repo: str, model: str, extra_args: dict, run_critic: bool = True,
              max_critic_retries: int | None = None) -> dict:
    """Top-level orchestrator: agent session + critic-driven retry loop."""
    if max_critic_retries is None:
        max_critic_retries = MAX_CRITIC_RETRIES

    rubric = RUBRIC_PATH.read_text()
    system = build_system_prompt(rubric, owner, repo, extra_args)

    # Tag the recall tool with current target so it excludes self-comparisons
    tool_recall_similar_projects._current_target = f"{owner}/{repo}"  # type: ignore[attr-defined]

    messages: list = [
        {"role": "system", "content": system},
        {"role": "user", "content": f"Evaluate https://github.com/{owner}/{repo}. Use the tools to gather evidence, then call submit_verdict. Consider calling recall_similar_projects to anchor borderline tier decisions against past evaluations."},
    ]
    usage_log: list = []
    total_tool_calls = 0
    critic_history: list = []
    start_turn = 1

    for retry in range(max_critic_retries + 1):  # 1 original + N retries
        verdict_args, tc_count, last_turn = _agent_session(messages, model, usage_log, start_turn)
        total_tool_calls += tc_count
        start_turn = last_turn + 1

        if not run_critic:
            critique = None
            break

        critique = run_critique(verdict_args, messages, model)
        # Snapshot the verdict at this point so we can show before/after diffs
        critic_history.append({
            "retry": retry,
            "verdict_snapshot": dict(verdict_args),
            **critique,
        })

        sev = critique.get("severity")
        if sev != "major":
            break  # ok / minor / skipped → accept

        if retry >= max_critic_retries:
            print(f"  ⚠ max critic retries ({max_critic_retries}) reached; keeping verdict despite major issues", file=sys.stderr)
            break

        # Inject critique back to main agent for revision
        issues = critique.get("issues", [])
        print(f"  ↻ critic-retry {retry + 1}/{max_critic_retries}: feeding {len(issues)} major issues back to agent", file=sys.stderr)
        messages.append({
            "role": "user",
            "content": (
                "A critic reviewed your verdict against the rubric and found MAJOR issues. "
                "Please revise your verdict by calling submit_verdict again, addressing each issue. "
                "If you need additional data, call more tools first. Issues:\n\n"
                + "\n".join(f"{i+1}. {issue}" for i, issue in enumerate(issues))
            ),
        })

    # Finalize
    parsed = dict(verdict_args)
    parsed["_model"] = model
    parsed["_turns"] = last_turn
    parsed["_tool_calls"] = total_tool_calls
    parsed["_usage"] = _aggregate_usage(usage_log)
    if critique is not None:
        parsed["_critique"] = critique
        if len(critic_history) > 1:
            parsed["_critique_history"] = critic_history
        parsed["_critic_retries"] = max(0, len(critic_history) - 1)
    trace_path = _save_trace(f"{owner}-{repo}", messages, usage_log)
    parsed["_trace_path"] = str(trace_path.relative_to(ROOT))
    return parsed


# ── Critic二轮 (self-verification) ──────────────────────────────────────────

CRITIC_MODEL = os.environ.get("CRITIC_MODEL", "anthropic/claude-haiku-4.5")
MAX_CRITIC_RETRIES = int(os.environ.get("MAX_CRITIC_RETRIES", "1"))


def run_critique(verdict: dict, messages: list, model: str) -> dict:
    """Second-pass review: check the verdict against the tool evidence the agent saw.

    Looks for: hallucinated numbers, tier assignments that violate the Rubric,
    missing red flags. Returns {issues: [...], severity: ok|minor|major}.
    """
    # Extract tool results from the message log as the "evidence"
    tool_evidence = []
    for m in messages:
        if m.get("role") == "tool":
            tool_evidence.append({
                "tool_call_id": m.get("tool_call_id"),
                "content": m.get("content", "")[:2000],  # cap to keep critic prompt small
            })

    rubric = RUBRIC_PATH.read_text()
    system = (
        "You are a critic. You will receive (1) a verdict JSON produced by another agent, "
        "and (2) the raw tool-call results that agent saw. Your job is to find FACTUAL "
        "issues — numbers cited in the verdict that don't appear in the tool data, tier "
        "assignments that violate the Rubric thresholds, missing red flags, or unsupported "
        "claims in evidence strings. Be strict but specific.\n\n"
        "Output ONLY a JSON object: {\"severity\": \"ok\"|\"minor\"|\"major\", "
        "\"issues\": [\"specific issue 1\", \"specific issue 2\", ...]}.\n\n"
        "Use 'ok' when no issues found. 'minor' for cosmetic / phrasing issues. "
        "'major' for factual contradictions or rubric violations.\n\n"
        "RUBRIC (for tier threshold checks):\n\n" + rubric[:6000]
    )
    user_msg = (
        "Verdict JSON:\n```json\n"
        + json.dumps({k: v for k, v in verdict.items() if not k.startswith("_")}, ensure_ascii=False, indent=2)
        + "\n```\n\nTool results the agent saw:\n```json\n"
        + json.dumps(tool_evidence, ensure_ascii=False, indent=2)[:12000]
        + "\n```\n\nFind any factual or rubric inconsistencies. Output JSON only."
    )

    print(f"  [critic] reviewing with {CRITIC_MODEL}...", file=sys.stderr, end=" ")
    t0 = time.time()
    try:
        resp = call_llm(CRITIC_MODEL, [
            {"role": "system", "content": system},
            {"role": "user", "content": user_msg},
        ])
    except Exception as e:
        print(f"failed: {e}", file=sys.stderr)
        return {"severity": "skipped", "issues": [f"critic call failed: {e}"]}
    elapsed = time.time() - t0

    raw = resp["choices"][0]["message"].get("content", "")
    raw = re.sub(r"^```(?:json)?\s*", "", raw.strip())
    raw = re.sub(r"\s*```\s*$", "", raw)
    m = re.search(r"\{.*\}", raw, re.DOTALL)
    if not m:
        print(f"no JSON ({elapsed:.1f}s)", file=sys.stderr)
        return {"severity": "skipped", "issues": ["critic returned non-JSON"]}
    try:
        parsed = json.loads(m.group(0))
    except json.JSONDecodeError:
        print(f"bad JSON ({elapsed:.1f}s)", file=sys.stderr)
        return {"severity": "skipped", "issues": ["critic returned malformed JSON"]}

    sev = parsed.get("severity", "?")
    n_issues = len(parsed.get("issues", []) or [])
    print(f"{sev} ({n_issues} issues, {elapsed:.1f}s)", file=sys.stderr)
    return parsed


# ── Manual: one more critic+revise iteration on existing verdict ────────────

def _strip_underscore_keys(d: dict) -> dict:
    return {k: v for k, v in d.items() if not k.startswith("_")}


def iterate_critic_once(name: str, override_model: str | None = None) -> dict:
    """Run ONE more critic pass on an existing verdict, with optional revision if major.

    Behavior:
      1. Load existing run + trace from disk
      2. Run critic on current verdict
      3. If severity != major: append to critique_history, save, return
      4. If severity == major: inject issues to messages, run agent_session ONCE,
         then critic again on the revised verdict, append both entries, save, return

    Returns the same {name, agent_run, trace} shape as the GET /api/projects/<name>.
    """
    safe = re.sub(r"[^A-Za-z0-9._-]", "", name)
    run_path = RUNS_DIR / f"{safe}.json"
    trace_path = RUNS_DIR / "traces" / f"{safe}.json"
    if not run_path.exists():
        return {"error": f"no prior run for '{safe}'"}
    if not trace_path.exists():
        return {"error": f"no trace for '{safe}' — was this generated by v1 agent_loop? Manual iterate requires the trace to continue the conversation."}

    current = json.loads(run_path.read_text())
    trace = json.loads(trace_path.read_text())
    messages: list = list(trace.get("messages") or [])
    usage_log: list = list(trace.get("usage_log") or [])

    project = current.get("project")
    if not project or "/" not in project:
        return {"error": "current run lacks valid 'project' field"}
    owner, repo = project.split("/", 1)
    model = override_model or current.get("_model") or DEFAULT_MODEL

    # Tag memory tool with current target
    tool_recall_similar_projects._current_target = project  # type: ignore[attr-defined]

    # Build / extend critique_history
    history = list(current.get("_critique_history") or [])
    # If history is empty but there's a single _critique, materialize it as retry=0
    if not history and current.get("_critique"):
        history = [{
            "retry": 0,
            "verdict_snapshot": _strip_underscore_keys(current),
            **(current.get("_critique") or {}),
        }]
    next_retry = max((h.get("retry", -1) for h in history), default=-1) + 1

    # 1. Critic on current verdict
    print(f"  [manual-iter] running critic on current verdict (retry={next_retry})...", file=sys.stderr)
    critique = run_critique(current, messages, model)
    sev = critique.get("severity")

    # 2. If not major, just record and return
    if sev != "major":
        history.append({
            "retry": next_retry,
            "verdict_snapshot": _strip_underscore_keys(current),
            **critique,
        })
        current["_critique"] = critique
        current["_critique_history"] = history
        current["_critic_retries"] = next_retry
        run_path.write_text(json.dumps(current, indent=2, ensure_ascii=False))
        return {
            "name": safe,
            "agent_run": current,
            "trace": {"messages": messages, "usage_log": usage_log},
            "iteration_result": "no_revision_needed",
            "new_severity": sev,
        }

    # 3. Major → inject critique, re-run agent for one more session, critic again
    print(f"  [manual-iter] critic=major, injecting {len(critique.get('issues', []))} issues for revision", file=sys.stderr)
    history.append({
        "retry": next_retry,
        "verdict_snapshot": _strip_underscore_keys(current),
        **critique,
    })
    issues = critique.get("issues", [])
    messages.append({
        "role": "user",
        "content": (
            "A reviewer identified MAJOR issues with your verdict. "
            "Please revise by calling submit_verdict again, addressing each issue. "
            "If you need additional data, call more tools first.\n\nIssues:\n\n"
            + "\n".join(f"{i+1}. {issue}" for i, issue in enumerate(issues))
        ),
    })

    new_verdict_args, tc_count, last_turn = _agent_session(
        messages, model, usage_log,
        start_turn=(current.get("_turns") or 1) + 1,
    )

    # 4. Critic on revised verdict
    final_critique = run_critique(new_verdict_args, messages, model)
    history.append({
        "retry": next_retry + 1,
        "verdict_snapshot": dict(new_verdict_args),
        **final_critique,
    })

    # 5. Build final result
    result = dict(new_verdict_args)
    result["_model"] = model
    result["_turns"] = last_turn
    result["_tool_calls"] = (current.get("_tool_calls") or 0) + tc_count
    result["_usage"] = _aggregate_usage(usage_log)
    result["_critique"] = final_critique
    result["_critique_history"] = history
    result["_critic_retries"] = next_retry + 1
    if current.get("_eval_args"):
        result["_eval_args"] = current["_eval_args"]

    run_path.write_text(json.dumps(result, indent=2, ensure_ascii=False))
    new_trace_path = _save_trace(f"{owner}-{repo}", messages, usage_log)
    result["_trace_path"] = str(new_trace_path.relative_to(ROOT))

    return {
        "name": safe,
        "agent_run": result,
        "trace": {"messages": messages, "usage_log": usage_log},
        "iteration_result": "revised",
        "new_severity": final_critique.get("severity"),
        "issues_addressed": len(issues),
    }


# ── Fallback: use pre-built card ────────────────────────────────────────────

def run_from_card(card_path: Path, model: str) -> dict:
    """Evaluate using a pre-fetched eval card (one-shot, no tools)."""
    card_text = card_path.read_text()
    rubric = RUBRIC_PATH.read_text()
    parts = card_text.split("## 你的评分")
    card_data = parts[0].rstrip()

    system = (
        "You are a strict open-source project evaluator. Apply the Rubric strictly. "
        "Output ONLY a JSON object matching the schema in the Rubric, no prose before or after.\n\n"
        + rubric
    )
    user = (
        "Apply the Rubric to the project below. Output ONLY a JSON object.\n\n"
        "Required fields: project, snapshot_date, verdict, headline, dimensions, "
        "low_substance_signals, ai_collab_health, red_flags, data_sources_used, "
        "data_sources_unavailable.\n\n"
        "Project card:\n\n" + card_data
    )

    print(f"  → calling {model} (from card)...", file=sys.stderr)
    resp = call_llm(model, [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ])
    raw = resp["choices"][0]["message"]["content"]
    m = re.search(r"\{.*\}", raw, re.DOTALL)
    if not m:
        raise ValueError(f"No JSON in response: {raw[:200]}")
    parsed = json.loads(m.group(0))
    parsed["_model"] = model
    parsed["_raw_response"] = raw
    return parsed


# ── CLI ─────────────────────────────────────────────────────────────────────

def parse_args(argv: list) -> dict:
    """Returns {owner, repo, pypi, npm, brew, docker, import_name, from_card, model, all_, no_critic}."""
    out = {"owner": None, "repo": None, "pypi": None, "npm": None, "brew": None,
           "docker": None, "import_name": None, "from_card": None, "model": DEFAULT_MODEL,
           "all_": False, "no_critic": False}
    for a in argv[1:]:
        if a == "--all":
            out["all_"] = True
        elif a == "--no-critic":
            out["no_critic"] = True
        elif a.startswith("--from-card="):
            out["from_card"] = a.split("=", 1)[1]
        elif a.startswith("--model="):
            out["model"] = a.split("=", 1)[1]
        elif a.startswith("--pypi="):
            out["pypi"] = a.split("=", 1)[1]
        elif a.startswith("--npm="):
            out["npm"] = a.split("=", 1)[1]
        elif a.startswith("--brew="):
            out["brew"] = a.split("=", 1)[1]
        elif a.startswith("--docker="):
            out["docker"] = a.split("=", 1)[1]
        elif a.startswith("--import="):
            out["import_name"] = a.split("=", 1)[1]
        elif not a.startswith("--") and "/" in a and not out["owner"]:
            out["owner"], out["repo"] = a.split("/", 1)
    return out


def main():
    args = parse_args(sys.argv)

    if not _gh_token():
        print("Warning: GH_TOKEN not set. GitHub API calls will fail.", file=sys.stderr)

    RUNS_DIR.mkdir(exist_ok=True)

    # --all: run tool-agent on all existing eval cards' repos
    if args["all_"]:
        cards_dir = ROOT / "eval-cards"
        for card_path in sorted(cards_dir.glob("*.md")):
            # Parse owner/repo from the card's GitHub URL line, not the filename
            # (filenames like "Aider-AI-aider.md" can't be split unambiguously).
            text = card_path.read_text()
            m = re.search(r"github\.com/([\w.-]+)/([\w.-]+?)(?:[\s/)?#]|$)", text)
            if not m:
                print(f"  ✗ no github URL in {card_path.name}; skipping", file=sys.stderr)
                continue
            owner, repo = m.group(1), m.group(2)
            print(f"\n=== {owner}/{repo} ===", file=sys.stderr)
            try:
                result = run_agent(owner, repo, args["model"], {}, run_critic=not args["no_critic"])
                out_path = RUNS_DIR / f"{card_path.stem}.json"
                out_path.write_text(json.dumps(result, indent=2, ensure_ascii=False))
                print(f"  ✓ verdict = {result.get('verdict', '?')} ({result.get('_turns')} turns, {result.get('_tool_calls')} tool calls)", file=sys.stderr)
            except Exception as e:
                print(f"  ✗ failed: {e}", file=sys.stderr)
            time.sleep(1)
        return

    # --from-card: one-shot evaluation from pre-built card
    if args["from_card"]:
        card_path = Path(args["from_card"])
        if not card_path.exists():
            sys.exit(f"Card not found: {card_path}")
        result = run_from_card(card_path, args["model"])
        name = card_path.stem
        out_path = RUNS_DIR / f"{name}.json"
        out_path.write_text(json.dumps(result, indent=2, ensure_ascii=False))
        print(f"  ✓ {name}: verdict = {result.get('verdict', '?')}", file=sys.stderr)
        return

    # Default: tool-agent evaluation of a repo
    if not args["owner"]:
        sys.exit("Usage: agent_loop.py owner/repo [--pypi=name] [--npm=name] [--brew=name] [--docker=ns/img]\n"
                 "       agent_loop.py --from-card=eval-cards/foo.md\n"
                 "       agent_loop.py --all")

    owner, repo = args["owner"], args["repo"]
    extra = {k: v for k, v in [("pypi", args["pypi"]), ("npm", args["npm"]),
                                ("brew", args["brew"]), ("docker", args["docker"]),
                                ("import_name", args["import_name"])] if v}
    print(f"=== {owner}/{repo} === (model: {args['model']})", file=sys.stderr)
    result = run_agent(owner, repo, args["model"], extra, run_critic=not args["no_critic"])
    name = f"{owner}-{repo}"
    out_path = RUNS_DIR / f"{name}.json"
    out_path.write_text(json.dumps(result, indent=2, ensure_ascii=False))
    print(f"\n✓ {name}: verdict = {result.get('verdict', '?')} "
          f"({result.get('_turns')} turns, {result.get('_tool_calls')} tool calls)", file=sys.stderr)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
