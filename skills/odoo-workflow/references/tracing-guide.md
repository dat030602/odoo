# Tracing Guide — Odoo Workflow

Detailed instructions for tracing Odoo symbols, grep patterns, and edge-case rules
used in Steps 1 and 2 of the `odoo-workflow` skill.

---

## Tool: odoo_trace

Script at `scripts/odoo_trace.py` (stdlib Python 3.8+, read-only). Always call with the full path:

```bash
python3 <skill_dir>/scripts/odoo_trace.py <command>
```

Shorthand `odoo_trace` = `python3 <skill_dir>/scripts/odoo_trace.py`.

### Full Command Table

| Question | Command |
|----------|---------|
| Classes defining / extending MODEL, its mixins, type, `_auto`, `_log_access` | `odoo_trace model MODEL` |
| Does FIELD exist on MODEL (own, parent, `_inherits`, magic); every definition, comodel; dotted path checked hop by hop | `odoo_trace field MODEL FIELD[.FIELD...]` |
| Every definition of METHOD in `super()` order (#1 runs first), `super()` calls, hooks, AMBIGUOUS pairs | `odoo_trace method MODEL METHOD --module MODULE` |
| Transitive `depends` of MODULE in load order | `odoo_trace depends MODULE` |
| Does an xmlid exist (XML record, CSV row, or generated at install) | `odoo_trace xmlid module.name` |
| Files of MODULE that never load | `odoo_trace unlisted MODULE` |

**VERDICT** is the last line. Exit 0 = found, 1 = NOT FOUND, 2 = setup error. Only exit 1 supports a NOT FOUND cell.

Lists on hub models (`sale.order`, `mail.thread`) are capped; use `--all` to print everything.

---

## Grep Patterns for XML/JS/Controllers

`ROOTS` = `$(odoo_trace roots)` written out in full (do not use a shell variable — it won't split correctly in zsh).

```bash
# V1. Views on MODEL
grep -rlE --include='*.xml' '<field name="model">MODEL</field>' ROOTS

# V2. Every view and QWeb template inheriting VIEW
grep -rnE -A1 --include='*.xml' "name=['\"]inherit_id['\"]|inherit_id=['\"]" ROOTS \
  | grep -E ":[0-9]+:.*(ref|inherit_id)=['\"]([A-Z_]+\.)?VIEW['\"]|-[0-9]+-\s*ref=['\"]([A-Z_]+\.)?VIEW['\"]"

# V3. ANCHOR nodes inside one view record
grep -nE 'id="VIEW"|</record>' VIEW_FILE
awk -v a=A -v b=B 'NR>=a && NR<=b && /name="ANCHOR"/ {print FILENAME":"NR": "$0}' VIEW_FILE

# W1. OWL / QWeb client template: definition and every t-inherit
grep -rnE --include='*.xml' "t-name=['\"]TEMPLATE['\"]|t-inherit=['\"]TEMPLATE['\"]" ROOTS

# W2. JS class or component: definition and every patch
grep -rnE --include='*.js' "^export (default )?(class|function|const) NAME[^A-Za-z0-9_]|patch\(\s*NAME[^A-Za-z0-9_]" ROOTS

# C1. Route definition and subclasses of its controller
grep -rnE --include='*.py' "@(http\.)?route\(.*['\"]URL['\"]|^\s*(route=)?\[?\s*['\"]URL['\"]" ROOTS
grep -rnE --include='*.py' "^class \w+\(([^)]*[ ,])?([A-Za-z_.]+\.)?CLASS[,)]|import.*[ ,]CLASS as " ROOTS

# S1. ACL rows and record rules on MODEL
grep -rn --include='ir.model.access.csv' "model_MODEL_UNDERSCORED," ROOTS
grep -rlE --include='*.xml' "model_MODEL_UNDERSCORED['\"]" ROOTS | grep security

# U1. Every use of NAME before renaming, removing, or changing its signature
grep -rnwE --include='*.py' --include='*.xml' --include='*.js' \
           --include='*.csv' --include='*.scss' "NAME" ROOTS

# T1. Tests to mirror
ls BASE_MODULE/tests/
grep -rnE "def test_.*METHOD" MODULE/tests
```

**Grep notes**:
- A grep that warns `No such file or directory` or exits 2 is a broken command, not a NOT FOUND.
- A grep run when `odoo_trace env` exits 2 (empty ROOTS) only searches the cwd.
- A root path with a space → grep each root separately, quoted.

**Reading budget**: max 120 lines/hop, max 3 hops inline. Deeper or cross-module flows → delegate `odoo-code-tracer` with `odoo_version`, `pack_dir`, `roots`, `helper`.

---

## Context Brief — Detailed Rules

### Redefined field
`odoo_trace field` lists every definition in load order; cite each one whose attributes the change relies on. Attributes not repeated keep their earlier value (`selection_add` extends the list), unless the newer class does not subclass the earlier one — then the earlier attributes are dropped and the helper prints `final class`.

### Path (`related=`, `@api.depends`, `depends=`, `domain=`, `domain_force`)
Call `odoo_trace field` for each hop in the dotted path; one citation per hop. A missing hop, or a non-relational hop before the end, is NOT FOUND at that hop.

### Depends
A symbol defined only in a module outside `odoo_trace depends MODULE` is not guaranteed to be installed, even if it exists in the current database. Add the dependency or drop the row.

### Override order
Take it from `odoo_trace method ... --module MODULE`, never from memory or grep order. The class loaded last runs first, and its `super()` reaches the earlier ones. Declare `depends` on every module whose override the change relies on. Pairs marked AMBIGUOUS stay AMBIGUOUS.

### Xmlids
`odoo_trace xmlid` decides: a record in an XML or CSV file the manifest loads, or GENERATED at install (`model_*`, `field_*__*`, `selection__*`, `base.module_*`, `account.<company_id>_<name>` from a chart template). A record only in a file the manifest never loads is NOT FOUND (UNKNOWN when an init hook may load it). Never invent an xmlid and never report a generated one as missing. A missing group in a view's `groups=` does not stop the install: Odoo only logs a WARNING, and the node is hidden.

### Magic fields
Never assume them; `odoo_trace field` decides. `create_uid`, `create_date`, `write_uid`, `write_date` exist only when `_log_access` is true; it defaults to `_auto`, so report and SQL-view models (`_auto = False`) do not have them.

### Xpath anchor
The anchor must be in the base view or in an inheriting view of a module in `depends`; otherwise UNCERTAIN. A locator matches the first node, so state how many nodes carry that name in the combined views (V2 + V3).

### Company
If MODEL or a comodel has `company_id`, cite it and whether the model sets `_check_company_auto`. New relational fields to company-bound comodels get `check_company=True`. A new model with `company_id` gets a record rule: `[('company_id', 'in', company_ids)]`, or `[('company_id', 'in', company_ids + [False])]` when the company is optional.

### Schema change
Renaming, removing, or retyping a stored field; changing or removing selection keys; adding `required`; adding a stored compute to a populated table; or renaming a model — all require a `migration` row: the new manifest version and a `migrations/<version>/pre-*.py` / `post-*.py` script (`def migrate(cr, version)`). The script runs only when its version is above the installed one and not above the manifest's. A stored field renamed without a migration script loses its column and data on `-u`, silently. Skip only when the user confirms the module was never installed on a database that matters.

### sudo
Every new `sudo()` or `with_user(SUPERUSER_ID)` gets a `security` row: which ACL or record rule it bypasses (S1) and the check made before it (`check_access` / `has_access` on 18+, an access token, or a group check). No row → no sudo.

### Reuse over invent
Before adding a field, helper, or compute, look for an existing one. `clean code` / `stick to base` means follow the base implementation's pattern with the minimal delta, never rewriting what `super()` already does. `optimize` about speed means: measure first (query count or timing on a named case), change, measure again.
