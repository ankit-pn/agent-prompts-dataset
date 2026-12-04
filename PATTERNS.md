# PATTERNS — what 1,000 of the latest agent prompts have in common

All numbers are computed over the final 1,000 prompts (`analysis/stats.json`).
Every file was committed to GitHub within ~6 weeks of mining (Nov–Dec 2026),
so this is a snapshot of how people prompt agents **right now**.

![months](charts/months.png)

## The 10 headline findings

1. **Agent prompts have become project documentation.** Nearly half the corpus
   (49.2%) is repo-level operating instructions for coding agents —
   `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `copilot-instructions.md`, rules
   files. The classic "act as X" persona prompt is a small minority (~6%).
   Agent prompting moved from chat windows into the repository.

2. **"Instructions" are the new prompt format.** Only ~27% of prompts contain
   a "You are…" line; the modal prompt is a **rulebook written in markdown**
   (median ~4.0k chars ≈ 1,000 tokens; avg 4.8 numbered rules + 22.3 bullets).
   The agent is addressed imperatively ("Run the linter. Never commit directly.")
   rather than given a persona.

3. **The verification culture is the strongest single signal.** 74.4% of
   prompts explicitly talk about verifying, testing, validating or linting.
   The modern loop is: do the work → *prove it* (tests/typecheck/build) →
   only then report. Prompts without a verification clause are the exception.

4. **Tools are declared, not implied.** 72.8% mention tools, functions, APIs
   or commands the agent may use. The newest pattern is a
   **subagent manifest in YAML frontmatter** —
   `name / description / model / effort / tools:` — picked up by harnesses
   automatically (26.9% of all prompts carry frontmatter).

5. **Output is a contract.** 70.3% specify an output or response format
   (JSON, markdown, schemas, exact report structure). Free-form answers are
   increasingly considered a bug.

6. **The guardrail grammar.** "Do not" appears in 62.1% of prompts and
   "Never" in 60.9% — the average prompt is as much about what *not* to do as
   what to do. Explicit safety/refusal language shows up in 24%, and
   "ask the user / clarify before acting" in 13.8% — escalation is designed in.

7. **A standard file name war is over (for now).** Among convention files:
   `AGENTS.md` (229) dominates, then `SKILL.md` (131), `CLAUDE.md` (98),
   `copilot-instructions.md` (40), `.cursorrules` (23), `GEMINI.md` (22),
   `.windsurfrules` (16), `.cursor/rules/*.mdc` (15), `.clinerules` (10).
   The vendor-specific `.cursorrules` era is giving way to the portable
   `AGENTS.md` standard, and **skills** (`SKILL.md`-style procedures, 23.8%
   of the corpus) are the fastest-growing prompt species.

8. **Structure beats prose.** The most common explicit sections are
   *Rules* (25.6%), *Workflow* (11.8%), *Instructions* (10%), *Context* (9.5%),
   *Style* (8.6%), *Output* (8.4%), *Testing* (8.2%), *Tools* (6.3%).
   42% of prompts use XML-ish delimiters (`<tools>`, `<workflow>` …) — mostly
   inside product system prompts — while repo-level instruction files
   standardize on markdown headers + YAML frontmatter.

9. **Memory & context are assumed features.** 56.5% reference memory,
   session, context or history — the agent is expected to *keep state*,
   and prompts increasingly define how (session notes, scratchpads, ledgers).

10. **It's a global practice.** 94.3% English, with Chinese (22), Portuguese
    (11), French, Spanish, Korean, German and eight more languages present —
    agent prompting patterns are copied worldwide, largely intact.

## The anatomy of a 2026 agent prompt

Reading across the corpus, the emerging template is:

```
1. identity/role        — "You are <name>, a <kind> agent" OR just "# Title"
2. environment/context  — cwd, platform, project layout, current date
3. tools                — what may be called, with modes/limits
4. workflow            — ordered steps, often with a static "map" first
5. rules               — numbered or bulleted constraints (do / never)
6. verification        — "run the tests before you report"
7. output contract      — exact format of the result
8. handoff/escalation  — "ask the user if unsure", when to stop
```

Typical real examples from this set:

> *"You are Rivet, an interactive CLI coding agent. … You have access to
> tools. Use them to read, write, and edit files, run shell commands, and
> search the codebase. … Verify your work — run tests, typecheck, or build
> after changes."* — product-style system prompt (`Primordial-Order/Tianshu-harness`)

> *"This file is for everyone who changes the repo, human or coding agent.
> A test caps it at 100 lines."* — modern `AGENTS.md` (`ShenSeanChen/waku-agent`)

> *"You run checks and report failures concisely. You do not edit files or
> try to fix anything."* — subagent persona with frontmatter manifest
> (`brignano/ai-tools/agents/test-runner.md`)

## Category census

| category | share | notes |
|---|---|---|
| coding-agent-instructions | 49.2% | repo-level operating manuals for coding agents |
| skill-workflow-prompt | 23.8% | reusable procedures/SOPs an agent follows step-by-step |
| product-system-prompt | 7.2% | system prompts of shipped agent products/assistants |
| domain-task-prompt | 6.8% | one-off job prompts (write/research/generate) |
| role-persona-prompt | 6.2% | "act as X" / crew-member role definitions |
| framework-toolloop-prompt | 2.0% | ReAct/CodeAct/tool-loop system prompts |
| guardrails-policy | 1.9% | safety/policy/moderation constraints |
| eval-benchmark-prompt | 1.8% | evaluation harness task prompts |
| multi-agent-workflow | 1.1% | orchestrators, crews, handoffs |

![categories](charts/categories.png)

## Notable micro-patterns

- **Length discipline.** Projects increasingly *test* their instruction
  files (caps like "100 lines max") — long AGENTS.md files get ignored by
  agents, so maintainers minimize them. Median 1,014 tokens; p90 ≈ 4.7k tokens.
- **Checklist-in, checklist-out.** Tool-loop prompts open with "Before
  starting work: 1. check registered backends… 2. check server health…" —
  the agent must prove the environment before acting.
- **Read-only-first.** Many skills mandate a read-only reconnaissance pass
  (static map, brief, route summary) *before* any mutation.
- **Report, don't fix.** Subagents are deliberately de-scoped: "Reports;
  does not fix." Narrow tool grants (`tools: Bash, Read, Grep, Glob`) match
  the narrow role.
- **License-aware corpus.** 37% MIT, 13% Apache-2.0, 4% CC0; 38% of source
  repos carry no license declaration (typical of prompt collections).

## Charts

`charts/` contains: `categories.png`, `months.png`, `phrases.png`
(phrase prevalence), `sections.png`, `file_types.png`, `lengths.png`.
Machine-readable aggregates: `analysis/stats.json`.
