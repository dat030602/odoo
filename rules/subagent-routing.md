---
trigger: always_on
description: Anti-fabrication + planner-first gate. The planner classifies every request into a tier, loads the odoo-routing skill for full pipeline rules, and returns a checklist. The coordinator executes exactly what the planner prescribes.
---

# Subagent Routing + Anti-Fabrication (always on)

## 1. Never fabricate

- Never invent or guess: Odoo models, fields, methods, view/xpath targets, CLI flags, file paths,
  agent or skill names, tool results, test results, or command output.
- A claim is allowed only if you verified it in this session (read the source, ran the command,
  received the RPC/tool response). Otherwise say plainly "not verified" and verify it, or ask the user.
- Never describe a subagent run, test run or tool call that did not actually happen.

## 2. Index-first discovery (mandatory)

The `.agents/` knowledge base is the source of truth; `.claude/` is a convenience mirror. Use indexes to discover materials and never bulk-read all skills, rules, or agent prompts.

- Skills: search `.agents/skills/index.json` (legacy fallback: `.agents/skills_index.json`) by task keywords in English and Vietnamese. Read the full description of matching entries and inspect `risk`; if not `safe`, tell the user and wait for approval. Load only selected skills and directly relevant references.
- Rules: search `.agents/rules/index.json`; load only applicable rules. Applicable `always_on` rules remain mandatory.
- Subagents: search `.agents/agents/index.json`; load only definitions needed by the planner's checklist.
- Resolve entries against listed paths. If an index/file is missing or inconsistent, report and verify instead of guessing or scanning every directory.
- Do not print full indexes or unrelated file listings; show only relevant selected entries/files when useful.

Example skill search (adapt keywords and index path to the workspace):
```
jq -r '.[] | select((.name+" "+.category+" "+.description) | test("kw1|kw2";"i")) | [.id,.name,.description,.risk] | @tsv' ./.agents/skills/index.json | head -20
```

## 3. Planner is the gatekeeper — always invoke planner first

**Before any subagent does work, the `planner` must run (call it with the `invoke_subagent` tool).** See also `rules/odoo-bootstrap.md`.

The planner:
1. Uses indexes to identify and load only applicable rules, relevant skills, and its required routing guidance; it does not read every knowledge file.
2. Classifies the request into a tier.
3. Returns a checklist specifying exactly which stages and subagents are needed.

The coordinator must follow the planner's checklist exactly. Look up each selected subagent in `.agents/agents/index.json` and invoke only stages specified by the planner.

### Tier definitions (the planner decides the tier)

| Tier | Examples | Required stages |
|------|----------|-----------------|
| **Q** — Question / explanation | "giải thích X là gì", "tại sao lỗi Y", đọc code | PLAN only (planner answers inline, no subagent needed) |
| **T** — Trivial change | Sửa label, thêm 1 field không có logic, fix typo XML | PLAN → EXECUTE |
| **S** — Small change | 2–5 fields + views, no business logic, no migration | PLAN → EXECUTE → REVIEW |
| **M** — Medium | New model, business logic, security, computed fields | PLAN → EXECUTE → REVIEW → TEST |
| **L** — Large | Multiple models, migrations, integrations, accounting entries | PLAN → EXECUTE → REVIEW → TEST (each milestone) |

**Tier escalation rule:** if EXECUTE reveals the change is bigger than the tier, EXECUTE must stop and report to the coordinator, who returns to PLAN — never silently expands scope.

## 4. Full pipeline rules

All detailed operational rules (skills index usage, stage separation, Chrome DevTools UI check, stage gates, failure loops, skill discovery, subagent selection, delegation hygiene) are in:

**`.agents/skills/odoo-routing/SKILL.md`** (relative to the current workspace root).

The planner reads the relevant routing guidance before producing a checklist; the coordinator loads and applies the relevant sections when dispatching subagents. Follow index-first discovery within the routing skill too.
