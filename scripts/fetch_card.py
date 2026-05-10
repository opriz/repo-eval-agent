#!/usr/bin/env python3
"""
Fetch objective metrics for a GitHub repo and emit an eval card (markdown).

Usage:
  GH_TOKEN=$(cat ~/.config/github/token) python3 fetch_card.py owner/repo [pypi_pkg]

If pypi_pkg is omitted, PyPI section is skipped.
Output: ../eval-cards/<owner>-<repo>.md
"""
import json
import os
import sys
import statistics
import urllib.request
import urllib.error
from datetime import datetime, timedelta, timezone
from pathlib import Path

GH_TOKEN = os.environ.get("GH_TOKEN") or ""
if not GH_TOKEN:
    sys.exit("GH_TOKEN env var required")

GQL_URL = "https://api.github.com/graphql"
REST_BASE = "https://api.github.com"

BOT_KEYWORDS = ("bot", "triage", "automated", "dependabot", "codecov", "vercel", "renovate")


def gql(query: str) -> dict:
    req = urllib.request.Request(
        GQL_URL,
        data=json.dumps({"query": query}).encode(),
        headers={
            "Authorization": f"Bearer {GH_TOKEN}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())


def rest(path: str) -> dict | list:
    req = urllib.request.Request(
        f"{REST_BASE}{path}",
        headers={"Authorization": f"Bearer {GH_TOKEN}"},
    )
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())


def is_bot(name: str | None) -> bool:
    if not name:
        return True
    n = name.lower()
    return any(k in n for k in BOT_KEYWORDS)


def fetch_pypi(pkg: str) -> dict | None:
    try:
        req = urllib.request.Request(
            f"https://pypistats.org/api/packages/{pkg}/recent",
            headers={"User-Agent": "Mozilla/5.0 repo-eval-agent"},
        )
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read())["data"]
    except (urllib.error.URLError, KeyError, TimeoutError):
        return None


def fetch_npm(pkg: str) -> dict | None:
    try:
        req = urllib.request.Request(
            f"https://api.npmjs.org/downloads/point/last-week/{pkg}",
            headers={"User-Agent": "Mozilla/5.0 repo-eval-agent"},
        )
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read())  # {downloads, start, end, package}
    except (urllib.error.URLError, KeyError, TimeoutError):
        return None


def fetch_homebrew(formula: str) -> dict | None:
    try:
        req = urllib.request.Request(
            f"https://formulae.brew.sh/api/formula/{formula}.json",
            headers={"User-Agent": "Mozilla/5.0 repo-eval-agent"},
        )
        with urllib.request.urlopen(req, timeout=15) as r:
            data = json.loads(r.read())
            analytics = data.get("analytics", {}).get("install", {})
            return {
                "30d": list(analytics.get("30d", {}).values())[0] if analytics.get("30d") else None,
                "90d": list(analytics.get("90d", {}).values())[0] if analytics.get("90d") else None,
                "365d": list(analytics.get("365d", {}).values())[0] if analytics.get("365d") else None,
            }
    except (urllib.error.URLError, KeyError, TimeoutError, IndexError):
        return None


def fetch_docker(namespace: str, image: str) -> dict | None:
    try:
        req = urllib.request.Request(
            f"https://hub.docker.com/v2/repositories/{namespace}/{image}/",
            headers={"User-Agent": "Mozilla/5.0 repo-eval-agent"},
        )
        with urllib.request.urlopen(req, timeout=15) as r:
            data = json.loads(r.read())
            return {
                "pull_count": data.get("pull_count"),
                "last_updated": data.get("last_updated"),
                "star_count": data.get("star_count"),
            }
    except (urllib.error.URLError, KeyError, TimeoutError):
        return None


def search_code_count(query: str) -> int | None:
    """Returns total_count from GitHub code search; None on failure."""
    try:
        from urllib.parse import quote
        req = urllib.request.Request(
            f"{REST_BASE}/search/code?q={quote(query)}&per_page=1",
            headers={
                "Authorization": f"Bearer {GH_TOKEN}",
                "Accept": "application/vnd.github+json",
            },
        )
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read()).get("total_count")
    except Exception:
        return None


def fetch_downstream_refs(
    owner: str, repo: str, pypi_pkg: str | None, npm_pkg: str | None, import_name: str | None
) -> dict:
    """
    Estimate how widely the project is referenced by other repos.
    Returns dict of {query_label: (query, count_or_None)}.
    Each call uses 1 search-API quota point (limit 30/min).

    For Python: prefer `from {import_name}` since most real usage is
    `from langchain.x import y`, not `import langchain`.
    """
    out = {}
    if pypi_pkg or import_name:
        py_name = import_name or (pypi_pkg.replace("-", "_") if pypi_pkg else None)
        if py_name:
            q = f'"from {py_name}" language:Python'
            out[f"Python `from {py_name}`"] = (q, search_code_count(q))
    if npm_pkg:
        q = f'"{npm_pkg}" filename:package.json'
        out[f"package.json mentioning {npm_pkg}"] = (q, search_code_count(q))
    # Repo-name reference in README (generic fallback)
    q = f'"{repo}" filename:README.md'
    out[f'README mentions of "{repo}"'] = (q, search_code_count(q))
    return out


def fetch_releases_downloads(owner: str, repo: str, n: int = 5) -> dict | None:
    """Sum asset downloads across the most recent N releases."""
    try:
        data = rest(f"/repos/{owner}/{repo}/releases?per_page={n}")
        if not isinstance(data, list) or not data:
            return None
        total = 0
        per_release = []
        for rel in data:
            r_total = sum(a.get("download_count", 0) for a in rel.get("assets", []))
            total += r_total
            per_release.append({"tag": rel.get("tag_name"), "downloads": r_total, "date": rel.get("published_at", "")[:10]})
        return {"total_recent": total, "n_releases": len(data), "per_release": per_release}
    except Exception:
        return None


def fetch_repo(owner: str, repo: str) -> dict:
    now = datetime.now(timezone.utc)
    d30 = (now - timedelta(days=30)).strftime("%Y-%m-%dT00:00:00Z")
    d90 = (now - timedelta(days=90)).strftime("%Y-%m-%dT00:00:00Z")
    d365 = (now - timedelta(days=365)).strftime("%Y-%m-%dT00:00:00Z")

    q1 = f'''{{
      repository(owner:"{owner}", name:"{repo}") {{
        stargazerCount forkCount watchers {{ totalCount }}
        diskUsage primaryLanguage {{ name }}
        pushedAt createdAt isArchived
        mentionableUsers {{ totalCount }}
        defaultBranchRef {{ target {{ ... on Commit {{
          last30: history(since: "{d30}") {{ totalCount }}
          last90: history(since: "{d90}") {{ totalCount }}
          last365: history(since: "{d365}") {{ totalCount }}
          total: history {{ totalCount }}
        }} }} }}
        releases(first: 100, orderBy: {{field: CREATED_AT, direction: DESC}}) {{
          totalCount nodes {{ createdAt tagName }}
        }}
        readme: object(expression: "HEAD:README.md") {{ ... on Blob {{ byteSize }} }}
        root: object(expression: "HEAD:") {{ ... on Tree {{ entries {{ name type }} }} }}
        ci: object(expression: "HEAD:.github/workflows") {{ ... on Tree {{ entries {{ name }} }} }}
      }}
    }}'''

    q2 = f'''{{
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
    }}'''

    r1 = gql(q1)
    r2 = gql(q2)
    repo_data = r1["data"]["repository"]
    if not repo_data:
        sys.exit(f"Repo {owner}/{repo} not found or token lacks access")
    repo_data["_issues"] = r2["data"]["repository"]["issues"]["nodes"]
    repo_data["_prs"] = r2["data"]["repository"]["pullRequests"]["nodes"]

    contrib_raw = rest(f"/repos/{owner}/{repo}/contributors?per_page=100")
    if isinstance(contrib_raw, list):
        # Separate humans from bots; bots reported separately for transparency
        humans = [c for c in contrib_raw if not is_bot(c.get("login"))]
        bots = [c for c in contrib_raw if is_bot(c.get("login"))]
        repo_data["_contributors"] = humans
        repo_data["_contributor_bots"] = bots
    else:
        repo_data["_contributors"] = []
        repo_data["_contributor_bots"] = []

    # Initial commit
    head = repo_data["defaultBranchRef"]["target"]
    total = head["total"]["totalCount"]
    try:
        last_page = rest(f"/repos/{owner}/{repo}/commits?per_page=1&page={total}")
        if isinstance(last_page, list) and last_page:
            sha = last_page[0]["sha"]
            init = rest(f"/repos/{owner}/{repo}/commits/{sha}")
            repo_data["_initial_commit"] = {
                "date": init["commit"]["author"]["date"],
                "sha": sha[:7],
                "additions": init.get("stats", {}).get("additions"),
                "files": len(init.get("files", [])),
                "message": init["commit"]["message"].split("\n")[0][:80],
            }
    except Exception:
        repo_data["_initial_commit"] = None

    return repo_data


def compute_issue_response(issues: list) -> tuple[float | None, float | None, int, int]:
    """Returns (median_h, mean_h, n_human_responses, n_no_human_in_first_5)."""
    times = []
    no_human = 0
    for i in issues:
        author = (i["author"] or {}).get("login")
        created = datetime.fromisoformat(i["createdAt"].replace("Z", "+00:00"))
        found = False
        for c in i["comments"]["nodes"]:
            ca = (c["author"] or {}).get("login")
            if is_bot(ca) or ca == author:
                continue
            ct = datetime.fromisoformat(c["createdAt"].replace("Z", "+00:00"))
            times.append((ct - created).total_seconds() / 3600)
            found = True
            break
        if not found:
            no_human += 1
    if not times:
        return None, None, 0, no_human
    return statistics.median(times), statistics.mean(times), len(times), no_human


def compute_pr_merge(prs: list) -> tuple[float | None, float | None, int]:
    times = []
    for p in prs:
        if p["mergedAt"]:
            c = datetime.fromisoformat(p["createdAt"].replace("Z", "+00:00"))
            m = datetime.fromisoformat(p["mergedAt"].replace("Z", "+00:00"))
            times.append((m - c).total_seconds() / 3600)
    if not times:
        return None, None, 0
    return statistics.median(times), statistics.mean(times), len(times)


def compute_pr_review_depth(prs: list) -> dict:
    """v2 §6.1.1: PR review missing if <20% of merged PRs have non-author review/comment."""
    total = 0
    with_external_review = 0
    with_external_comment = 0
    for p in prs:
        if not p.get("mergedAt"):
            continue
        total += 1
        author = (p.get("author") or {}).get("login")
        # External review (state: APPROVED/CHANGES_REQUESTED/COMMENTED)
        for rv in (p.get("reviews", {}) or {}).get("nodes", []) or []:
            ra = (rv.get("author") or {}).get("login")
            if ra and ra != author and not is_bot(ra):
                with_external_review += 1
                break
        for cm in (p.get("comments", {}) or {}).get("nodes", []) or []:
            ca = (cm.get("author") or {}).get("login")
            if ca and ca != author and not is_bot(ca):
                with_external_comment += 1
                break
    return {
        "total_merged": total,
        "with_external_review": with_external_review,
        "with_external_comment": with_external_comment,
        "review_pct": (with_external_review / total * 100) if total else 0,
        "any_external_pct": (max(with_external_review, with_external_comment) / total * 100) if total else 0,
    }


# v2 §6.2.5: real-usage keyword scan
USAGE_KEYWORDS = {
    "production": ["production", "in prod", "我们生产", "生产环境", "生产用", "线上"],
    "company_use": ["our company", "our team", "we use", "we deployed", "我们公司", "我们团队", "公司在用"],
    "deploy": ["deploy", "deployed", "deployment", "部署", "上线"],
    "integrate": ["integrate", "integration", "in our pipeline", "集成", "接入"],
    "incident": ["crash", "panic", "OOM", "memory leak", "data loss", "崩溃", "宕机", "炸了"],
}
LOW_QUALITY_KEYWORDS = ["how to install", "doesn't work", "can't install", "can't run", "怎么装", "装不上"]


def scan_issue_quality(issues: list) -> dict:
    """v2 §6.2.5: classify issues by content type."""
    real_usage_hits = {k: 0 for k in USAGE_KEYWORDS}
    low_quality = 0
    total = 0
    has_real_usage_count = 0
    for i in issues:
        total += 1
        body = (i.get("title", "") + " " + (i.get("bodyText", "") or "")).lower()
        any_real = False
        for cat, kws in USAGE_KEYWORDS.items():
            if any(k in body for k in kws):
                real_usage_hits[cat] += 1
                any_real = True
        if any_real:
            has_real_usage_count += 1
        if any(k in body for k in LOW_QUALITY_KEYWORDS):
            low_quality += 1
    return {
        "total": total,
        "by_category": real_usage_hits,
        "has_real_usage": has_real_usage_count,
        "real_usage_pct": (has_real_usage_count / total * 100) if total else 0,
        "low_quality": low_quality,
        "low_quality_pct": (low_quality / total * 100) if total else 0,
    }


SOURCE_WEIGHTS = {
    "pypi": 1.0,
    "npm": 1.0,
    "homebrew": 0.8,
    "docker": 0.6,
    "github_releases": 0.5,
}


def compute_adoption_density(stars: int, sources: dict) -> tuple[str, str, list]:
    """
    Returns (tier, summary, rows) where rows is list of dicts to render in table.
    Tier rules: Strong >200, OK 30-200, Weak <30, Critical no usable data.
    Each row: {source, weight, status, raw, per_star_week}
    """
    rows = []
    weighted_score = 0.0
    weight_sum = 0.0

    # PyPI: weekly
    if sources.get("pypi"):
        wk = sources["pypi"]["last_week"]
        ratio = wk / stars if stars else 0
        rows.append({"source": f"PyPI ({sources['pypi']['_pkg']})", "weight": 1.0, "status": "✅", "raw": f"{wk:,} weekly", "ratio": f"{ratio:.1f}"})
        weighted_score += ratio * 1.0
        weight_sum += 1.0
    elif sources.get("pypi_attempted"):
        rows.append({"source": f"PyPI ({sources['pypi_attempted']})", "weight": 1.0, "status": "❌ N/A", "raw": "未找到包", "ratio": "-"})

    # npm: weekly
    if sources.get("npm"):
        wk = sources["npm"]["downloads"]
        ratio = wk / stars if stars else 0
        rows.append({"source": f"npm ({sources['npm']['package']})", "weight": 1.0, "status": "✅", "raw": f"{wk:,} weekly", "ratio": f"{ratio:.1f}"})
        weighted_score += ratio * 1.0
        weight_sum += 1.0
    elif sources.get("npm_attempted"):
        rows.append({"source": f"npm ({sources['npm_attempted']})", "weight": 1.0, "status": "❌ N/A", "raw": "未找到包", "ratio": "-"})

    # Homebrew: 90d → convert to weekly approx
    if sources.get("homebrew"):
        d90 = sources["homebrew"].get("90d") or 0
        wk = d90 / 13 if d90 else 0  # 90 days ≈ 13 weeks
        ratio = wk / stars if stars else 0
        rows.append({"source": f"Homebrew ({sources['homebrew']['_name']})", "weight": 0.8, "status": "✅", "raw": f"{d90:,} installs/90d (~{int(wk):,}/wk)", "ratio": f"{ratio:.2f}"})
        weighted_score += ratio * 0.8
        weight_sum += 0.8
    elif sources.get("homebrew_attempted"):
        rows.append({"source": f"Homebrew ({sources['homebrew_attempted']})", "weight": 0.8, "status": "❌ N/A", "raw": "无 brew formula", "ratio": "-"})

    # Docker: total pulls (no time window in API) → flag as cumulative
    if sources.get("docker"):
        pc = sources["docker"]["pull_count"]
        rows.append({"source": f"Docker Hub ({sources['docker']['_id']})", "weight": 0.6, "status": "✅", "raw": f"{pc:,} cumulative pulls", "ratio": "N/A (累计)"})
        # Skip ratio scoring (cumulative, can't normalize to weekly)
    elif sources.get("docker_attempted"):
        rows.append({"source": f"Docker Hub ({sources['docker_attempted']})", "weight": 0.6, "status": "❌ N/A", "raw": "无镜像", "ratio": "-"})

    # GitHub Releases: total recent
    if sources.get("releases"):
        total = sources["releases"]["total_recent"]
        n = sources["releases"]["n_releases"]
        rows.append({"source": f"GitHub Releases (recent {n})", "weight": 0.5, "status": "✅", "raw": f"{total:,} downloads", "ratio": "N/A (一次性)"})
    else:
        rows.append({"source": "GitHub Releases", "weight": 0.5, "status": "⚪ 无 release 资产", "raw": "-", "ratio": "-"})

    # Always note clone count is unavailable
    rows.append({"source": "GitHub Clone count", "weight": 0.0, "status": "⚠️ 不可获取", "raw": "公共 API 不开放（仅管理员）", "ratio": "-"})

    # Tier
    if weight_sum == 0:
        tier = "Critical"
        summary = "无可衡量的下载/安装数据，仅依赖 star/fork 的关注度信号"
    else:
        avg = weighted_score / weight_sum
        if avg > 200:
            tier = "Strong"
        elif avg > 30:
            tier = "OK"
        else:
            tier = "Weak"
        summary = f"加权 downloads/star/week ≈ {avg:.1f}（参与计算的源权重和 = {weight_sum:.1f}）"
    return tier, summary, rows


def render_card(owner: str, repo: str, data: dict, sources: dict) -> str:
    head = data["defaultBranchRef"]["target"]
    issues = data["_issues"]
    prs = data["_prs"]
    contrib = data["_contributors"]
    init = data.get("_initial_commit")

    issue_med, issue_mean, n_resp, n_no_human = compute_issue_response(issues)
    pr_med, pr_mean, n_pr = compute_pr_merge(prs)

    total_contribs = sum(c["contributions"] for c in contrib)
    top3 = sum(c["contributions"] for c in contrib[:3])
    top10 = sum(c["contributions"] for c in contrib[:10])
    top3_pct = top3 / total_contribs * 100 if total_contribs else 0
    top10_pct = top10 / total_contribs * 100 if total_contribs else 0

    today = datetime.now().strftime("%Y-%m-%d")
    pushed = data["pushedAt"][:10]
    created = data["createdAt"][:10]

    root_entries = (data.get("root") or {}).get("entries", []) or []
    root_names = [e["name"] for e in root_entries]
    has_tests = any(e["name"].lower() in ("tests", "test") and e["type"] == "tree" for e in root_entries)
    ci_entries = (data.get("ci") or {}).get("entries", []) or []

    archived = data.get("isArchived", False)

    lines = []
    lines.append(f"# {owner}/{repo} — Eval Card")
    lines.append("")
    lines.append(f"> 数据快照：{today}")
    lines.append(f"> 仓库：https://github.com/{owner}/{repo}")
    if archived:
        lines.append(f"> ⚠️ **ARCHIVED** — 仓库已归档")
    lines.append("")

    lines.append("## Maintenance（维护）")
    lines.append("")
    lines.append("| 指标 | 值 |")
    lines.append("|---|---|")
    lines.append(f"| 最后 push | {pushed} |")
    lines.append(f"| 仓库创建 | {created} |")
    lines.append(f"| Commits 30d / 90d / 365d / total | {head['last30']['totalCount']} / {head['last90']['totalCount']} / {head['last365']['totalCount']} / {head['total']['totalCount']} |")
    lines.append(f"| 总 releases | {data['releases']['totalCount']} |")
    if data["releases"]["nodes"]:
        last_rel = data["releases"]["nodes"][0]
        lines.append(f"| 最近 release | {last_rel['tagName']} @ {last_rel['createdAt'][:10]} |")
    if issue_med is not None:
        lines.append(f"| Issue 首次人类响应中位 / 均值 | {issue_med:.1f}h / {issue_mean:.1f}h（n={n_resp}） |")
    lines.append(f"| 近 50 issue 中无人类响应数 | {n_no_human}/50 |")
    if pr_med is not None:
        lines.append(f"| PR merge 中位 / 均值 | {pr_med:.1f}h / {pr_mean:.1f}h（n={n_pr}） |")
    if total_contribs:
        lines.append(f"| Top 3 / Top 10 contributor 占比 | {top3_pct:.1f}% / {top10_pct:.1f}% |")
    lines.append("")

    lines.append("## Code Substance（实质）")
    lines.append("")
    lines.append("| 指标 | 值 |")
    lines.append("|---|---|")
    lines.append(f"| 仓库大小 | {data['diskUsage']/1024:.1f} MB |")
    lang = (data.get("primaryLanguage") or {}).get("name", "N/A")
    lines.append(f"| 主语言 | {lang} |")
    lines.append(f"| 顶层结构 | {', '.join(root_names[:15])}{'...' if len(root_names)>15 else ''} |")
    lines.append(f"| 顶层 tests/ 目录 | {'✅' if has_tests else '❌（可能在子目录）'} |")
    lines.append(f"| CI workflows | {len(ci_entries)} 个 |")
    if data.get("readme"):
        lines.append(f"| README 长度 | {data['readme']['byteSize']} 字节 |")
    if init:
        lines.append(f"| 初始 commit | {init['date'][:10]}, {init['additions']}行 / {init['files']}文件 |")
        lines.append(f"| 初始 commit message | `{init['message']}` |")
    lines.append("")

    lines.append("## Adoption（采用）")
    lines.append("")
    stars = data["stargazerCount"]
    forks = data["forkCount"]
    watchers = data["watchers"]["totalCount"]
    lines.append("### 关注度（heat）")
    lines.append("")
    lines.append("| 指标 | 值 |")
    lines.append("|---|---|")
    lines.append(f"| Stars | {stars:,} |")
    lines.append(f"| Forks | {forks:,} |")
    lines.append(f"| Watchers | {watchers:,} |")
    if stars:
        lines.append(f"| Watchers/Stars | {watchers/stars*100:.2f}% |")
        lines.append(f"| Forks/Stars | {forks/stars*100:.2f}% |")
    lines.append("")

    lines.append("### 下载与采用数据源（多源加权）")
    lines.append("")
    tier, summary, rows = compute_adoption_density(stars, sources)
    lines.append("| 来源 | 权重 | 状态 | 数据 | downloads/star/week |")
    lines.append("|---|---|---|---|---|")
    for r in rows:
        lines.append(f"| {r['source']} | {r['weight']} | {r['status']} | {r['raw']} | {r['ratio']} |")
    lines.append("")
    lines.append(f"**采用密度档位**：{tier}  ")
    lines.append(f"**说明**：{summary}")
    lines.append("")

    lines.append("## Community（社区）")
    lines.append("")
    bots = data.get("_contributor_bots", [])
    lines.append("| 指标 | 值 |")
    lines.append("|---|---|")
    lines.append(f"| Mentionable users (含 bot) | {data['mentionableUsers']['totalCount']:,} |")
    if contrib:
        top5_str = ", ".join(f"{c['login']}({c['contributions']})" for c in contrib[:5])
        lines.append(f"| Top 5 human contributors | {top5_str} |")
    if bots:
        bot_str = ", ".join(f"{b['login']}({b['contributions']})" for b in bots[:5])
        lines.append(f"| Bot contributors (已剔除) | {bot_str} |")
    lines.append("")
    lines.append("> 上面的 Top 3 / Top 10 占比已基于剔除 bot 后的 human contributors 计算。")
    lines.append("")

    # v2 outcome signals: PR review depth + issue quality
    pr_rev = compute_pr_review_depth(prs)
    iq = scan_issue_quality(issues)
    lines.append("### v2 Outcome 信号（工程闭环 + 真实使用）")
    lines.append("")
    lines.append("| 指标 | 值 | v2 触发 |")
    lines.append("|---|---|---|")
    pr_pct = pr_rev["any_external_pct"]
    pr_trigger = "🚩 §6.1.1 触发（<20%）" if pr_pct < 20 and pr_rev["total_merged"] >= 5 else "✅"
    lines.append(f"| PR 外部 review/comment 比例 | {pr_rev['with_external_review']}/{pr_rev['total_merged']} review · {pr_rev['with_external_comment']}/{pr_rev['total_merged']} comment ({pr_pct:.0f}% 任一) | {pr_trigger} |")
    real_pct = iq["real_usage_pct"]
    lq_pct = iq["low_quality_pct"]
    iq_trigger = "🚩 §6.2.5 触发（>70% 低质量）" if lq_pct > 70 else "✅"
    by_cat = ", ".join(f"{k}={v}" for k, v in iq["by_category"].items() if v > 0) or "无"
    lines.append(f"| Issue 真实使用关键词命中 | {iq['has_real_usage']}/{iq['total']} ({real_pct:.0f}%)：{by_cat} | {iq_trigger} |")
    lines.append(f"| Issue 低质量（how-to-install 类） | {iq['low_quality']}/{iq['total']} ({lq_pct:.0f}%) | |")
    lines.append("")
    lines.append("> 关键词类别：production · company_use · deploy · integrate · incident")
    lines.append("")

    # Downstream references
    refs = data.get("_downstream_refs", {})
    if refs:
        lines.append("### 下游引用信号（GitHub 代码搜索）")
        lines.append("")
        lines.append("| 查询 | 命中文件数 |")
        lines.append("|---|---|")
        for label, (query, count) in refs.items():
            disp = f"{count:,}" if isinstance(count, int) else "查询失败"
            lines.append(f"| {label} | {disp} |")
        lines.append("")
        lines.append("> 来源：GitHub Search API (`/search/code`)。计数为含查询字符串的代码文件数，含真实使用与教程/示例。")
        lines.append("")

    lines.append("## Differentiation & Trajectory")
    lines.append("")
    lines.append("> 留给人工/agent 主观判断（采样 README、issues、竞品对比）。")
    lines.append("")

    lines.append("## 你的评分（待填）")
    lines.append("")
    lines.append("4 档：**Strong / OK / Weak / Critical**")
    lines.append("")
    lines.append("| 维度 | 评分 | 一句话理由 |")
    lines.append("|---|---|---|")
    for dim in ["Maintenance", "Code Substance", "Adoption", "Community", "Differentiation"]:
        lines.append(f"| {dim} |  |  |")
    lines.append("| Trajectory（修正） | + / 0 / - |  |")
    lines.append("")
    lines.append("**总评**（Healthy / Promising / Risky / Avoid）：")
    lines.append("")
    lines.append("**核心理由（≤2 句）**：")
    lines.append("")

    return "\n".join(lines)


def parse_args(argv: list) -> dict:
    """
    Args: owner/repo [--pypi=name] [--npm=name] [--brew=name] [--docker=ns/img]
    Bare second positional arg = legacy pypi shorthand.
    """
    if len(argv) < 2:
        sys.exit(
            "Usage: fetch_card.py owner/repo [--pypi=name] [--npm=name] "
            "[--brew=name] [--docker=ns/img]\n"
            "  Or legacy: fetch_card.py owner/repo pypi_pkg"
        )
    owner, repo = argv[1].split("/", 1)
    out = {"owner": owner, "repo": repo, "pypi": None, "npm": None, "brew": None, "docker": None, "import_name": None}
    for a in argv[2:]:
        if a.startswith("--pypi="):
            out["pypi"] = a.split("=", 1)[1]
        elif a.startswith("--npm="):
            out["npm"] = a.split("=", 1)[1]
        elif a.startswith("--brew="):
            out["brew"] = a.split("=", 1)[1]
        elif a.startswith("--docker="):
            out["docker"] = a.split("=", 1)[1]
        elif a.startswith("--import="):
            out["import_name"] = a.split("=", 1)[1]
        elif not a.startswith("--"):
            # legacy positional pypi
            out["pypi"] = a
    return out


def main():
    args = parse_args(sys.argv)
    owner, repo = args["owner"], args["repo"]

    print(f"Fetching {owner}/{repo}...", file=sys.stderr)
    data = fetch_repo(owner, repo)

    sources = {}
    if args["pypi"]:
        sources["pypi_attempted"] = args["pypi"]
        p = fetch_pypi(args["pypi"])
        if p:
            p["_pkg"] = args["pypi"]
            sources["pypi"] = p
    if args["npm"]:
        sources["npm_attempted"] = args["npm"]
        n = fetch_npm(args["npm"])
        if n:
            sources["npm"] = n
    if args["brew"]:
        sources["homebrew_attempted"] = args["brew"]
        b = fetch_homebrew(args["brew"])
        if b and any(v for v in b.values()):
            b["_name"] = args["brew"]
            sources["homebrew"] = b
    if args["docker"]:
        sources["docker_attempted"] = args["docker"]
        if "/" in args["docker"]:
            ns, img = args["docker"].split("/", 1)
        else:
            ns, img = "library", args["docker"]
        d = fetch_docker(ns, img)
        if d and d.get("pull_count"):
            d["_id"] = args["docker"]
            sources["docker"] = d
    # Always try GitHub releases
    rel = fetch_releases_downloads(owner, repo)
    if rel and rel["total_recent"] > 0:
        sources["releases"] = rel

    # Downstream references via GitHub code search (uses search-API quota)
    print("Searching downstream references...", file=sys.stderr)
    data["_downstream_refs"] = fetch_downstream_refs(
        owner, repo, args["pypi"], args["npm"], args["import_name"]
    )

    card = render_card(owner, repo, data, sources)

    out_dir = Path(__file__).resolve().parent.parent / "eval-cards"
    out_dir.mkdir(exist_ok=True)
    out_path = out_dir / f"{owner}-{repo}.md"
    out_path.write_text(card)
    print(f"Wrote {out_path}", file=sys.stderr)


if __name__ == "__main__":
    main()
