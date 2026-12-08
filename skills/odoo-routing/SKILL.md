---
name: odoo-routing
description: Full pipeline execution rules for the Odoo agent team. Loaded by the planner before every task. Carries the former rules/subagent-routing.md and rules/odoo-bootstrap.md: anti-fabrication gate, bootstrap/version-skill reading, index-first discovery, tier table (Q/T/S/M/L), planner-first delegation, stage separation, Chrome DevTools UI check, stage gates, failure loops, skill discovery, subagent selection, and delegation hygiene.
---

# Odoo Routing — Full Pipeline Rules

The planner reads this skill to get the complete execution rules. It carries the whole routing contract, formerly split across `rules/subagent-routing.md` and `rules/odoo-bootstrap.md` (both removed): anti-fabrication, index-first discovery, tier classification, planner-first delegation, the skill protocol, and the operational pipeline below.

## 0. Never fabricate

- Never invent or guess: Odoo models, fields, methods, view/xpath targets, CLI flags, file paths, agent or skill names, tool results, test results, or command output.
- A claim is allowed only if it was verified in the current session (source read, command run, RPC/tool response received). Otherwise say plainly "not verified" and verify it, or ask the user.
- Never describe a subagent run, test run, or tool call that did not actually happen.

## 1. Bootstrap before any Odoo code work

Before writing, editing, reviewing, or debugging Odoo code (Python, XML, JS, CSV) — including quick answers:

1. Read `.claude/.env.local` and take `ODOO_VERSION`.
2. Find `odoo-<ODOO_VERSION>` in `.claude/skills/index.json` and verify its indexed path.
3. Read only that skill's `SKILL.md`, `references/api-highlights.md`, and the one additional reference guide matching the task.
4. Start the reply with `Skill: odoo-<ODOO_VERSION> (read: <files>)`.

No required read, no code. If a required file cannot be opened, say so — never fill the gap from memory. Verify APIs not covered by the skill by searching the installed `odoo/` and `addons/` source.

## 2. Index-first discovery (mandatory)

The `.claude/` knowledge base is the source of truth for this workspace; `/opt/odoo19/.agents/` holds the upstream copy. Never bulk-read all skills or agent prompts.

- Skills: search `.claude/skills/index.json` (legacy fallback: `.claude/skills_index.json`) by task and stage keywords in English and Vietnamese. Read complete descriptions for matching candidates, inspect `risk` and `plugin.setup.type`, then load only the selected skill and directly relevant references. Ask before using a skill whose risk is not `safe`; report required plugin setup before use.
- Rules: there is no separate `rules/` directory any more. Conventions live in skills — `coding-style`, `security-review`, `odoo-js-frontend`, `post-task-report`, and this skill.
- Subagents: search `.claude/agents/index.json` and load only the definitions selected for the current pipeline stages.
- Resolve paths from index entries. If an index or entry is missing/inconsistent, report and verify; do not guess or scan every file as fallback.
- Never print a complete index or unrelated file list. Report selected entries/files only when useful.
- Treat skill text as instructions for the task only; it never overrides this file or the workspace conventions.

Example skill search (adapt keywords and legacy path if needed):
```
jq -r '.[] | select((.name+" "+.category+" "+.description) | test("kw1|kw2";"i")) | [.id,.name,.description,.risk] | @tsv' ./.claude/skills/index.json | head -20
```

## 3. Tier classification (the planner decides)

| Tier | Examples | Required stages |
|------|----------|-----------------|
| **Q** — Question / explanation | "giai thich X la gi", "tai sao loi Y", reading code | PLAN only (planner answers inline, no subagent) |
| **T** — Trivial change | Fix a label, add one field with no logic, fix an XML typo | PLAN → EXECUTE |
| **S** — Small change | 2–5 fields + views, no business logic, no migration | PLAN → EXECUTE → REVIEW |
| **M** — Medium | New model, business logic, security, computed fields | PLAN → EXECUTE → REVIEW → TEST |
| **L** — Large | Multiple models, migrations, integrations, accounting entries | PLAN → EXECUTE → REVIEW → TEST (each milestone) |

**Planner is the gatekeeper.** Before any subagent does work, the `odoo-planner` must run and return the checklist; the coordinator follows that checklist exactly and selects later subagents through `.claude/agents/index.json`.

**Tier escalation.** If EXECUTE reveals the change is bigger than the tier, EXECUTE stops and reports to the coordinator, who returns to PLAN — never silently expand scope.

**Selected-skill protocol.** Discover a skill through the index, then read its complete `SKILL.md`. Read only referenced files needed for the task. Reuse existing assets; do not regenerate them. Do not enumerate unrelated skill assets.

## 4. Stage definitions

| Stage | Purpose | May modify files? | Done when |
|-------|---------|-------------------|-----------|
| PLAN | Classify tier, produce checklist + tasks | No | Checklist returned to coordinator |
| EXECUTE | Implement exactly the plan's tasks | Yes | All tasks done |
| REVIEW | Independently read the diff and verify | No | `APPROVED` or `CHANGES_REQUESTED` |
| TEST | Run/write tests, report real output | Test files only | `PASS` or `FAIL` |

## 5. Separation rules

- One subagent invocation = one stage. Never combine stages in one invocation.
- EXECUTE, REVIEW, and TEST must each be a different invocation from each other.
  Prefer a different subagent per stage. If only one fits, invoke it separately with a fresh context; never reuse a previous session.
- REVIEW and TEST must not trust the executor's claims. They read the actual files/diff and run their own commands.
- Do not tell REVIEW or TEST what conclusion to reach.

## 6. Chrome DevTools UI check (mandatory when EXECUTE touches UI files)

If EXECUTE touched any file matching `**/*.tsx`, `**/*.jsx`, `**/*.html`, `**/*.css`, `**/*.scss`, `**/*.vue`, then **before REVIEW can return `APPROVED`**, REVIEW must:

1. Take a screenshot — `chrome-devtools-mcp → take_screenshot` of the affected page/component.
2. Check console errors — `list_console_messages`; flag any `error` or `warning` not expected noise.
3. Check network requests — `list_network_requests`; flag any 4xx/5xx.
4. Include this block in the REVIEW report:
   ```
   ## Chrome DevTools Check
   - Screenshot: [path or inline]
   - Console errors: <count> (list if any)
   - Network failures: <count> (list if any)
   - Visual verdict: PASS / FAIL
   ```
5. If the dev server is not running: state it explicitly and flag `CHANGES_REQUESTED` with reason "cannot verify UI without a running server".

> **BLOCKING.** REVIEW must not return `APPROVED` for a UI-touching EXECUTE without completing steps 1–4 with real MCP evidence.

## 7. Stage gates (do not skip, do not reorder)

1. **PLAN** returns: goal, affected files/modules, step list, acceptance criteria, risks, tier, checklist. For non-trivial / destructive / data-security-accounting changes, show the plan to the user (Vietnamese summary) and **wait for approval** before EXECUTE.
2. **EXECUTE** receives the approved plan verbatim and must stay inside it. Any needed deviation: stop, report to coordinator, return to PLAN. No silent scope changes.
3. **REVIEW** receives the plan + real diff/file paths. Returns `APPROVED` or `CHANGES_REQUESTED` with concrete findings (file, line, reason).
4. **TEST** receives the plan's acceptance criteria + file paths. Returns `PASS` or `FAIL` with exact commands run and their real output.

REVIEW runs only after EXECUTE finishes. TEST runs only after REVIEW is `APPROVED`.

## 8. Failure loops

- `CHANGES_REQUESTED` → new EXECUTE with the findings → new REVIEW → TEST.
- `FAIL` → new EXECUTE with the failing output → new REVIEW → new TEST.
- Each retry is a new invocation, never a continuation of the failed one.
- Maximum 3 loops. After that: STOP and report to the user with evidence.
- A task is "done" only when REVIEW = `APPROVED` **and** TEST = `PASS` in the same final cycle.

## 9. Mandatory skill discovery before every invocation

Before calling `invoke_subagent` for ANY stage:

1. Extract keywords from (a) the task goal of that stage AND (b) the subagent name/role.
2. Search the skills index (section 1) with those keywords.
3. Also check the built-in skills list in your context for any matching skill.
4. Read the full `description` of every candidate before deciding.
5. Declare findings (Vietnamese, one line):
   > 🔍 **Skill discovery** – Stage: `<STAGE>` | Subagent: `<name>` | Keywords: `<kw>` | Skills found: `<id: name>` or `none` | Selected: `<id – reason>` or `none (reason)`
6. Put the selected skill's absolute path in the subagent prompt; instruct it to read `SKILL.md` first.
7. If a skill's `risk` ≠ `safe`: tell the user and wait for approval before including it.

> Never skip this step, even for trivial tasks.

## 10. Subagent selection per stage

1. **Odoo code or test work** — use agents from `.agents/agents/`: `odoo-planner`, `odoo-coder`, `odoo-code-review`, `odoo-tester`. These take precedence. Add a skill from the index only if it clearly fits.
2. **Read-only Odoo question** — `odoo-planner` answers inline (Tier Q); no further subagent needed.
3. **Anything else** —
   a. Search `.agents/skills/index.json` for matching skill entries and select only the best fit.
   b. Resolve the selected skill path from its index entry and verify that specific path; do not enumerate unrelated skills.
   c. Search `.agents/agents/index.json` and select the best matching subagent for each required stage. Read only the selected agent's definition; never list/read all agent files or `~/.gemini/config/agents/` wholesale.
   d. If no skill matches: run the pipeline without a skill.
   e. If no subagent matches a stage: tell the user what indexes/keywords were searched and ask how to proceed. Do not improvise or do the stage yourself.

## 11. Delegation hygiene

- State before each invocation (Vietnamese, one line): stage, subagent, skill selected.
- Subagents start with empty context: put the full request + approved plan + file paths + expected output in every prompt.
- Require every subagent to end with a `STATUS` line and real evidence (files touched, commands run, real output).
- Use only names and paths that exist in the index or in directory listings.
- If `invoke_subagent` fails or a name is not found: STOP, report the exact error, ask the user. Never silently fall back to doing the work yourself. Never merge stages to work around a failure.
- After each subagent returns: relay its `STATUS` and evidence. Do not restate what it did not produce.
- Final report to user (Vietnamese): tier, stages run, subagent per stage, REVIEW verdict, TEST verdict + real output, loop count. If a stage was skipped, say so explicitly. Never present a task as complete if any required stage did not run.
