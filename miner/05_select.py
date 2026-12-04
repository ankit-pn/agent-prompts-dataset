#!/usr/bin/env python3
"""Stage 5: select the top ~1050 most recent unique prompts (file-commit dates first).

Reads:  pool.jsonl, dates.jsonl
Writes: selected.jsonl (ordered, newest first)
"""
import json, pathlib

OUT = pathlib.Path("/tmp/opencode/agent-prompts")
SELECT_N = 1260
MIN_DATE = "2025-01-01"   # keep the "latest era" of agent prompts
CAP_PER_REPO = 40          # source diversity: no single repo dominates
COLL_SHARE_CAP = 0.40      # prompt-library collections <= 40% of the set


def main():
    pool = [json.loads(l) for l in open(OUT / "pool.jsonl")]
    dates = {}
    dp = OUT / "dates.jsonl"
    if dp.exists():
        for l in open(dp):
            d = json.loads(l)
            dates[(d["repo"], d["path"])] = d["date"]

    enriched = []
    for p in pool:
        d = dates.get((p["repo"], p["path"])) or p.get("repo_pushed_at")
        p["file_date"] = d
        if d and d >= MIN_DATE:
            enriched.append(p)

    enriched.sort(key=lambda p: p["file_date"], reverse=True)

    print(f"pool={len(pool)} dated>= {MIN_DATE}: {len(enriched)}")

    # per-repo cap + collection-share cap (walk newest first)
    from collections import Counter
    counts = Counter()
    selected = []
    coll_n = 0
    for p in enriched:
        is_coll = p["source"].startswith("collection:")
        if is_coll and coll_n >= int(COLL_SHARE_CAP * SELECT_N):
            continue
        if counts[p["repo"]] >= CAP_PER_REPO:
            continue
        counts[p["repo"]] += 1
        if is_coll:
            coll_n += 1
        selected.append(p)
        if len(selected) >= SELECT_N:
            break
    enriched = selected
    selected = enriched[:SELECT_N]
    n_repos = len({p["repo"] for p in selected})
    print(f"selected {len(selected)} from {n_repos} repos")
    yrs = {}
    for p in selected:
        ym = p["file_date"][:7]
        yrs[ym] = yrs.get(ym, 0) + 1
    top_months = sorted(yrs.items(), reverse=True)[:8]
    print("recent months:", top_months)
    max_repo = max({p["repo"]: 0 for p in selected}.items(), key=lambda kv: kv[1])[0] if selected else "-"
    from collections import Counter
    rc = Counter(p["repo"] for p in selected)
    print("top contributing repos:", rc.most_common(6))

    with open(OUT / "selected.jsonl", "w") as f:
        for p in selected:
            f.write(json.dumps(p) + "\n")


if __name__ == "__main__":
    main()
