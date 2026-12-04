# agent-prompts-dataset

**1,000 different, latest-generation agent prompts mined from GitHub — classified, pattern-analyzed, and fully sourced.**

Mined on **2026-12-04** from live GitHub: the newest wave of agent-instruction files
(`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.cursor/rules`, `copilot-instructions.md`,
`SKILL.md`, system-prompt collections, framework agent prompts) — every file **deduplicated**
and kept only if its **last commit dates from 2025 or later**, with the 1,000 most recent
making the cut.

## Headline numbers

| | |
|---|---|
| Prompts | **1000** (unique content) |
| Source repositories | **603** |
| Date range of files | 2026-11-25 → 2026-12-04 |
| Categories | 9 (see `TAXONOMY.md`) |
| Median length | 4,034 chars (~1,008 tokens) |
| Prompts defining tools | 56.2% |
| Prompts with output-format specs | 23.0% |
| Second-person openings ("You are…") | 20.0% |

![categories](charts/categories.png)

## What's inside

```
data/
  prompts.jsonl          # full index: id, category, source URL, date, license, features
  raw/                   # the 1,000 prompt files, verbatim
  by-category/           # per-category index with links + summaries
analysis/stats.json      # aggregate statistics
charts/                  # PNG charts (categories, dates, lengths, sections, phrases)
SOURCES.md               # top contributing repos + attribution policy
TAXONOMY.md              # category definitions and counts
PATTERNS.md              # what 1,000 agent prompts have in common
METHODOLOGY.md           # exactly how this was mined and classified
```

## The one-paragraph takeaway

Read `PATTERNS.md` for the full analysis. Short version: today's agent prompts are
**project-scoped rulebooks for coding agents** more than free-form personas —
49% of the corpus is repo-level operating instructions. They are written
**in second person** (20.0% open with "You are/You have"), are
**rule-dense** (avg 4.8 numbered rules + 22.3 bullets), and a
majority now specify **tools (56.2%) and output formats (23.0%)**
explicitly. Structurally, markdown headers beat XML tags (26.9% carry YAML
frontmatter, 42.0% use XML-style sections). The newest shift visible in the data:
standardized instruction files (`AGENTS.md`-alikes, skills) are displacing ad-hoc
`.cursorrules`, and safety/handoff language ("ask the user", escalation) is now common.

## Usage

```bash
git clone https://github.com/ankit-pn/agent-prompts-dataset.git
cd agent-prompts-dataset
# all metadata
jq -r '.category' data/prompts.jsonl | sort | uniq -c | sort -rn
# grab one category's files
jq -r 'select(.category=="framework-toolloop-prompt") | .file' data/prompts.jsonl
```

## Attribution & takedowns

Every prompt keeps a link to its origin in `data/prompts.jsonl` and `SOURCES.md`.
Content belongs to its original authors under their upstream licenses; this is a research
compilation of publicly visible files. Want something removed? Open an issue and it'll be
gone promptly.

*Built by an autonomous OpenCode agent run on 2026-12-04; pipeline in `miner/`.*
