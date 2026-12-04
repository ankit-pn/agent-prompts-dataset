# TAXONOMY

Ten categories, assigned per prompt by `deepseek-v4.1-flash` (temperature 0.1, JSON mode,
batched), with a fixed rubric. The classifier prompt and rules are in `miner/06_classify.py`.

## Categories

| category | definition | count |
|---|---|---|
| `coding-agent-instructions` | repo-level operating instructions for coding agents (AGENTS.md, CLAUDE.md, rules files) | 492 |
| `skill-workflow-prompt` | reusable skills / SOPs / procedures for agents (SKILL.md-style) | 238 |
| `product-system-prompt` | system prompts of AI products/assistants (leaked or published) | 72 |
| `domain-task-prompt` | one-off task prompts with instructions and output format | 68 |
| `role-persona-prompt` | 'act as X' / persona / crew-member role definitions | 62 |
| `framework-toolloop-prompt` | autonomous tool-use loop system prompts (ReAct, CodeAct, function calling) | 20 |
| `guardrails-policy` | safety / policy / moderation constraints | 19 |
| `eval-benchmark-prompt` | evaluation/benchmark task prompts | 18 |
| `multi-agent-workflow` | multi-agent roles, orchestrators, handoffs | 11 |

### `coding-agent-instructions`
Project/repo-level operating instructions for a coding AI agent — `AGENTS.md`, `CLAUDE.md`,
`GEMINI.md`, `.cursorrules`, `.cursor/rules`, `copilot-instructions.md`, `.clinerules`,
`.windsurfrules`. Tells an agent how to work in one specific codebase: commands, style,
architecture rules, do/don't.

### `product-system-prompt`
The system prompt of an AI *product* (coding tools, chat/voice assistants, deep-research
agents) — leaked or published archives. Persona + capabilities + hard rules, not tied to
one repo's codebase.

### `framework-toolloop-prompt`
System prompts for autonomous tool-use loops — ReAct/CodeAct/function-calling agents.
Define the plan→act→observe cycle, tool schemas, stopping criteria, error handling.

### `role-persona-prompt`
"Act as X" / crew-member role definitions: a named role with responsibilities, tone and
deliverables ("You are a senior data analyst who…").

### `multi-agent-workflow`
Prompts defining several collaborating roles or an orchestrator: crews, teams, handoffs,
chat sequences between agents.

### `skill-workflow-prompt`
Reusable skills / SOPs / runbooks an agent is told to follow step by step — `SKILL.md`-style
procedures, often with YAML frontmatter.

### `guardrails-policy`
Safety, policy, moderation, compliance constraints on agent behavior.

### `eval-benchmark-prompt`
Task prompts from evaluation/benchmark harnesses that measure agent capability.

### `domain-task-prompt`
One-off task/job prompts (write/research/generate X) with instructions and an expected
output format.

### `not-an-agent-prompt`
Not an agent prompt (licenses, data dumps, unrelated docs). Dropped before the final 1,000.

## Auxiliary labels

Per prompt we also record:

- `language` — ISO 639-1 primary language of the prompt;
- `opening_style` — `second_person` ("You are…"), `imperative`, `template`, `other`;
- `has_tools` — defines/describes tools, functions, APIs or commands;
- `has_output_format` — specifies a response/output format;
- `summary` — ≤12 words.

## Examples per category

- **coding-agent-instructions**: [0002_lg-devhub-extension-work_AGENTS.md](../data/raw/0002_lg-devhub-extension-work_AGENTS.md), [0008_ANI-IN-policy-advisor-assist_CLAUDE.md](../data/raw/0008_ANI-IN-policy-advisor-assist_CLAUDE.md)
- **skill-workflow-prompt**: [0001_shihaanhussain-style-bible_SKILL.md](../data/raw/0001_shihaanhussain-style-bible_SKILL.md), [0003_dsj1984-mandrel_session-titles.md](../data/raw/0003_dsj1984-mandrel_session-titles.md)
- **product-system-prompt**: [0006_tmwrk34-tg-downloader_system_prompt.txt](../data/raw/0006_tmwrk34-tg-downloader_system_prompt.txt), [0042_dohaismail01-MedExtractt_prompt.md](../data/raw/0042_dohaismail01-MedExtractt_prompt.md)
- **domain-task-prompt**: [0009_ANI-IN-policy-advisor-assist_instructions.md](../data/raw/0009_ANI-IN-policy-advisor-assist_instructions.md), [0036_dohaismail01-MedExtractt_select_prompt.md](../data/raw/0036_dohaismail01-MedExtractt_select_prompt.md)
- **role-persona-prompt**: [0047_linwei1123-weian-armor_weian-compat.md](../data/raw/0047_linwei1123-weian-armor_weian-compat.md), [0067_dsj1984-mandrel_story-worker.md](../data/raw/0067_dsj1984-mandrel_story-worker.md)
- **framework-toolloop-prompt**: [0233_brignano-ai-tools_runtime-observation.md](../data/raw/0233_brignano-ai-tools_runtime-observation.md), [0271_asgeirtj-system_prompts_leaks_claude-code-headless-fable-5.2.md](../data/raw/0271_asgeirtj-system_prompts_leaks_claude-code-headless-fable-5.2.md)
- **guardrails-policy**: [0070_dsj1984-mandrel_security-baseline.md](../data/raw/0070_dsj1984-mandrel_security-baseline.md), [0073_dsj1984-mandrel_code-quality-guardrails.md](../data/raw/0073_dsj1984-mandrel_code-quality-guardrails.md)
- **eval-benchmark-prompt**: [0165_vchandela-agents-library_prompt.md](../data/raw/0165_vchandela-agents-library_prompt.md), [0166_vchandela-agents-library_prompt.md](../data/raw/0166_vchandela-agents-library_prompt.md)
- **multi-agent-workflow**: [0044_ashita0801-entropy_agent-coordination.md](../data/raw/0044_ashita0801-entropy_agent-coordination.md), [0058_dsj1984-mandrel_mandrel-orchestrate.md](../data/raw/0058_dsj1984-mandrel_mandrel-orchestrate.md)
