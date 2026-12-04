#!/usr/bin/env python3
"""Stage 8: build the dataset repository directory + docs, ready to push.

Reads:  final_features.jsonl, analysis/stats.json, build_templates/*
Writes: dataset/ (complete repo dir, git-initialized)
"""
import json, pathlib, re, shutil, subprocess
from collections import Counter, defaultdict

OUT = pathlib.Path("/tmp/opencode/agent-prompts")
DS = OUT / "dataset"
TPL = OUT / "build_templates"


def sanitize(s):
    s = re.sub(r"[^A-Za-z0-9._-]+", "-", s).strip("-")
    return s[:48] or "file"


def render(tpl_path, vars):
    t = open(tpl_path).read()
    for k, v in vars.items():
        t = t.replace("{{" + k + "}}", str(v))
    return t


def main():
    data = [json.loads(l) for l in open(OUT / "final_features.jsonl")]
    stats = json.load(open(OUT / "analysis" / "stats.json"))
    assert len(data) == 1000, f"expected 1000, got {len(data)}"

    for d in (DS / "data" / "raw", DS / "data" / "by-category", DS / "charts",
              DS / "analysis", DS / "miner"):
        d.mkdir(parents=True, exist_ok=True)
    shutil.copytree(OUT / "charts", DS / "charts", dirs_exist_ok=True)
    shutil.copy(OUT / "analysis" / "stats.json", DS / "analysis" / "stats.json")
    for f in sorted((OUT / "miner").glob("*.py")):
        shutil.copy(f, DS / "miner" / f.name)

    # ---- data files ---------------------------------------------------
    rows = []
    for i, p in enumerate(data, 1):
        repo = p["repo"]
        base = p["path"].rsplit("/", 1)[-1]
        stem = sanitize(base.rsplit(".", 1)[0] or "prompt")
        ext = "mdc" if base.endswith(".mdc") else ("txt" if base.endswith(".txt") else "md")
        fname = f"{i:04d}_{sanitize(repo)}_{stem}.{ext}"
        (DS / "data" / "raw" / fname).write_text(p["content"])
        feat = p.get("feat", {})
        rows.append({
            "id": i,
            "file": f"data/raw/{fname}",
            "category": p["llm"]["category"],
            "language": p["llm"]["language"],
            "opening_style": p["llm"]["opening"],
            "has_tools": p["llm"]["has_tools"],
            "has_output_format": p["llm"]["has_output_format"],
            "summary": p["llm"]["summary"],
            "source_repo": repo,
            "source_path": p["path"],
            "source_url": f"https://github.com/{repo}/blob/HEAD/{p['path']}",
            "source_sha": p.get("sha"),
            "file_date": p.get("file_date"),
            "stars": p.get("stars"),
            "license": p.get("license") or "NOASSERTION",
            "chars": p["bytes"],
            "est_tokens": feat.get("est_tokens"),
            "numbered_rules": feat.get("numbered_rules"),
            "bullet_rules": feat.get("bullet_rules"),
            "has_frontmatter": feat.get("has_frontmatter"),
            "mined_via": p.get("source"),
        })
    with open(DS / "data" / "prompts.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")

    bycat = defaultdict(list)
    for r in rows:
        bycat[r["category"]].append(r)
    for cat, rs in sorted(bycat.items()):
        lines = [f"# {cat} ({len(rs)} prompts)\n"]
        for r in rs:
            fname = r["file"].split("/")[-1]
            lines.append(
                f"- [{fname}]({'../raw/' + fname}) — {r['summary']} — "
                f"from [{r['source_repo']}]({r['source_url']}) "
                f"({(r['file_date'] or '?')[:10]})"
            )
        (DS / "data" / "by-category" / f"{cat}.md").write_text("\n".join(lines) + "\n")

    # ---- SOURCES.md ----------------------------------------------------
    rc = Counter(r["source_repo"] for r in rows)
    lines = ["# Sources\n",
             "Every prompt in this dataset keeps a link to its origin "
             "(`data/prompts.jsonl` has per-file provenance). "
             "Top contributing repositories:\n",
             "| repo | prompts mined |", "|---|---|"]
    for repo, n in rc.most_common(40):
        lines.append(f"| [{repo}](https://github.com/{repo}) | {n} |")
    lines += [
        "\nContent belongs to its original authors and follows the upstream repositories' "
        "licenses. This is a research compilation of publicly visible files, with full "
        "attribution. If you are an author and want a prompt removed, open an issue and it "
        "will be removed promptly.",
    ]
    (DS / "SOURCES.md").write_text("\n".join(lines) + "\n")

    # ---- template docs -------------------------------------------------
    cats = Counter(r["category"] for r in rows)
    date_min = min((r["file_date"] or "?")[:10] for r in rows)
    date_max = max((r["file_date"] or "?")[:10] for r in rows)

    def pct(cond):
        return round(100 * sum(1 for p in data if cond(p)) / len(data), 1)

    opening_pct = pct(lambda p: p["llm"]["opening"] == "second_person")
    tools_pct = pct(lambda p: p["llm"]["has_tools"])
    fmt_pct = pct(lambda p: p["llm"]["has_output_format"])
    front_pct = pct(lambda p: p["feat"]["has_frontmatter"])
    xml_pct = pct(lambda p: p["feat"]["xml_tags"])
    topcat_share = round(100 * cats.most_common(1)[0][1] / len(rows))
    med_chars = stats["length"]["median_chars"]

    cat_table = "\n".join(
        f"| `{c}` | {defn} | {n} |" for c, n in cats.most_common()
        for defn in [CAT_DEFS.get(c, "")]
    )
    examples = []
    for cat, _ in cats.most_common():
        ex = [r for r in bycat[cat]][:2]
        links = ", ".join(f"[{r['file'].split('/')[-1]}](../data/raw/{r['file'].split('/')[-1]})" for r in ex)
        examples.append(f"- **{cat}**: {links}")
    tax_vars = {"CATEGORY_TABLE": cat_table, "EXAMPLES": "\n".join(examples)}

    readme_vars = {
        "N": len(rows),
        "REPOS": len({r["source_repo"] for r in rows}),
        "DATE_MIN": date_min,
        "DATE_MAX": date_max,
        "NCATS": len(cats),
        "MEDIAN_CHARS": f"{med_chars:,}",
        "MEDIAN_TOK": f"{med_chars // 4:,}",
        "TOOLS_PCT": tools_pct,
        "FORMAT_PCT": fmt_pct,
        "OPENING_PCT": opening_pct,
        "TOPCAT_SHARE": topcat_share,
        "RULES_MEAN": stats["numbered_rules_mean"],
        "BULLETS_MEAN": stats["bullet_rules_mean"],
        "FRONTMATTER_PCT": front_pct,
        "XML_PCT": xml_pct,
    }
    meth_vars = {
        "POOL_TOTAL": stats.get("pool_total", "-"),
        "POOL_REPOS": stats.get("pool_repos", "-"),
    }

    (DS / "README.md").write_text(render(TPL / "README.md", readme_vars))
    (DS / "METHODOLOGY.md").write_text(render(TPL / "METHODOLOGY.md", meth_vars))
    (DS / "TAXONOMY.md").write_text(render(TPL / "TAXONOMY.md", tax_vars))
    if (TPL / "PATTERNS.md").exists():
        (DS / "PATTERNS.md").write_text(render(TPL / "PATTERNS.md", readme_vars))
    else:
        (DS / "PATTERNS.md").write_text("# PATTERNS\n\n(to be written)\n")

    # ---- LICENSE --------------------------------------------------------
    (DS / "LICENSE").write_text(LICENSE_TEXT)

    # ---- git ------------------------------------------------------------
    if not (DS / ".git").exists():
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=DS, check=True)
    subprocess.run(["git", "add", "-A"], cwd=DS, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "agent-prompts-dataset: 1000 mined GitHub agent prompts, classified + analyzed\n\nMined 2026-12-04 by an autonomous OpenCode agent run."],
                    cwd=DS, check=True)
    print("built dataset dir with", len(rows), "prompts")
    print("categories:", dict(cats.most_common()))


CAT_DEFS = {
    "coding-agent-instructions": "repo-level operating instructions for coding agents (AGENTS.md, CLAUDE.md, rules files)",
    "product-system-prompt": "system prompts of AI products/assistants (leaked or published)",
    "framework-toolloop-prompt": "autonomous tool-use loop system prompts (ReAct, CodeAct, function calling)",
    "role-persona-prompt": "'act as X' / persona / crew-member role definitions",
    "multi-agent-workflow": "multi-agent roles, orchestrators, handoffs",
    "skill-workflow-prompt": "reusable skills / SOPs / procedures for agents (SKILL.md-style)",
    "guardrails-policy": "safety / policy / moderation constraints",
    "eval-benchmark-prompt": "evaluation/benchmark task prompts",
    "domain-task-prompt": "one-off task prompts with instructions and output format",
    "not-an-agent-prompt": "(dropped before final set)",
}

LICENSE_TEXT = """Attribution for compiled materials
====================================

The 1,000 prompt files under data/raw/ are publicly visible content from GitHub
repositories, mined on 2026-12-04. Each file belongs to its original author(s) and is
subject to the license of its source repository (see data/prompts.jsonl for per-file
source URLs and license identifiers, and SOURCES.md for the top contributing repos).
They are included here for research and documentation purposes, with attribution.

The compilation itself — metadata (data/prompts.jsonl), category indexes, analysis,
charts, documentation and the mining pipeline (miner/) — is licensed:

Creative Commons Attribution 4.0 International (CC-BY-4.0) for the compilation.

You are free to share and adapt the compilation metadata/analysis for any purpose,
provided you give appropriate credit, link the license, and indicate changes.

If you are the author of any included prompt and want it removed from this
compilation, open a GitHub issue and it will be removed promptly.
"""


if __name__ == "__main__":
    main()
