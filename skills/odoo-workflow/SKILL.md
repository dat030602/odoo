---
name: odoo-workflow
description: >
  Mandatory pre-code gate and definition-of-done for ANY Odoo change (add field, override method,
  inherit view/xpath, OWL/JS patch, wizard, cron, controller, report, security, migration, bug fix,
  refactor, "optimize", "clean code", "stick to base"), Odoo 16-20. Also when the user pastes an
  Odoo traceback or install/upgrade error (ParseError "cannot be located in parent view", "Field
  ... does not exist", missing xmlid) or asks where an Odoo model, field, method, view or xmlid is
  defined. Run BEFORE brainstorming or planning: Odoo design questions are answered by tracing the
  real source into a Context Brief (file:line), not by open-ended Q&A or memory. Resolves the Odoo
  runtime and version, loads the matching odoo-<major> pack, and closes with install, test,
  upgrade, i18n, security and hygiene checks before commit.
---

# Odoo Workflow — trace first, then code

Every Odoo change must follow the steps below. **No citation → no code.**

Detailed tracing instructions, grep patterns, and edge-cases: see `references/tracing-guide.md`.
Version-specific Definition of Done commands: see `references/definition-of-done.md`.

---

## Scope

| Case | Action |
|------|--------|
| **Full path** — Odoo Python/XML/JS/data: new field, override, inherited view, OWL patch, wizard, cron, controller, report, security, migration, bug fix, refactor | Run all Steps 0–6 |
| **Brief only** — questions about Odoo symbols ("where is X defined", "does model have field F") | Run Steps 0–2, answer with Brief, no code |
| **Fast path** — label/typo/help text fix, manifest version bump, test-only change inside the module being edited | One-row Brief, skip Steps 1/3/6; Step 5 still applies when a string changed |
| Documentation-only or git-only tasks | Use `odoo-commit`, skip this workflow |

---

## Step 0 — Runtime, version, pack

```bash
python3 <skill_dir>/scripts/odoo_trace.py env
```

- Prints: `version`, `odoo_root`, `conf`, `python`, `dev_db`, addons roots in Odoo load order.
- Exit 2 → `SETUP ERROR:` — ask user for core checkout and conf; offer to write `.claude/odoo.json`.
- Load Odoo reference pack for the major version: `odoo-<major>`.
- Read `references/api-highlights.md` of that pack + only the guide section matching the task.

---

## Step 1 — Trace the chain

Use `odoo_trace` for Python symbols; grep for XML/JS/controllers.
Full command table: see `references/tracing-guide.md`.

**Quick command reference:**

| Question | Command |
|----------|---------|
| Classes defining/extending MODEL | `odoo_trace model MODEL` |
| Does FIELD exist on MODEL | `odoo_trace field MODEL FIELD` |
| METHOD in super() order | `odoo_trace method MODEL METHOD --module MODULE` |
| Transitive depends of MODULE | `odoo_trace depends MODULE` |
| Does xmlid exist | `odoo_trace xmlid module.name` |
| Files that never load | `odoo_trace unlisted MODULE` |

**Reading budget**: max 120 lines/hop, max 3 hops inline; deeper → delegate `odoo-code-tracer`.

---

## Step 2 — Context Brief (no citation, no code)

Write the Brief table before any code:

| Layer | Symbol | Source (file:line) | Base behaviour | Change |
|-------|--------|--------------------|----------------|--------|
| model | `sale.order` | `addons/sale/models/sale_order.py:19` | `_name`, inherits `mail.thread` | inherit |
| method+super | `action_confirm` | `sale_order.py:528` | ... | call super, then X |

**Layers**: model / field / method+super / path / view+xpath / client / controller / security / company / data / migration / i18n / test.

**Source** must be one of:
- `file:line` — that exact line proves the claim
- `NOT FOUND` — helper exited 1 or clean grep over all ROOTS matched nothing
- `UNCERTAIN: <what>` — file not read, runtime-built domain
- `AMBIGUOUS: <modules>` — overrides in modules that do not depend on each other

Any cell that is not `file:line` → no code for that row; add the missing `depends` or ask.
More than 15 rows → split the task; never drop a row to fit.

Detailed rules (Redefined field, Path, Depends, Override order, Xmlids, Magic fields, Xpath anchor, Company, Schema change, sudo, Reuse over invent): see `references/tracing-guide.md`.

---

## Step 3 — Minimal plan

At most 10 bullets: files to touch, files explicitly not touched, what is deferred. YAGNI: no config for a value that never changes, no helper used once.

---

## Step 4 — Implement

- Apply the pack's `Coding Conventions` and `api-highlights.md`.
- Override the narrowest hook (from `odoo_trace method`), call `super()` first, add the smallest delta.
- `_inherit = 'model'` (string); a new model sets `_name` explicitly.
- Every new XML/CSV file → into manifest `data` in correct load order.
- `sudo()` → variable name ending in `_sudo`; never return a `_sudo` recordset from a public method.
- New user-facing strings → through `_()` / `_t()` / `string=` / `help=`.

---

## Step 5 — Definition of done

Read `references/definition-of-done.md` before reporting done. Summary:

- [ ] Throwaway DB `scratch_<module>`: install + tests, N > 0 tests, no `ERROR`/`CRITICAL`.
- [ ] Upgrade test on a copy DB if the Brief has a `migration` row.
- [ ] `odoo_trace unlisted <module>` → all files load.
- [ ] ACL rows for every new model; company rule where it applies; every `sudo()` has a `security` row.
- [ ] i18n regenerated when a string changed.
- [ ] Project linter passes on changed files.
- [ ] Scratch DB dropped. Commit via `odoo-commit`.

---

## Step 6 — Hand off

Run the `odoo-code-review` agent (if installed) with `odoo_version`, `pack_dir`, `roots`, `helper`.
If not installed, walk the Security and Hygiene lists in `references/definition-of-done.md` yourself.
