# .agents — AI Agent Configuration

This folder contains the AI agent configuration for the Odoo workspace: rules, agents, and skills used by Antigravity and compatible tools such as Claude Code.

## Index-first loading (mandatory)

`.agents/` is the source of truth; `.claude/` is a convenience mirror. Do not read the whole knowledge base or enumerate unrelated files.

- Search `.agents/skills/index.json` (legacy fallback: `.agents/skills_index.json`) to discover skills. Read full matching descriptions and risk metadata; load only selected skills and task-specific references.
- Search `.agents/rules/index.json` to find applicable rules; load only those rules (including relevant always-on rules).
- Search `.agents/agents/index.json` to select subagents; load only definitions needed for required stages.
- Verify paths listed by indexes. If an index/entry is missing or inconsistent, report and verify; do not guess or bulk-scan.
- Do not print full indexes or unrelated file lists.

For Odoo code, read `.agents/.env.local`, select the matching version skill from the index, and load only its `SKILL.md`, `references/api-highlights.md`, and the task-relevant reference. For file changes, invoke planner first and follow its checklist.

See the indexed routing rule/skill for the complete pipeline. Other project conventions remain in their individually indexed files.

## Local Configuration

Project defaults live in `.env.local` (excluded from git): `MODULE_PREFIX`, `AUTHOR`, and `ODOO_VERSION`.

## Key Rules

- Each model is one Python file and one XML views file.
- Never create a `res.groups` record unless explicitly requested.
- UI access guards and multi-user testing requirements are defined in the applicable indexed rules and skills.

## Adding or Updating Content

Use the relevant index to find the source file for a rule, skill, or agent before editing it. Update its index entry only when the content or path changes.
