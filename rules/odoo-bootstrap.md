---
trigger: always_on
description: Hard gate before any Odoo code work - read the version skill from disk and delegate through invoke_subagent. Does not depend on automatic skill discovery.
---

# Odoo bootstrap (always on)

Applies whether you are chatting directly or acting as coordinator.

## A. Read the version skill before writing Odoo code

Before you write, edit, review or debug ANY Odoo code (Python, XML, JS, CSV), including quick answers in chat:

1. Read `.agents/.env.local` and take `ODOO_VERSION` (e.g. `19.0`).
2. `view_file` `.agents/skills/odoo-<ODOO_VERSION>/SKILL.md` and `references/api-highlights.md`.
3. `view_file` the one reference guide that matches the task (model, view, security, ...).
4. Start your reply with one line: `Skill: odoo-<ODOO_VERSION> (read: <files>)`.

No read, no code. If a skill or file cannot be opened, say so - never fill the gap from memory.
Odoo APIs not covered by the skill must be checked by grepping the installed `odoo/` and `addons/`.

## B. Delegate with invoke_subagent

- Any request that creates or changes files: call `invoke_subagent` with `planner` FIRST, then follow its checklist
  (EXECUTE = `odoo-coder`, REVIEW = `odoo-code-review`, TEST = `tester`). Do not write the code yourself.
- Pure questions or explanations about code: you may answer directly, but rule A still applies.
- Never claim a subagent ran unless `invoke_subagent` was actually called in this session.

## C. Mandatory Skill Execution Protocol

When activating any skill in `.agents/skills/<skill-name>/`:

1. **MUST** run `ls -la .agents/skills/<skill-name>/` and `ls -la .agents/skills/<skill-name>/references/` (if it exists) before starting the task — print the file list in the response.
2. **MUST** read the ENTIRE `SKILL.md` from the first line to the last. If the tool returns `truncated`, continue reading the remaining lines using `StartLine` / `ByteOffset` until the full file is read.
3. **NEVER** regenerate assets (images, templates, scripts) if they already exist in the skill folder or `references/`.
4. Before writing code or creating files, **MUST** briefly list the asset files found and confirm they will be reused (no fabrication).
5. If `SKILL.md` references a file in `references/`, **must read that file** before performing the related work.
