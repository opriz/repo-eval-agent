#!/usr/bin/env python3
"""
Local HTTP server for the repo-eval-agent web UI.

Endpoints:
  GET  /                       → web/index.html
  GET  /api/projects           → list summary of all evaluated projects
  GET  /api/projects/<name>    → full card markdown + agent-run JSON for <name>
  POST /api/evaluate           → body {repo_url, pypi?, npm?, brew?, docker?, import_name?}
                                 → runs fetch_card + run_agent, returns full result

Run:
  GH_TOKEN=$(cat ~/.config/github/token) python3 scripts/server.py
  open http://localhost:8765
"""
import json
import os
import re
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
CARDS = ROOT / "eval-cards"
RUNS = ROOT / "agent-runs"
WEB = ROOT / "web"
PORT = int(os.environ.get("PORT", 8765))

# 可选的预置模型列表（OpenRouter 路由）。env MODEL_OPTIONS 可覆盖（逗号分隔）。
DEFAULT_MODELS = [
    "anthropic/claude-sonnet-4.5",
    "anthropic/claude-opus-4.5",
    "anthropic/claude-haiku-4.5",
    "openai/gpt-5",
    "openai/gpt-5-mini",
    "google/gemini-3-pro",
    "deepseek/deepseek-v4",
    "qwen/qwen3.6-plus",
]
MODEL_OPTIONS = [m.strip() for m in os.environ.get("MODEL_OPTIONS", ",".join(DEFAULT_MODELS)).split(",") if m.strip()]
DEFAULT_MODEL = os.environ.get("MODEL") or MODEL_OPTIONS[0]


def load_summary() -> list:
    out = []
    for run in sorted(RUNS.glob("*.json")):
        try:
            d = json.loads(run.read_text())
        except Exception:
            continue
        name = run.stem
        card_path = CARDS / f"{name}.md"
        out.append({
            "name": name,
            "project": d.get("project", name),
            "verdict": d.get("verdict"),
            "headline": d.get("headline", ""),
            "ai_collab_health": d.get("ai_collab_health", 0),
            "low_substance_count": len(d.get("low_substance_signals", []) or []),
            "critique_severity": (d.get("_critique") or {}).get("severity"),
            "model": d.get("_model"),
            "turns": d.get("_turns"),
            "tool_calls": d.get("_tool_calls"),
            "card_exists": card_path.exists(),
        })
    return out


def load_detail(name: str) -> dict:
    safe = re.sub(r"[^A-Za-z0-9._-]", "", name)
    card_path = CARDS / f"{safe}.md"
    run_path = RUNS / f"{safe}.json"
    trace_path = RUNS / "traces" / f"{safe}.json"
    out = {"name": safe}
    if card_path.exists():
        out["card_md"] = card_path.read_text()
    if run_path.exists():
        out["agent_run"] = json.loads(run_path.read_text())
    if trace_path.exists():
        try:
            out["trace"] = json.loads(trace_path.read_text())
        except Exception:
            pass
    return out


def evaluate_existing(name: str, override_model: str | None = None) -> dict:
    """Re-run agent on an already-evaluated project, reusing prior package hints."""
    safe = re.sub(r"[^A-Za-z0-9._-]", "", name)
    run_path = RUNS / f"{safe}.json"
    if not run_path.exists():
        return {"error": f"no prior run for '{safe}'"}
    try:
        prior = json.loads(run_path.read_text())
    except Exception as e:
        return {"error": f"failed to read prior run: {e}"}
    project = prior.get("project")
    if not project:
        return {"error": "prior run lacks 'project' field"}
    eval_args = prior.get("_eval_args") or {}
    payload = {
        "repo_url": project,
        "model": override_model or prior.get("_model"),
        "pypi": eval_args.get("pypi"),
        "npm": eval_args.get("npm"),
        "brew": eval_args.get("brew"),
        "docker": eval_args.get("docker"),
        "import_name": eval_args.get("import_name"),
    }
    return evaluate({k: v for k, v in payload.items() if v})


def parse_repo_url(url: str) -> tuple[str, str] | None:
    """Accept https://github.com/owner/repo, owner/repo, or full URL."""
    url = url.strip()
    m = re.search(r"github\.com[/:]([^/]+)/([^/?#.]+)", url)
    if m:
        return m.group(1), m.group(2)
    m = re.match(r"^([\w.-]+)/([\w.-]+)$", url)
    if m:
        return m.group(1), m.group(2)
    return None


def evaluate(payload: dict) -> dict:
    """Run agent_loop (true ReAct agent) for a repo. Optionally also fetch a metric card.

    Payload:
      repo_url (required), model, pypi, npm, brew, docker, import_name,
      fetch_card (bool, default true) — also run fetch_card.py for the card_md preview,
      no_critic (bool, default false) — skip the critic二轮.
    """
    repo = payload.get("repo_url", "").strip()
    parsed = parse_repo_url(repo)
    if not parsed:
        return {"error": "无法解析仓库地址，请用 owner/repo 或完整 GitHub URL"}
    owner, name = parsed
    card_name = f"{owner}-{name}"

    env = os.environ.copy()
    if not env.get("GH_TOKEN"):
        token_path = Path.home() / ".config" / "github" / "token"
        if token_path.exists():
            env["GH_TOKEN"] = token_path.read_text().strip()

    # Optional: also fetch a card for display (preserves the metric overview UI section)
    if payload.get("fetch_card", True):
        fetch_args = ["python3", str(ROOT / "scripts" / "fetch_card.py"), f"{owner}/{name}"]
        for k in ("pypi", "npm", "brew", "docker", "import_name"):
            v = payload.get(k)
            if v:
                fetch_args.append(f"--{k.replace('_name', '')}={v}")
        try:
            subprocess.run(fetch_args, capture_output=True, text=True, timeout=180, env=env)
        except subprocess.TimeoutExpired:
            pass  # card is optional; agent loop has its own data path

    # Run agent loop
    agent_args = ["python3", str(ROOT / "scripts" / "agent_loop.py"), f"{owner}/{name}"]
    for k in ("pypi", "npm", "brew", "docker", "import_name"):
        v = payload.get(k)
        if v:
            agent_args.append(f"--{k.replace('_name', '')}={v}")
    model = payload.get("model") or os.environ.get("MODEL")
    if model:
        agent_args.append(f"--model={model}")
    if payload.get("no_critic"):
        agent_args.append("--no-critic")

    try:
        r2 = subprocess.run(agent_args, capture_output=True, text=True, timeout=600, env=env)
    except subprocess.TimeoutExpired:
        return {"error": "agent 超时（>10min）"}
    if r2.returncode != 0:
        return {"error": "agent 失败", "stderr": r2.stderr[-2000:]}

    run_path = RUNS / f"{card_name}.json"
    if not run_path.exists():
        return {"error": "agent 未输出 JSON", "stderr": r2.stderr[-2000:]}

    # Persist the package hints that produced this run, for later rerun
    run_data = json.loads(run_path.read_text())
    run_data["_eval_args"] = {
        k: payload.get(k) for k in ("pypi", "npm", "brew", "docker", "import_name") if payload.get(k)
    }
    run_path.write_text(json.dumps(run_data, indent=2, ensure_ascii=False))

    out: dict = {
        "name": card_name,
        "agent_run": run_data,
    }
    card_path = CARDS / f"{card_name}.md"
    if card_path.exists():
        out["card_md"] = card_path.read_text()
    trace_path = RUNS / "traces" / f"{card_name}.json"
    if trace_path.exists():
        try:
            out["trace"] = json.loads(trace_path.read_text())
        except Exception:
            pass
    return out


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):  # quiet
        sys.stderr.write(f"  {self.address_string()} - {fmt % args}\n")

    def _send_json(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: Path, mime: str):
        if not path.exists():
            self.send_error(404, "not found")
            return
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/":
            self._send_file(WEB / "index.html", "text/html; charset=utf-8")
        elif url.path == "/api/projects":
            self._send_json(200, load_summary())
        elif url.path == "/api/models":
            self._send_json(200, {"options": MODEL_OPTIONS, "default": DEFAULT_MODEL})
        elif url.path.startswith("/api/projects/"):
            name = url.path.removeprefix("/api/projects/")
            d = load_detail(name)
            if not d.get("card_md") and not d.get("agent_run"):
                self._send_json(404, {"error": "not found"})
            else:
                self._send_json(200, d)
        elif url.path.startswith("/web/"):
            sub = url.path.removeprefix("/web/")
            self._send_file(WEB / sub, "text/css" if sub.endswith(".css") else "application/javascript")
        else:
            self.send_error(404)

    def do_POST(self):
        url = urlparse(self.path)
        length = int(self.headers.get("Content-Length", 0))
        try:
            payload = json.loads(self.rfile.read(length)) if length else {}
        except Exception:
            self._send_json(400, {"error": "bad json"}); return

        if url.path == "/api/evaluate":
            try:
                result = evaluate(payload)
            except Exception as e:
                self._send_json(500, {"error": str(e)}); return
            self._send_json(200 if "error" not in result else 400, result)
            return

        if url.path == "/api/rerun":
            name = payload.get("name", "")
            if not name:
                self._send_json(400, {"error": "missing 'name' in body"}); return
            try:
                result = evaluate_existing(name, override_model=payload.get("model"))
            except Exception as e:
                self._send_json(500, {"error": str(e)}); return
            self._send_json(200 if "error" not in result else 400, result)
            return

        if url.path == "/api/critic-iterate":
            name = payload.get("name", "")
            if not name:
                self._send_json(400, {"error": "missing 'name' in body"}); return
            # Lazy import to avoid loading agent_loop at startup
            sys.path.insert(0, str(ROOT / "scripts"))
            from agent_loop import iterate_critic_once  # type: ignore
            env = os.environ.copy()
            if not env.get("GH_TOKEN"):
                token_path = Path.home() / ".config" / "github" / "token"
                if token_path.exists():
                    env["GH_TOKEN"] = token_path.read_text().strip()
                    os.environ["GH_TOKEN"] = env["GH_TOKEN"]  # for subprocess imports
            try:
                result = iterate_critic_once(name, override_model=payload.get("model"))
            except Exception as e:
                import traceback
                traceback.print_exc()
                self._send_json(500, {"error": str(e)}); return
            self._send_json(200 if "error" not in result else 400, result)
            return

        self.send_error(404)


def main():
    print(f"Serving on http://localhost:{PORT}", file=sys.stderr)
    print(f"  Cards from: {CARDS}", file=sys.stderr)
    print(f"  Runs from:  {RUNS}", file=sys.stderr)
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
