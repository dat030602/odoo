---
trigger: always_on
description: Odoo code gate: use indexes to load only the matching version skill and task-specific references, then delegate file changes through planner.
---

# Odoo bootstrap (always on)

Applies whether chatting directly or coordinating implementation.

## A. Index-first knowledge loading

`.agents/` is the source of truth; `.claude/` is a mirror. Do not read all skills, references, rules, or subagent definitions.

- Discover applicable rules in `.agents/rules/index.json`, skills in `.agents/skills/index.json` (legacy fallback `.agents/skills_index.json`), and subagents in `.agents/agents/index.json`.
- Search by task keywords; review complete descriptions and skill risk metadata for matches. Load only selected materials. If paths/index entries are missing or inconsistent, report and verify rather than guessing or scanning everything.
- Always-on rules still apply when relevant. Do not print unrelated index entries or file listings.

## B. Read the version skill before Odoo code work

Before writing, editing, reviewing, or debugging Odoo code (Python, XML, JS, CSV), including quick answers:

1. Read `.agents/.env.local` and take `ODOO_VERSION`.
2. Find `odoo-<ODOO_VERSION>` via the skill index and verify its indexed path.
3. Read only that skill's `SKILL.md`, `references/api-highlights.md`, and the one additional reference guide matching the task.
4. Start the reply with `Skill: odoo-<ODOO_VERSION> (read: <files>)`.

No required read, no code. If a required file cannot be opened, say so—never fill the gap from memory. Verify APIs not covered by the skill by searching installed `odoo/` and `addons/` source.

## C. Planner-first delegation

- For any request that changes files, call planner FIRST and follow its checklist. Select later subagents through `.agents/agents/index.json`; invoke only the stages planner specifies. Do not write code yourself.
- Pure questions/explanations may be answered directly, applying section B as relevant.
- Never claim a subagent ran unless it was actually invoked.

## D. Selected-skill protocol

When using a skill, first discover it through the index, then read its complete `SKILL.md`. Read only referenced files needed for this task. Reuse relevant existing assets; do not regenerate them. Avoid enumerating or listing unrelated skill assets.
