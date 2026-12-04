#!/usr/bin/env python3
"""Stage 4: per-file last-commit dates via GraphQL batches (separate quota).

Reads:  pool.jsonl
Writes: dates.jsonl  [{repo, path, date, commit}]
"""
import json, os, time, pathlib, sys

import requests

TOKEN = os.environ["GH_TOKEN"]
HEAD = {"Authorization": f"Bearer {TOKEN}", "User-Agent": "agent-prompt-miner"}
OUT = pathlib.Path("/tmp/opencode/agent-prompts")

TOP_N = 1400
BATCH = 50


def gql(query, retries=4):
    for attempt in range(retries):
        try:
            r = requests.post(
                "https://api.github.com/graphql",
                headers=HEAD,
                json={"query": query},
                timeout=60,
            )
            if r.status_code == 200:
                return r.json()
            if r.status_code in (403, 429):
                reset = int(r.headers.get("X-RateLimit-Reset", time.time() + 65))
                time.sleep(min(max(reset - time.time(), 0) + 2, 3700))
                continue
            print(f"  gql HTTP {r.status_code}: {r.text[:150]}", flush=True)
            time.sleep(3)
        except requests.RequestException as e:
            print(f"  gql err {e}", flush=True)
            time.sleep(4)
    return None


def main():
    pool = [json.loads(l) for l in open(OUT / "pool.jsonl")]
    print(f"pool size {len(pool)}, dating top {TOP_N}", flush=True)

    have = {}
    dp = OUT / "dates.jsonl"
    if dp.exists():
        have = {(d["repo"], d["path"]): d for d in map(json.loads, open(dp))}
    todo = [p for p in pool[:TOP_N] if (p["repo"], p["path"]) not in have]
    print(f"{len(todo)} files to date", flush=True)

    f = open(dp, "a")
    t0 = time.time()
    done = 0
    for bi in range(0, len(todo), BATCH):
        batch = todo[bi : bi + BATCH]
        parts = []
        for i, p in enumerate(batch):
            owner, name = p["repo"].split("/")
            path = json.dumps(p["path"])  # proper GraphQL string literal
            parts.append(
                f'r{i}: repository(owner:"{owner}", name:"{name}") '
                f'{{ defaultBranchRef {{ target {{ ... on Commit {{ '
                f"history(path: {path}, first: 1) {{ nodes {{ committedDate oid }} }} }} }} }} }}"
            )
        q = "query { " + " ".join(parts) + " }"
        data = gql(q)
        if data is None:
            print("  batch failed, falling back to repo dates", flush=True)
            for p in batch:
                f.write(json.dumps({"repo": p["repo"], "path": p["path"], "date": None, "commit": None}) + "\n")
            f.flush()
            continue
        errs = data.get("errors")
        if errs:
            print(f"  gql partial errors: {str(errs)[:150]}", flush=True)
        res = data.get("data", {})
        for i, p in enumerate(batch):
            node = (res.get(f"r{i}") or {}) or {}
            try:
                h = node["defaultBranchRef"]["target"]["history"]["nodes"]
                rec = {
                    "repo": p["repo"],
                    "path": p["path"],
                    "date": h[0]["committedDate"] if h else None,
                    "commit": h[0]["oid"] if h else None,
                }
            except (KeyError, TypeError, IndexError):
                rec = {"repo": p["repo"], "path": p["path"], "date": None, "commit": None}
            f.write(json.dumps(rec) + "\n")
        f.flush()
        done += len(batch)
        if (bi // BATCH) % 4 == 0:
            print(f"  {done}/{len(todo)} ({time.time()-t0:.0f}s)", flush=True)
        time.sleep(1.0)
    f.close()
    print("DONE dates", flush=True)


if __name__ == "__main__":
    main()
