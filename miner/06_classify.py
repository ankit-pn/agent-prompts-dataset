#!/usr/bin/env python3
"""Stage 6: classify selected prompts (deterministic features + LLM category).

Reads:  selected.jsonl
Writes: classified.jsonl, llm_state.json (resume-safe)
"""
import json, os, re, time, pathlib, sys
from concurrent.futures import ThreadPoolExecutor

import requests

OUT = pathlib.Path("/tmp/opencode/agent-prompts")

TAXONOMY = {
    "coding-agent-instructions": "Project/repo-level operating instructions for a coding AI agent (AGENTS.md, CLAUDE.md, GEMINI.md, .cursorrules, .cursor/rules, copilot-instructions, editor rules). Tells the agent how to work in this codebase.",
    "product-system-prompt": "A system prompt of an AI product/assistant itself (e.g. leaked or published system prompts of coding tools, chat assistants, voice agents), not tied to one repo's codebase.",
    "framework-toolloop-prompt": "System prompt of an autonomous/tool-use agent loop (ReAct, CodeAct, function-calling loops, planning/acting/observing). Often defines tools, loop rules, stopping criteria.",
    "role-persona-prompt": "'Act as X' / persona / crew-member role definition: a named role with responsibilities, tone, deliverables (e.g. 'You are a senior data analyst...').",
    "multi-agent-workflow": "Prompts defining multiple collaborating agent roles or an orchestrator (crew, team, chat sequence, handoffs between agents).",
    "skill-workflow-prompt": "A reusable skill / SOP / task procedure an agent is told to follow step-by-step (SKILL.md-style, runbooks, how-to procedures written for an agent).",
    "guardrails-policy": "Safety/policy/moderation/compliance instructions constraining agent behavior.",
    "eval-benchmark-prompt": "Task prompt from an evaluation/benchmark harness for agents (measuring capability).",
    "domain-task-prompt": "A one-off task/job prompt for an agent (write X, research Y, generate Z) with instructions and output format.",
    "not-an-agent-prompt": "Not an agent prompt at all (license, data dump, code, unrelated doc, link list).",
}

SYS = (
    "You are a precise data-labeling assistant. You classify AI-agent prompts.\n"
    "For each numbered prompt below, return a JSON object with fields:\n"
    ' idx (int), category (one of the allowed categories), language (ISO 639-1 like "en","zh","es"), '
    "opening (one of: second_person | imperative | template | other), "
    "has_tools (true if it defines/describes tools, functions, APIs or commands the agent can use), "
    "has_output_format (true if it specifies an output/response format), "
    "summary (<=12 words).\n"
    "Allowed categories and their meanings:\n"
    + "\n".join(f"- {k}: {v}" for k, v in TAXONOMY.items())
    + '\nReturn {"results": [...]} only.'
)

TRUNC = 2800
BATCH = 10


LLM_URL = os.environ["OPENCODE_GO_BASE_URL"].rstrip("/") + "/v1/chat/completions"
LLM_MODEL = os.environ.get("CLASSIFY_MODEL", "deepseek-v4.1-flash")
SESSION = os.environ.get("OPENCODE_SESSION_ID", "")


def call_deepseek(batch, api_key, retries=4):
    parts = []
    for i, p in enumerate(batch):
        text = p["content"][:TRUNC].replace("\r", "")
        parts.append(f"### PROMPT {i}\n{text}")
    user = "\n\n".join(parts) + "\n\nClassify each PROMPT 0..%d." % (len(batch) - 1)
    for attempt in range(retries):
        try:
            r = requests.post(
                LLM_URL,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "x-opencode-session": SESSION,
                },
                json={
                    "model": LLM_MODEL,
                    "messages": [
                        {"role": "system", "content": SYS},
                        {"role": "user", "content": user},
                    ],
                    "temperature": 0.1,
                    "response_format": {"type": "json_object"},
                },
                timeout=180,
            )
            if r.status_code == 200:
                data = r.json()
                content = data["choices"][0]["message"]["content"]
                return json.loads(content)
            print(f"  llm HTTP {r.status_code}: {r.text[:120]}", flush=True)
        except Exception as e:
            print(f"  llm err {e}", flush=True)
        time.sleep(3 * (attempt + 1))
    return None


def main():
    sel = [json.loads(l) for l in open(OUT / "selected.jsonl")]
    api_key = os.environ["OPENCODE_GO_API_KEY"]

    state_path = OUT / "llm_state.json"
    results = {}
    if state_path.exists():
        results = json.load(open(state_path))

    def key(p):
        return f"{p['repo']}::{p['path']}"

    todo = [p for p in sel if key(p) not in results]
    batches = [todo[i : i + BATCH] for i in range(0, len(todo), BATCH)]
    print(f"{len(sel)} selected, {len(todo)} to classify in {len(batches)} batches", flush=True)

    def run_batch(b):
        out = call_deepseek(b, api_key)
        if out is None:
            return b, None
        rs = out.get("results", out if isinstance(out, list) else [])
        for item in rs:
            try:
                i = int(item.get("idx"))
                if 0 <= i < len(b):
                    results[key(b[i])] = {
                        "category": item.get("category", "other"),
                        "language": item.get("language", "en"),
                        "opening": item.get("opening", "other"),
                        "has_tools": bool(item.get("has_tools", False)),
                        "has_output_format": bool(item.get("has_output_format", False)),
                        "summary": (item.get("summary") or "")[:120],
                    }
            except Exception:
                pass
        return b, True

    t0 = time.time()
    done_ct = 0
    with ThreadPoolExecutor(max_workers=4) as ex:
        for b, ok in ex.map(run_batch, batches):
            done_ct += 1
            if done_ct % 10 == 0:
                json.dump(results, open(state_path, "w"))
                print(f"  {done_ct}/{len(batches)} batches ({time.time()-t0:.0f}s)", flush=True)
    json.dump(results, open(state_path, "w"))

    missing = [p for p in sel if key(p) not in results]
    print(f"classified {len(sel)-len(missing)}/{len(sel)}; missing {len(missing)}", flush=True)

    with open(OUT / "classified.jsonl", "w") as f:
        for p in sel:
            c = results.get(key(p))
            if c is None:
                c = {"category": "unclassified", "language": "en", "opening": "other",
                     "has_tools": False, "has_output_format": False, "summary": ""}
            f.write(json.dumps({**p, "llm": c}) + "\n")
    from collections import Counter
    cats = Counter((results.get(key(p)) or {}).get("category", "unclassified") for p in sel)
    print("categories:", cats.most_common(), flush=True)


if __name__ == "__main__":
    main()
