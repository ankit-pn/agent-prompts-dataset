#!/usr/bin/env python3
"""Stage 7: deterministic feature extraction + pattern stats + charts.

Reads:  classified.jsonl
Writes: analysis/stats.json, charts/*.png
"""
import json, pathlib, re, statistics
from collections import Counter

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = pathlib.Path("/tmp/opencode/agent-prompts")
AN = OUT / "analysis"
CH = OUT / "charts"
AN.mkdir(exist_ok=True)
CH.mkdir(exist_ok=True)

PHRASES = {
    "second-person 'You are...'": re.compile(r"\byou are\b", re.I),
    "'You must'": re.compile(r"\byou must\b", re.I),
    "'Do not' / \"don't\"": re.compile(r"\b(do not|don't)\b", re.I),
    "'Never'": re.compile(r"\bnever\b", re.I),
    "'IMPORTANT'": re.compile(r"\bimportant\b", re.I),
    "tool/function mention": re.compile(r"\b(tools?|functions?|api)\b", re.I),
    "plan/step language": re.compile(r"\b(plan|steps?|workflow|procedur)", re.I),
    "verify/test language": re.compile(r"\b(verify|test|valid|lint)", re.I),
    "output format spec": re.compile(r"\b(output|response|format|schema|json|markdown|xml)\b", re.I),
    "examples section": re.compile(r"\b(example)", re.I),
    "safety/refusal": re.compile(r"\b(safety|harmful|malicious|refus|guardrail|policy)\b", re.I),
    "ask-user/clarify": re.compile(r"\b(ask (the )?user|clarif|esculat|uncertain)", re.I),
    "memory/context": re.compile(r"\b(memory|context|session|history)\b", re.I),
    "git/commit instructions": re.compile(r"\b(commit|branch|pull request|pr\b|git\b)", re.I),
    "code style rules": re.compile(r"\b(style guide|naming|indent|tabs?|spaces|conventions?)\b", re.I),
}

SECTION_WORDS = [
    "role", "persona", "objective", "goal", "capabilities", "tools", "tool use",
    "constraints", "rules", "guidelines", "instructions", "workflow", "process",
    "output", "format", "examples", "memory", "context", "safety", "guardrails",
    "escalation", "handoff", "testing", "verification", "style", "workflow",
]

HEAD_RE = re.compile(r"^#{1,3}\s+(.{2,60})$", re.M)
XMLTAG_RE = re.compile(r"<([a-z_][a-z0-9_-]{2,30})>")


def features(p):
    t = p["content"]
    heads = [m.group(1).strip().lower() for m in HEAD_RE.finditer(t)]
    xml = [m for m in XMLTAG_RE.findall(t)]
    front = t.lstrip().startswith("---")
    first = next((l.strip() for l in t.splitlines() if l.strip()), "")
    return {
        "chars": len(t),
        "lines": t.count("\n") + 1,
        "est_tokens": int(len(t) / 4),
        "headings": heads,
        "has_frontmatter": front,
        "xml_tags": sorted(set(xml))[:8],
        "first_line": first[:100],
        "numbered_rules": len(re.findall(r"^\s*\d+[.)]\s", t, re.M)),
        "bullet_rules": len(re.findall(r"^\s*[-*]\s+\S", t, re.M)),
        "phrases": {k: bool(rx.search(t)) for k, rx in PHRASES.items()},
        "counts": {
            "never": len(re.findall(r"\bnever\b", t, re.I)),
            "must": len(re.findall(r"\bmust\b", t, re.I)),
            "you": len(re.findall(r"\byou\b", t, re.I)),
        },
    }


def main():
    # finalize: drop non-prompts, keep exactly 1000 newest
    data = [json.loads(l) for l in open(OUT / "classified.jsonl")]
    drop = {"not-an-agent-prompt", "unclassified"}
    data = [p for p in data if p["llm"]["category"] not in drop][:1000]
    with open(OUT / "final.jsonl", "w") as f:
        for p in data:
            f.write(json.dumps(p) + "\n")
    print(f"{len(data)} final prompts")

    for p in data:
        p["feat"] = features(p)
    with open(OUT / "final_features.jsonl", "w") as f:
        for p in data:
            f.write(json.dumps(p) + "\n")

    cats = Counter(p["llm"]["category"] for p in data)
    langs = Counter(p["llm"]["language"] for p in data)
    openings = Counter(p["llm"]["opening"] for p in data)
    months = Counter((p.get("file_date") or "?")[:7] for p in data)
    months = dict(sorted(months.items()))

    # file-type mix by source path
    def ftype(p):
        b = p["path"].rsplit("/", 1)[-1].lower()
        if b.endswith(".mdc") or "/.cursor/rules" in p["path"]:
            return ".cursor/rules (.mdc)"
        for f in (".cursorrules", ".clinerules", ".windsurfrules", "copilot-instructions.md",
                  "agents.md", "claude.md", "gemini.md", "skill.md",
                  "system_prompt.md", "system-prompt.md", "system_prompts.md"):
            if b == f:
                return f
        return "other .md/.txt"
    ftypes = Counter(ftype(p) for p in data)

    char_lens = [p["feat"]["chars"] for p in data]
    phrase_pct = {
        k: round(100 * sum(1 for p in data if p["feat"]["phrases"][k]) / len(data), 1)
        for k in PHRASES
    }
    heading_counter = Counter()
    for p in data:
        for h in p["feat"]["headings"]:
            for w in SECTION_WORDS:
                if w in h:
                    heading_counter[w] += 1
                    break

    sec_pct = {k: round(100 * v / len(data), 1) for k, v in heading_counter.most_common(12)}

    # pool size provenance for METHODOLOGY
    pool_total, pool_repos = "-", "-"
    pool_path = OUT / "pool.jsonl"
    if pool_path.exists():
        try:
            plines = pool_path.read_text().strip().splitlines()
            pool_total = len(plines)
            pool_repos = len({json.loads(l)["repo"] for l in plines})
        except Exception:
            pass

    stats = {
        "n": len(data),
        "pool_total": pool_total,
        "pool_repos": pool_repos,
        "categories": dict(cats.most_common()),
        "languages": dict(langs.most_common()),
        "opening_styles": dict(openings),
        "file_types": dict(ftypes.most_common()),
        "months": months,
        "length": {
            "mean_chars": int(statistics.mean(char_lens)),
            "median_chars": int(statistics.median(char_lens)),
            "p90_chars": int(sorted(char_lens)[int(len(char_lens) * 0.9)]),
            "mean_est_tokens": int(statistics.mean([p["feat"]["est_tokens"] for p in data])),
        },
        "has_frontmatter_pct": round(100 * sum(1 for p in data if p["feat"]["has_frontmatter"]) / len(data), 1),
        "xml_tags_pct": round(100 * sum(1 for p in data if p["feat"]["xml_tags"]) / len(data), 1),
        "numbered_rules_mean": round(statistics.mean([p["feat"]["numbered_rules"] for p in data]), 1),
        "bullet_rules_mean": round(statistics.mean([p["feat"]["bullet_rules"] for p in data]), 1),
        "phrase_presence_pct": phrase_pct,
        "sections_pct": sec_pct,
        "tools_mention_pct": phrase_pct.get("tool/function mention"),
        "unique_repos": len({p["repo"] for p in data}),
        "top_repos": Counter(p["repo"] for p in data).most_common(15),
        "licenses": dict(Counter((p.get("license") or "NOASSERTION") for p in data).most_common()),
    }
    json.dump(stats, open(AN / "stats.json", "w"), indent=1)

    # ---- charts -----------------------------------------------------
    def bar(counter, title, fname, top=12, rotate=True):
        items = counter.most_common(top)
        if not items:
            return
        fig, ax = plt.subplots(figsize=(7, max(3, 0.45 * len(items))))
        labels = [k if len(k) < 38 else k[:35] + "..." for k, _ in items][::-1]
        vals = [v for _, v in items][::-1]
        ax.barh(labels, vals, color="#4c8bf5")
        ax.set_title(title)
        plt.tight_layout()
        plt.savefig(CH / fname, dpi=140)
        plt.close()

    bar(cats, "Prompt categories (n=%d)" % len(data), "categories.png")
    bar(Counter(ftypes), "File types", "file_types.png")
    bar(heading_counter, "Section headings mentioned", "sections.png")
    bar(Counter({k: v for k, v in phrase_pct.items()}), "Phrase presence (% of prompts)", "phrases.png")

    fig, ax = plt.subplots(figsize=(9, 3.2))
    ks = list(months)
    ax.bar(ks, [months[k] for k in ks], color="#f5a44c")
    ax.set_title("Last-commit date of prompt files, by month")
    plt.xticks(rotation=60, fontsize=7)
    plt.tight_layout()
    plt.savefig(CH / "months.png", dpi=140)
    plt.close()

    fig, ax = plt.subplots(figsize=(7, 3.2))
    import math
    buckets = Counter(
        "<0.5k" if c < 500 else "0.5-2k" if c < 2000 else "2-5k" if c < 5000
        else "5-15k" if c < 15000 else "15-50k" if c < 50000 else ">50k"
        for c in char_lens
    )
    order = ["<0.5k", "0.5-2k", "2-5k", "5-15k", "15-50k", ">50k"]
    ax.bar(order, [buckets.get(o, 0) for o in order], color="#59c15f")
    ax.set_title("Prompt length (chars)")
    plt.tight_layout()
    plt.savefig(CH / "lengths.png", dpi=140)
    plt.close()

    print(json.dumps({k: stats[k] for k in ("n", "unique_repos", "categories", "file_types", "length", "opening_styles")}, indent=1))


if __name__ == "__main__":
    main()
