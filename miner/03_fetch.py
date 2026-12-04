#!/usr/bin/env python3
"""Stage 3: fetch file contents for ranked candidates, dedupe + quality filter.

Reads:  candidates_all.jsonl, repos.json
Writes: pool.jsonl (unique, prompt-like, with content), fetch_state.json
"""
import json, os, time, pathlib, re, hashlib, tarfile, io, sys

import requests

TOKEN = os.environ["GH_TOKEN"]
HEAD = {"Authorization": f"Bearer {TOKEN}", "User-Agent": "agent-prompt-miner"}
OUT = pathlib.Path("/tmp/opencode/agent-prompts")

TARGET_POOL = 4200          # unique filtered entries we want before stopping
MAX_BYTES = 400_000          # skip huge files (not prompts)
MIN_BYTES = 120              # skip trivial files
TARBALL_MIN_FILES = 3        # use tarball if repo contributes >= this many files
TARBALL_MAX_REPO_KB = 60_000

BAD_SNIPPETS = [
    "GNU GENERAL PUBLIC LICENSE", "Apache License", "MIT License Copyright",
    "Creative Commons Attribution",
]
LINK_RE = re.compile(r"https?://")
PROMPTISH_RE = re.compile(
    r"\b(you|your)\b", re.I
)
SOFT_PROMPTISH_RE = re.compile(
    r"\b(must|should|always|never|do not|don't|instructions?|guidelines?|rules?|"
    r"act as|role|responsibilit|objective|workflow|step \d|step:|tools?)\b",
    re.I,
)


def api(url, params=None, accept=None, stream=False, retries=4):
    h = dict(HEAD)
    if accept:
        h["Accept"] = accept
    for attempt in range(retries):
        try:
            r = requests.get(url, headers=h, params=params, timeout=60, stream=stream)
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
        time.sleep(2.5)
    return None


def norm_text(t):
    return re.sub(r"\s+", " ", t).strip().lower()


def loose_hash(t):
    return hashlib.md5(norm_text(t).encode()).hexdigest()


def looks_like_prompt(text):
    n = len(text)
    if not (MIN_BYTES <= n <= MAX_BYTES):
        return False, "size"
    low = text[:4000]
    for bad in BAD_SNIPPETS:
        if bad.lower() in low.lower() and n < 3000:
            return False, "license"
    links = len(LINK_RE.findall(text))
    if links and links / max(n / 100, 1) > 0.35:  # link farm
        return False, "links"
    if not PROMPTISH_RE.search(text):
        if not SOFT_PROMPTISH_RE.search(text):
            return False, "not-prompt"
    # reject files that are mostly code (e.g. .py) - heuristics for md/txt anyway
    if text.count("```") > 15 and n / max(text.count("```"), 1) < 200:
        return False, "code-heavy"
    return True, "ok"


def main():
    cands = [json.loads(l) for l in open(OUT / "candidates_all.jsonl")]
    repos = json.load(open(OUT / "repos.json"))
    print(f"{len(cands)} candidates", flush=True)

    # rank: newest repo first; drop errored repos
    def rank_key(c):
        m = repos.get(c["repo"], {})
        return m.get("pushed_at") or "1970"

    cands = [c for c in cands if not repos.get(c["repo"], {}).get("error")]
    cands.sort(key=rank_key, reverse=True)

    state_path = OUT / "fetch_state.json"
    state = {"done": [], "hashes": [], "loose": []}
    if state_path.exists():
        state = json.load(open(state_path))
    done = set(tuple(x) for x in state["done"])
    hashes = set(state["hashes"])
    loose = set(state["loose"])

    pool_path = OUT / "pool.jsonl"
    pool_f = open(pool_path, "a")
    pool = []
    if pool_path.exists():
        # resume counter from existing pool (entries already on disk)
        pool = [None] * sum(1 for _ in open(pool_path))
        print(f"resuming with existing pool of {len(pool)} entries", flush=True)

    def try_add(c, content_bytes):
        nonlocal pool
        try:
            text = content_bytes.decode("utf-8")
        except UnicodeDecodeError:
            try:
                text = content_bytes.decode("utf-8", "replace")
                if text.count("\ufffd") > len(text) / 50:
                    return None
            except Exception:
                return None
        ok, why = looks_like_prompt(text)
        if not ok:
            return None
        h = hashlib.sha256(content_bytes).hexdigest()
        if h in hashes:
            return None
        lh = loose_hash(text)
        if lh in loose:
            return None
        m = repos.get(c["repo"], {})
        rec = {
            "repo": c["repo"],
            "path": c["path"],
            "sha": c.get("sha"),
            "source": c["source"],
            "stars": m.get("stars"),
            "repo_pushed_at": m.get("pushed_at"),
            "license": m.get("license"),
            "bytes": len(content_bytes),
            "content": text,
        }
        hashes.add(h)
        loose.add(lh)
        pool_f.write(json.dumps(rec) + "\n")
        pool_f.flush()
        pool.append(rec)
        return rec

    # group by repo in rank order
    by_repo = {}
    for c in cands:
        if (c["repo"], c["path"]) in done:
            continue
        by_repo.setdefault(c["repo"], []).append(c)

    n_repos = len(by_repo)
    print(f"fetching from {n_repos} repos; target {TARGET_POOL}", flush=True)
    t0 = time.time()
    for i, (repo, files) in enumerate(sorted(by_repo.items(), key=lambda kv: rank_key(kv[1][0]), reverse=True)):
        if len(pool) >= TARGET_POOL:
            print("target reached", flush=True)
            break
        m = repos.get(repo, {})
        use_tarball = (
            len(files) >= TARBALL_MIN_FILES
            and (m.get("size_kb") or 0) < TARBALL_MAX_REPO_KB
        )
        repo_added = 0
        if use_tarball:
            r = api(
                f"https://api.github.com/repos/{repo}/tarball/{m.get('default_branch', 'main')}",
                accept="application/vnd.github+json",
                stream=True,
            )
            if r is not None:
                try:
                    tf = tarfile.open(fileobj=io.BytesIO(r.content), mode="r:gz")
                    wanted = {f["path"]: f for f in files}
                    for member in tf.getmembers():
                        # tarball paths are prefixed with reponame-sha/
                        mp = member.name.split("/", 1)[-1] if "/" in member.name else member.name
                        if mp in wanted and member.isfile() and member.size <= MAX_BYTES:
                            data = tf.extractfile(member).read()
                            rec = try_add(wanted[mp], data)
                            if rec:
                                repo_added += 1
                except Exception as e:
                    print(f"  tarball err {repo}: {e}", flush=True)
            else:
                use_tarball = False
        if not use_tarball:
            for f in files:
                if len(pool) >= TARGET_POOL:
                    break
                r = api(
                    f"https://api.github.com/repos/{repo}/contents/{f['path']}",
                    accept="application/vnd.github.raw",
                )
                if r is None:
                    continue
                if len(r.content) > MAX_BYTES:
                    continue
                rec = try_add(f, r.content)
                if rec:
                    repo_added += 1
                time.sleep(0.12)
        for f in files:
            done.add((repo, f["path"]))
        state["done"] = [list(x) for x in done]
        state["hashes"] = list(hashes)
        state["loose"] = list(loose)
        json.dump(state, open(state_path, "w"))
        if i % 25 == 0:
            el = time.time() - t0
            print(f"  [{i}/{n_repos}] pool={len(pool)} (+{repo_added} from {repo}) {el:.0f}s", flush=True)

    pool_f.close()
    real = [p for p in pool if p]
    print(f"\nDONE pool={len(real)} unique prompts from {len({p['repo'] for p in real})} repos", flush=True)


if __name__ == "__main__":
    main()
