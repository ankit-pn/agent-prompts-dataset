# METHODOLOGY

How this dataset was built. Fully scripted in `miner/` (Python), reproducible end-to-end.

## 1. Discovery

Two kinds of GitHub sources were searched via the REST API on **2026-12-04**:

**A. Code search** — files that *are* agent prompts by convention (the modern agent-instruction
standards plus classic system-prompt file layouts):

| query | hits kept |
|---|---|
| `filename:AGENTS.md` | 800 |
| `filename:CLAUDE.md` | 500 |
| `filename:GEMINI.md` | 200 |
| `filename:.cursorrules` | 200 |
| `path:.cursor/rules` | 200 |
| `filename:copilot-instructions.md` | 200 |
| `filename:.windsurfrules` | 100 |
| `filename:.clinerules` | 100 |
| `filename:system_prompt.md` / `system-prompt.md` / `system_prompts.md` | 500 |
| `filename:SKILL.md` | 250 |
| `"You are an agent" extension:md` | 250 |
| `"You are a helpful AI agent"` | 100 |
| `"You have access to tools" extension:md` | 150 |

Forks and private repos excluded at search time. Results are GitHub's best-match order;
the pool was **re-ranked by repository `pushed_at`** before content fetching (see §3).

**B. Repository search (sorted by `updated`)** — living prompt *collections* (e.g. leaked
product system-prompt archives, cursorrule libraries, agent prompt lists), found via
`system prompts`, `agent prompts`, `topic:cursorrules`, `topic:system-prompts`,
`prompt library agent`, plus a few well-known archives. Each candidate repo's git tree was
scanned once and files matching prompt-like paths (`prompts/`, `agents/`, `roles/`,
`*agent*.md`, `*system*prompt*.md`, rules files, skills) were added as candidates
(capped at 150 per repo).

## 2. Candidate pool

`4200` raw candidates across `1034` repositories, deduplicated at three
levels before fetching:

1. `(repo, path)` pairs,
2. git **blob SHAs** (byte-identical files across repos collapse),
3. after fetching, **normalized content hashes** (whitespace-collapsed, lowercased) —
   near-identical templates count once.

## 3. Recency ("latest")

GitHub's code-search API cannot sort by date, so recency is enforced by:

1. ranking the whole pool by repository `pushed_at` (newest first),
2. fetching contents newest-first until the target pool size was reached —
   every repository in the final pool was pushed **within weeks of mining time**,
3. fetching the **last commit date of each file** (batched GraphQL
   `history(path:…)` queries, `miner/04_dates.py`) for the top of the pool,
4. keeping only files last touched on or after **2025-01-01**, then
5. selecting the **1,000 files with the most recent per-file dates** —
   newest first, subject to two balance caps:
   - **max 40 prompts per source repo** (so no archive dominates), and
   - **≤40% of the set from prompt-library/collection repos** (≥60% comes from
     independent projects' own files — `AGENTS.md`, `.cursorrules`, skills,
     system prompts committed by their actual owners).

So "latest" = the most recently *edited* prompt files we could date, not just
recently-pushed repos. Date distribution: `charts/months.png`.

## 4. Quality filters

A fetched file enters the pool only if:

- 120 B – 400 KB, decodable text;
- not a license/boilerplate file;
- not a link-farm (link density);
- actually addresses an agent or reads as instructions ("you/your", or
  must/should/always/never/instructions/rules/act-as/role/tools/workflow…);
- not mostly code blocks.

## 5. Classification

Each of the 1,000 prompts was classified by `deepseek-v4.1-flash` (via OpenCode Go gateway)
in batches of 10, temperature 0.1, JSON mode, with a fixed 10-category taxonomy
(`TAXONOMY.md`). Each prompt got: category, language, opening style, `has_tools`,
`has_output_format`, and a ≤12-word summary. Deterministic features (lengths, headings,
frontmatter, XML tags, rule counts, phrase presence) were extracted by regex in Python and
are included per prompt in `data/prompts.jsonl`.

## 6. Limitations (honest ones)

- Code-search pools are best-match samples of a much larger universe
  (e.g. ~1.36M `AGENTS.md` files exist; 800 best matches were pooled, then re-ranked by
  date). The dataset is "the latest 1,000 of a large, date-ranked pool", not a census.
- "Per-file date" = last commit touching that path on the default branch; renames and
  force-pushes can distort it. Files whose date could not be resolved fell back to the
  repo's `pushed_at`.
- `filename:` matching in GitHub code search is fuzzy (e.g. `SKILL.md` also matches
  `skills.md`); the classifier catches misfiled prompts, and obvious non-prompts were
  dropped before the final 1,000.
- GitHub API rate limits (30 search/min, 5,000 core/hour) shaped pool sizes.
- Non-English prompts are included (language labeled) — agent prompting is a global
  practice and dropping them would undercount real usage.
- Everything here was public on GitHub at mining time; content belongs to its original
  authors (see `SOURCES.md`).
