#!/usr/bin/env python3
"""Stage 1: Discover candidate agent-prompt files on GitHub.

Outputs:
  candidates.jsonl   - code search hits: {repo, path, sha, query, source}
  collection_repos.json - repos to tree-mine for prompt files
"""
import json, os, time, sys, pathlib

import requests

TOKEN = os.environ["GH_TOKEN"]
HEAD = {"Authorization": f"Bearer {TOKEN}", "User-Agent": "agent-prompt-miner"}
OUT = pathlib.Path("/tmp/opencode/agent-prompts")
OUT.mkdir(parents=True, exist_ok=True)

# --- queries: (query string, max results) -------------------------------
QUERIES = [
    ("filename:AGENTS.md", 800),
    ("filename:CLAUDE.md", 500),
    ("filename:GEMINI.md", 200),
    ("filename:.cursorrules", 200),
    ("path:.cursor/rules", 200),
    ("filename:copilot-instructions.md", 200),
    ("filename:.windsurfrules", 100),
    ("filename:.clinerules", 100),
    ("filename:system_prompt.md", 300),
    ("filename:system-prompt.md", 100),
    ("filename:system_prompts.md", 100),
    ("filename:SKILL.md", 250),
    ('"You are an agent" extension:md', 250),
    ('"You are a helpful AI agent"', 100),
    ('"You have access to tools" extension:md', 150),
]

REPO_QUERIES = [
    "system prompts in:name,description,readme",
    "agent prompts in:name,description,readme",
    "topic:cursorrules",
    "topic:system-prompts",
    "prompt library agent in:name,description",
]

KNOWN_COLLECTIONS = [
    "x1xhlol/system-prompts-and-models-of-ai-tools",
    "asgeirtj/system_prompts_leaked",
    "PlexPt/awesome-chatgpt-prompts-zh",
    "f/awesome-chatgpt-prompts",
]

SEARCH_LIMIT_PER_MIN = 28  # be safe under 30
search_calls = 0


def api(url, params=None, retries=5):
    global search_calls
    for attempt in range(retries):
        try:
            r = requests.get(url, headers=HEAD, params=params, timeout=30)
        except requests.RequestException as e:
            print(f"  net error: {e}", flush=True)
            time.sleep(5)
            continue
        if r.status_code == 200:
            return r
        if r.status_code in (403, 429):
            # rate limit: wait for reset
            reset = int(r.headers.get("X-RateLimit-Reset", time.time() + 65))
            wait = max(reset - time.time(), 0) + 2
            print(f"  rate limited, sleeping {wait:.0f}s", flush=True)
            time.sleep(min(wait, 90))
            continue
        if r.status_code == 422:  # query too heavy / bad qualifier
            print(f"  422 on {url} - skipping", flush=True)
            return None
        print(f"  HTTP {r.status_code}: {r.text[:200]}", flush=True)
        time.sleep(3)
    return None


def search_code(query, limit):
    """Paginate /search/code. Returns list of items."""
    items = []
    pages = min((limit + 99) // 100, 10)
    for page in range(1, pages + 1):
        global_search_tick()
        r = api(
            "https://api.github.com/search/code",
            params={"q": query, "per_page": 100, "page": page},
        )
        if r is None:
            break
        data = r.json()
        got = data.get("items", [])
        items.extend(got)
        if data.get("incomplete_results"):
            pass
        if len(got) < 100 or len(items) >= limit:
            break
    return items[:limit]


def search_repos(query, limit=50):
    global_search_tick()
    r = api(
        "https://api.github.com/search/repositories",
        params={"q": query, "per_page": 50, "page": 1, "sort": "updated", "order": "desc"},
    )
    if r is None:
        return []
    return r.json().get("items", [])[:limit]


def global_search_tick():
    """Pace search API calls to stay under 30/min."""
    global search_calls
    search_calls += 1
    if search_calls % SEARCH_LIMIT_PER_MIN == 0:
        print(f"  [pace] {search_calls} search calls, pausing 60s", flush=True)
        time.sleep(60)


def main():
    seen = set()          # (repo, path) dedupe
    by_sha = {}           # sha -> first record (blob-level dedupe)
    candidates = []

    def add(repo, path, sha, source):
        key = (repo, path)
        if key in seen:
            return False
        seen.add(key)
        if sha and sha in by_sha:
            return False   # identical blob already found
        rec = {"repo": repo, "path": path, "sha": sha, "source": source}
        if sha:
            by_sha[sha] = rec
        candidates.append(rec)
        return True

    for q, limit in QUERIES:
        print(f"[code] {q!r} (want {limit})", flush=True)
        t0 = time.time()
        items = search_code(q, limit)
        added = 0
        for it in items:
            repo = it["repository"]["full_name"]
            if it["repository"].get("isFork"):
                continue
            if it["repository"].get("isPrivate"):
                continue
            if add(repo, it["path"], it.get("sha"), f"code:{q}"):
                added += 1
        print(f"  got {len(items)} hits, {added} new ({time.time()-t0:.0f}s)", flush=True)

    # ---- collection repos ----------------------------------------
    repos = {}
    for q in REPO_QUERIES:
        print(f"[repos] {q!r}", flush=True)
        for r in search_repos(q, 50):
            name = r["full_name"]
            if r.get("fork") or r.get("archived"):
                continue
            repos[name] = {
                "full_name": name,
                "pushed_at": r["pushed_at"],
                "stars": r["stargazers_count"],
                "description": (r.get("description") or "")[:200],
                "found_via": q,
            }
    for name in KNOWN_COLLECTIONS:
        repos.setdefault(
            name,
            {"full_name": name, "pushed_at": None, "stars": None, "description": "", "found_via": "known"},
        )
    print(f"[repos] {len(repos)} collection repo candidates", flush=True)

    with open(OUT / "candidates.jsonl", "w") as f:
        for rec in candidates:
            f.write(json.dumps(rec) + "\n")
    with open(OUT / "collection_repos.json", "w") as f:
        json.dump(list(repos.values()), f, indent=1)

    n_repos = len({c["repo"] for c in candidates})
    print(f"\nDONE: {len(candidates)} unique candidates from {n_repos} repos", flush=True)


if __name__ == "__main__":
    main()
