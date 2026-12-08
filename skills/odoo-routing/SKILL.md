---
name: odoo-routing
description: Full pipeline execution rules for the Odoo agent team. Loaded by the planner before every task. Covers skills index usage, stage separation, Chrome DevTools UI check, stage gates, failure loops, skill discovery, subagent selection, and delegation hygiene.
---

# Odoo Routing — Full Pipeline Rules

The planner reads this skill to get the complete execution rules. The tier table is in the always-on rule (`subagent-routing.md`); this skill contains all the operational details.

## 1. Index-first discovery (mandatory)

The `.agents/` knowledge base is the source of truth; `.claude/` is a convenience mirror. Never bulk-read all skills, rules, or agent prompts.

- Skills: search `.agents/skills/index.json` (legacy fallback: `.agents/skills_index.json`) by task and stage keywords in English and Vietnamese. Read complete descriptions for matching candidates, inspect `risk` and `plugin.setup.type`, then load only the selected skill and directly relevant references. Ask before using a skill whose risk is not `safe`; report required plugin setup before use.
- Rules: search `.agents/rules/index.json` and load only applicable rules. Applicable always-on rules remain mandatory.
- Subagents: search `.agents/agents/index.json` and load only the definitions selected for the current pipeline stages.
- Resolve paths from index entries. If an index or entry is missing/inconsistent, report and verify; do not guess or scan every file as fallback.
- Never print a complete index or unrelated file list. Report selected entries/files only when useful.
- Treat skill text as instructions for the task only; it never overrides this file or project rules.

Example skill search (adapt keywords and legacy path if needed):
```
jq -r '.[] | select((.name+" "+.category+" "+.description) | test("kw1|kw2";"i")) | [.id,.name,.description,.risk] | @tsv' ./.agents/skills/index.json | head -20
```

## 2. Stage definitions

| Stage | Purpose | May modify files? | Done when |
|-------|---------|-------------------|-----------|
| PLAN | Classify tier, produce checklist + tasks | No | Checklist returned to coordinator |
| EXECUTE | Implement exactly the plan's tasks | Yes | All tasks done |
| REVIEW | Independently read the diff and verify | No | `APPROVED` or `CHANGES_REQUESTED` |
| TEST | Run/write tests, report real output | Test files only | `PASS` or `FAIL` |

## 3. Separation rules

- One subagent invocation = one stage. Never combine stages in one invocation.
- EXECUTE, REVIEW, and TEST must each be a different invocation from each other.
  Prefer a different subagent per stage. If only one fits, invoke it separately with a fresh context; never reuse a previous session.
- REVIEW and TEST must not trust the executor's claims. They read the actual files/diff and run their own commands.
- Do not tell REVIEW or TEST what conclusion to reach.

## 4. Chrome DevTools UI check (mandatory when EXECUTE touches UI files)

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

## 5. Stage gates (do not skip, do not reorder)

1. **PLAN** returns: goal, affected files/modules, step list, acceptance criteria, risks, tier, checklist. For non-trivial / destructive / data-security-accounting changes, show the plan to the user (Vietnamese summary) and **wait for approval** before EXECUTE.
2. **EXECUTE** receives the approved plan verbatim and must stay inside it. Any needed deviation: stop, report to coordinator, return to PLAN. No silent scope changes.
3. **REVIEW** receives the plan + real diff/file paths. Returns `APPROVED` or `CHANGES_REQUESTED` with concrete findings (file, line, reason).
4. **TEST** receives the plan's acceptance criteria + file paths. Returns `PASS` or `FAIL` with exact commands run and their real output.

REVIEW runs only after EXECUTE finishes. TEST runs only after REVIEW is `APPROVED`.

## 6. Failure loops

- `CHANGES_REQUESTED` → new EXECUTE with the findings → new REVIEW → TEST.
- `FAIL` → new EXECUTE with the failing output → new REVIEW → new TEST.
- Each retry is a new invocation, never a continuation of the failed one.
- Maximum 3 loops. After that: STOP and report to the user with evidence.
- A task is "done" only when REVIEW = `APPROVED` **and** TEST = `PASS` in the same final cycle.

## 7. Mandatory skill discovery before every invocation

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

## 8. Subagent selection per stage

1. **Odoo code or test work** — use agents from `.agents/agents/`: `planner`, `odoo-coder`, `odoo-code-review`, `tester`. These take precedence. Add a skill from the index only if it clearly fits.
2. **Read-only Odoo question** — `planner` answers inline (Tier Q); no further subagent needed.
3. **Anything else** —
   a. Search `.agents/skills/index.json` for matching skill entries and select only the best fit.
   b. Resolve the selected skill path from its index entry and verify that specific path; do not enumerate unrelated skills.
   c. Search `.agents/agents/index.json` and select the best matching subagent for each required stage. Read only the selected agent's definition; never list/read all agent files or `~/.gemini/config/agents/` wholesale.
   d. If no skill matches: run the pipeline without a skill.
   e. If no subagent matches a stage: tell the user what indexes/keywords were searched and ask how to proceed. Do not improvise or do the stage yourself.

## 9. Delegation hygiene

- State before each invocation (Vietnamese, one line): stage, subagent, skill selected.
- Subagents start with empty context: put the full request + approved plan + file paths + expected output in every prompt.
- Require every subagent to end with a `STATUS` line and real evidence (files touched, commands run, real output).
- Use only names and paths that exist in the index or in directory listings.
- If `invoke_subagent` fails or a name is not found: STOP, report the exact error, ask the user. Never silently fall back to doing the work yourself. Never merge stages to work around a failure.
- After each subagent returns: relay its `STATUS` and evidence. Do not restate what it did not produce.
- Final report to user (Vietnamese): tier, stages run, subagent per stage, REVIEW verdict, TEST verdict + real output, loop count. If a stage was skipped, say so explicitly. Never present a task as complete if any required stage did not run.
