#!/usr/bin/env python3
"""Stage 2: fetch repo metadata for all candidates + tree-mine collection repos.

Reads:  candidates.jsonl, collection_repos.json
Writes: repos.json (repo meta), candidates_all.jsonl (code hits + collection hits)
"""
import json, os, time, pathlib, re, sys

import requests

TOKEN = os.environ["GH_TOKEN"]
HEAD = {"Authorization": f"Bearer {TOKEN}", "User-Agent": "agent-prompt-miner"}
OUT = pathlib.Path("/tmp/opencode/agent-prompts")

PROMPT_PATH_RE = re.compile(
    r"(prompts?/|agents?/|roles?/|personas?/|workflows?/|skills?/)", re.I
)
PROMPT_FNAME_RE = re.compile(
    r"(agent|system|prompt|role|persona|instruction|skill|claude|cursor|gemini|copilot|rule)",
    re.I,
)
TREE_CAP_PER_REPO = 150


def api(url, params=None, accept=None, retries=4):
    h = dict(HEAD)
    if accept:
        h["Accept"] = accept
    for attempt in range(retries):
        try:
            r = requests.get(url, headers=h, params=params, timeout=40)
        except requests.RequestException as e:
            print(f"  net err {e}", flush=True)
            time.sleep(4)
            continue
        if r.status_code == 200:
            return r
        if r.status_code in (403, 429) and ("rate limit" in r.text.lower() or r.status_code == 429):
            reset = int(r.headers.get("X-RateLimit-Reset", time.time() + 65))
            wait = max(reset - time.time(), 0) + 2
            print(f"  RATE limited, sleep {wait:.0f}s", flush=True)
            time.sleep(min(wait, 3700))
            continue
        if r.status_code == 404:
            return None
        time.sleep(3)
    return None


def fetch_meta_all(names):
    """Threaded REST repo metadata with checkpointing."""
    from concurrent.futures import ThreadPoolExecutor

    repos_path = OUT / "repos.json"
    repos = {}
    if repos_path.exists():
        repos = json.load(open(repos_path))
    todo = [r for r in names if r not in repos]
    print(f"fetching meta for {len(todo)} repos (have {len(repos)})", flush=True)
    if not todo:
        return repos

    lock = {"n": 0, "t0": time.time()}

    def one(name):
        r = api(f"https://api.github.com/repos/{name}")
        if r is None:
            m = {"full_name": name, "error": True}
        else:
            d = r.json()
            m = {
                "full_name": name,
                "pushed_at": d.get("pushed_at"),
                "created_at": d.get("created_at"),
                "stars": d.get("stargazers_count", 0),
                "size_kb": d.get("size", 0),
                "default_branch": d.get("default_branch", "main"),
                "license": (d.get("license") or {}).get("spdx_id"),
                "archived": d.get("archived"),
                "fork": d.get("fork"),
                "description": (d.get("description") or "")[:160],
            }
        with THREAD_LOCK:
            repos[name] = m
            lock["n"] += 1
            if lock["n"] % 100 == 0:
                json.dump(repos, open(repos_path, "w"), indent=0)
                el = time.time() - lock["t0"]
                print(f"  {lock['n']}/{len(todo)} ({el:.0f}s)", flush=True)

    with ThreadPoolExecutor(max_workers=6) as ex:
        list(ex.map(one, todo))
    json.dump(repos, open(repos_path, "w"), indent=0)
    print(f"repo meta done: {len(repos)}", flush=True)
    return repos


import threading
THREAD_LOCK = threading.Lock()


def main():
    cands = [json.loads(l) for l in open(OUT / "candidates.jsonl")]
    collections = json.load(open(OUT / "collection_repos.json"))
    print(f"loaded {len(cands)} code candidates, {len(collections)} collection repos", flush=True)

    all_repos = sorted({c["repo"] for c in cands} | {c["full_name"] for c in collections})

    # --- repo metadata (resume-safe, threaded) ------------------------
    repos = fetch_meta_all(all_repos)

    # --- tree-mine collection repos for prompt files ---------------
    seen = {(c["repo"], c["path"]) for c in cands}
    by_sha = {c.get("sha") for c in cands if c.get("sha")}
    new_cands = []

    def add(repo, path, sha, source):
        nonlocal new_cands
        if (repo, path) in seen:
            return
        if sha and sha in by_sha:
            return
        seen.add((repo, path))
        by_sha.add(sha)
        new_cands.append({"repo": repo, "path": path, "sha": sha, "source": source})

    def keep_path(p):
        if not re.search(r"\.(md|mdc|txt)$", p, re.I):
            return False
        base = p.rsplit("/", 1)[-1].lower()
        if base.startswith(("license", "readme", "changelog", "code_of_conduct", "contributing")):
            return False
        if PROMPT_PATH_RE.search(p):
            return True
        if PROMPT_FNAME_RE.search(base) and base.endswith((".md", ".mdc")):
            return True
        if base in ("agents.md", "claude.md", "gemini.md", "skill.md"):
            return True
        return False

    for c in collections:
        name = c["full_name"]
        meta = repos.get(name, {})
        if meta.get("error") or meta.get("archived") or meta.get("fork"):
            continue
        branch = meta.get("default_branch", "main")
        r = api(
            f"https://api.github.com/repos/{name}/git/trees/{branch}",
            params={"recursive": "1"},
        )
        if r is None:
            print(f"  [tree] {name}: FAIL", flush=True)
            continue
        tree = r.json()
        if tree.get("truncated"):
            print(f"  [tree] {name}: truncated (large repo)", flush=True)
        hits = [t for t in tree.get("tree", []) if t["type"] == "blob" and keep_path(t["path"])]
        added = 0
        for t in hits[:TREE_CAP_PER_REPO]:
            before = len(new_cands)
            add(name, t["path"], t["sha"], f"collection:{name}")
            if len(new_cands) > before:
                added += 1
        print(f"  [tree] {name}: {len(hits)} prompt-ish files, +{added} new", flush=True)
        time.sleep(0.2)

    with open(OUT / "candidates_all.jsonl", "w") as f:
        for rec in cands + new_cands:
            f.write(json.dumps(rec) + "\n")
    n_repos = len({c["repo"] for c in cands + new_cands})
    print(f"\nDONE: {len(cands)+len(new_cands)} candidates from {n_repos} repos", flush=True)
    print(f"  from collections: {len(new_cands)}", flush=True)


if __name__ == "__main__":
    main()
