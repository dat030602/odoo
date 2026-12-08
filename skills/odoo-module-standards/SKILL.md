---
name: odoo-module-standards
description: >-
  Standards for custom Odoo modules matching MODULE_PREFIX: reads MODULE_PREFIX,
  AUTHOR, ODOO_VERSION from .agents/.env.local in the current workspace; enforces
  one-model-per-file (py + xml), manifest defaults (license LGPL-3, no website,
  free module by default), complete English summary/description, and correct
  asset metadata. Required during planning for any task that creates or modifies
  a custom module matching MODULE_PREFIX. Ships a ready-to-copy skeleton module
  in templates/dn_template/.
risk: safe
---

# Module Standards Skill

## Configuration Source

All project-level defaults (module prefix, author, Odoo version) are defined in the current workspace at:

```
.agents/.env.local
```

**Before starting any task on a custom module, read `.agents/.env.local` from the current workspace root and use its values.**
If the file is missing or a key is absent (`MODULE_PREFIX`, `AUTHOR`, `ODOO_VERSION`), stop and ask the user or check `odoo/release.py` for `ODOO_VERSION` rather than hardcoding defaults.

| Key             | Purpose                                                 |
|-----------------|---------------------------------------------------------|
| `MODULE_PREFIX` | Required prefix for module directory and technical name |
| `AUTHOR`        | Value of `author` in every manifest                     |
| `ODOO_VERSION`  | Target Odoo series for this workspace                   |

---

**Apply these rules to every Odoo module whose technical name starts with the value of `MODULE_PREFIX`.**

## Module Naming

- New modules must use a technical name beginning with `MODULE_PREFIX` (read from `.env.local`).
- Keep the module name consistent across the directory name, manifest, XML IDs, assets, and JavaScript or Python asset paths.

## Manifest Defaults

Every module whose name begins with `MODULE_PREFIX` must follow these defaults unless the user explicitly requests otherwise:

```python
{
    'author': '<AUTHOR from .env.local>',
    'version': '<ODOO_VERSION from .env.local>.1.0',
    'license': 'LGPL-3',
    # Do not add a website key by default.
    # Free modules do not define price or currency.
}
```

- Set `author` to the value of `AUTHOR` in `.env.local`.
- Set `version` to `<ODOO_VERSION>.1.0` (e.g. `19.0.1.0`) using `ODOO_VERSION` from `.env.local`.
- Do not add a `website` key by default.
- Treat the module as free by default: use a free-compatible license such as `LGPL-3` and omit `price` and `currency`.
- Only add paid-app metadata or a commercial license when the user explicitly asks for a paid module.
- Keep the manifest valid Python and preserve existing dependencies, data files, assets, and installation flags unless the task requires changing them.

## Summary and Description

- Write the manifest `summary` in English and make it describe the module's primary purpose and user value clearly.
- Write the manifest `description` in English and describe the complete feature set, not just the implementation name.
- A complete description should cover, where applicable:
  - The problem solved and the intended Odoo users.
  - The main workflows and user-visible capabilities.
  - Configuration steps and important options.
  - Supported Odoo version and required dependencies.
  - Security, access-control, automation, or integration behavior.
  - Important limitations, file formats, or operational requirements.
- Keep descriptions accurate to the code. Do not claim features that are not implemented.
- If the module has an App Store page at `static/description/index.html`, follow the `odoo-module-index-html` skill: keep all visible copy in English, consistent with the manifest summary and description, with zero Font Awesome dependencies (use standalone PNG assets in `assets/` and pure-CSS Unicode badges to prevent broken glyphs on `apps.odoo.com`), and strict sanitizer compliance (`background-color:` only, no `box-shadow`, no `gap`).

## Documentation and Assets

- Use English for user-facing labels, help text, manifest metadata, README content, and App Store descriptions.
- Keep screenshots and banners in `static/description/` and reference only files that exist in the module.
- Do not introduce customer-specific names, private data, or production identifiers into demo files, screenshots, tests, or documentation.

## File Structure: One Model per File

**Every model (Python class) must live in its own dedicated file. The same applies to its XML counterpart.**

### Python (`models/`)

- One `models.Model` (or `models.TransientModel`, `models.AbstractModel`) per `.py` file.
- File name must match the model's technical name, using underscores (e.g., `stock_move.py` for `stock.move`).
- `models/__init__.py` must import every model file explicitly.

```
models/
    __init__.py          ← imports all model files
    stock_move.py        ← only StockMove class
    stock_valuation_layer.py  ← only StockValuationLayer class
    product_template.py  ← only ProductTemplate class
```

### XML (`views/`)

- One XML file per model, named `<model_name>_views.xml` (e.g., `stock_move_views.xml`).
- Each XML file contains only the views, actions, and menus that belong to that model.
- Do **not** mix views from different models into a single XML file.
- Register every view file in the manifest `data` list.

```
views/
    stock_move_views.xml
    stock_valuation_layer_views.xml
    product_template_views.xml
```

### Enforcement

- When adding a new model: create `models/<model_name>.py` **and** `views/<model_name>_views.xml` as separate files.
- When inheriting an existing Odoo model in a `<MODULE_PREFIX>*` module: still create a dedicated pair of files for that model.
- Never append a new model class to an existing model file.
- Never append views for model A into the XML file of model B.

---

## Template Skeleton

A ready-to-copy module skeleton ships inside this skill:

```
skills/odoo-module-standards/templates/dn_template/
├── __manifest__.py            # author / version / license already follow the defaults above
├── __init__.py
├── models/
│   ├── __init__.py            # imports every model file explicitly
│   └── template_model.py      # one Model class per file
├── security/ir.model.access.csv
└── views/template_views.xml   # list + form views, action, menu
```

Starting a new module:

```bash
cp -r skills/odoo-module-standards/templates/dn_template <addons_path>/<MODULE_PREFIX><name>
```

Then rename the model (`dn.template.model` → the real technical name), update the
`model_id:id` in `security/ir.model.access.csv`, and keep every file name matching
the model technical name (see File Structure below).

Do not copy the skeleton for tasks that only modify an existing module.

---

## Review Checklist (must pass before finishing)

Before finishing work on a `<MODULE_PREFIX>*` module, verify all of the following. **None may be skipped.**

- [ ] The module directory starts with the `MODULE_PREFIX` value from `.agents/.env.local`.
- [ ] The manifest `author` matches the `AUTHOR` value from `.agents/.env.local`.
- [ ] The manifest `version` starts with the `ODOO_VERSION` value from `.agents/.env.local`.
- [ ] No `website` key was added without an explicit request.
- [ ] The module is free and does not define paid-app metadata (unless explicitly requested).
- [ ] `summary` and `description` are complete, accurate, and written in English.
- [ ] Referenced assets exist and the manifest compiles as valid Python.
- [ ] Each model class lives in its own `.py` file under `models/`.
- [ ] Each model has a matching `views/<model_name>_views.xml` file.
- [ ] No `.py` file contains more than one model class.
- [ ] No XML file mixes views from more than one model.
- [ ] All new model files are imported in `models/__init__.py` and listed in the manifest `data`.
- [ ] Manifest data files are ordered by dependency: actions/models must be defined BEFORE views or buttons that reference them.
- [ ] No deprecated fields used in XML domains: `account.account.deprecated` (use `active`), `account.account.company_id` (use `company_ids`), `ir.cron.numbercall`, `res.groups.category_id`.
- [ ] Module MUST be installed/upgraded and tested on the database defined by `DATABASE_TEST` in `.agents/.env.local` to verify zero RPC/ParseError.
