# .agents — AI Agent Configuration

This folder contains the AI agent configuration for the Odoo workspace: agents and skills used by Claude Code (and compatible tools). Conventions that used to sit in a `rules/` directory are now skills, and the always-on conventions are loaded from **`/opt/CLAUDE.md`** (Claude Code project memory — `AGENTS.md` is no longer used here).

> `/opt/odoo19/.agents/` is the upstream copy and is intentionally not kept in sync; it still contains the old `rules/` layout.

## Folder Structure

```
.agents/
├── .env.local              # Local config: MODULE_PREFIX, AUTHOR, ODOO_VERSION (not committed)
├── .gitignore
├── .mcp.json               # MCP server configuration (12 servers: chrome-devtools, filesystem, git,
│                           #   fetch, time, memory, sequential-thinking, sqlite, playwright, postgres,
│                           #   context7, markitdown)
│
├── agents/                 # Subagent definitions (one .md per role)
│   ├── odoo-planner.md     # Read-only analyst — turns requests into verified plans
│   ├── odoo-coder.md       # Implements features from the approved plan
│   ├── odoo-code-review.md # Scores and flags issues in diffs/PRs
│   ├── odoo-code-tracer.md # Traces execution flow end-to-end
│   ├── odoo-tester.md      # Writes and runs tests, verifies acceptance criteria
│   ├── build-error-resolver.md
│   ├── doc-updater.md
│   └── security-reviewer.md
│
└── skills/                         # Knowledge packs, loaded on demand and attached to agents
    ├── odoo-routing/               # Pipeline contract: anti-fabrication, tier Q/T/S/M/L, stage gates
    ├── coding-style/               # Import order, naming conventions (shared)
    ├── security-review/            # Pre-commit security gate + full checklist (shared)
    ├── post-task-report/           # Final report format (Vietnamese, 6 sections) (shared)
    ├── tdd-workflow/               # TDD workflow enforcement (shared)
    ├── odoo-js-frontend/           # OWL/JS + mandatory Chrome DevTools runtime gate
    ├── odoo-module-standards/      # Module prefix, author, version, file structure
    │   └── templates/dn_template/  # Ready-to-copy dn_ module skeleton
    ├── odoo-16.0/                  # Odoo 16 reference guides
    ├── odoo-17.0/                  # Odoo 17 reference guides (models, views, security, …)
    ├── odoo-18.0/                  # Odoo 18 reference guides
    ├── odoo-19.0/                  # Odoo 19 reference guides
    ├── odoo-20.0/                  # Odoo 20 reference guides
    ├── odoo-commit/                # Commit message conventions (Odoo git style)
    ├── odoo-dtg-base/              # DTGBase abstract model utilities reference
    ├── odoo-module-index-html/     # Guide for static/description/index.html
    ├── odoo-test/                  # Unit test runner, XML-RPC scenarios, multi-user test patterns
    └── odoo-workflow/              # Pre-code gate: trace source before planning
```

Naming convention: everything Odoo-specific carries the `odoo-` prefix; skills that apply to any
project (`coding-style`, `security-review`, `tdd-workflow`, `post-task-report`) and the generic
agents (`security-reviewer`, `build-error-resolver`, `doc-updater`) stay unprefixed.

## Rule → Skill Mapping

| Former rule | Now |
|-------------|-----|
| `rules/subagent-routing.md`, `rules/odoo-bootstrap.md` | `skills/odoo-routing/SKILL.md` |
| `rules/coding-style.md` | `skills/coding-style/SKILL.md` |
| `rules/security.md` | `skills/security-review/SKILL.md` (Odoo Pre-Commit Security Gate) |
| `rules/js-devtools.md` | `skills/odoo-js-frontend/SKILL.md` (Chrome DevTools gate) |
| `rules/post-task-report.md` | `skills/post-task-report/SKILL.md` |

Every skill is attached to the agents that need it through the `skills:` list in each `agents/<agent>.md` frontmatter.

## Workflow

Every task goes through **4 mandatory stages** (defined in `skills/odoo-routing/SKILL.md`):

```
PLAN  →  EXECUTE  →  REVIEW  →  TEST
```

Each stage is a separate subagent invocation. REVIEW must return `APPROVED` and TEST must return `PASS` before a task is considered done.

## Local Configuration

Project defaults live in `.env.local` (excluded from git — copy from the table below):

| Key             | Description                                      | Default |
|-----------------|--------------------------------------------------|---------|
| `MODULE_PREFIX` | Required prefix for all custom module names      | `dn_`   |
| `AUTHOR`        | Value of `author` in every module manifest       | `Dyan`  |
| `ODOO_VERSION`  | Target Odoo series for this workspace            | `19.0`  |

Create your own `.env.local`:

```bash
cp /dev/stdin .agents/.env.local <<'EOF'
MODULE_PREFIX=dn_
AUTHOR=Dyan
ODOO_VERSION=19.0
EOF
```

## MCP Servers

`.mcp.json` registers 12 servers. Only Chrome DevTools is pre-approved in `settings.json`; the rest ask for permission on first use.

| Server | Runtime | Notes |
|--------|---------|-------|
| `chrome-devtools` | npx | Frontend runtime gate (console/network/DOM) |
| `filesystem` | npx | Scoped to `/opt/odoo19` and `/opt/.claude` |
| `git` | pipx | Confined to the `/opt/odoo19` repository |
| `fetch`, `time` | pipx | Web fetch and timezone conversion |
| `sqlite` | pipx | `/opt/odoo19/dev.sqlite` |
| `memory`, `sequential-thinking` | npx | Persistent notes and structured reasoning |
| `playwright` | npx | Headless browser automation |
| `postgres` | npx | Needs `ODOO_DB_URL`, e.g. `postgresql://odoo:odoo@localhost:5432/odoo19_test` |
| `context7` | npx | Up-to-date library docs, no API key |
| `markitdown` | pipx | Converts PDF/DOCX/XLSX to Markdown |

## Key Rules

### Module file structure
Each model is **one file** — both Python and XML:
- `models/<model_name>.py` — one `Model` class only
- `views/<model_name>_views.xml` — views for that model only

Start a new module by copying `skills/odoo-module-standards/templates/dn_template/`.

### Security groups
Agents must **never create a new `res.groups` record** unless explicitly requested. Using existing groups (`stock.group_stock_user`, `account.group_account_user`, etc.) in `groups=` attributes or ACL rows is always allowed.

### UI access guards
Every button or menu that opens a cross-domain view (e.g. warehouse → Journal Entry) **must** carry a `groups=` attribute matching the target model's access group. Missing guards cause the `window action not found` error at runtime.

### Multi-user testing
Tests must cover **at least two user roles**: the primary operational user (e.g. warehouse) and a user without cross-domain access (e.g. no accounting group). Tests that only run as admin are incomplete.

## Adding or Updating Content

| What you want to change | File to edit |
|-------------------------|--------------|
| Project defaults (prefix, author, version) | `.env.local` |
| Agent behaviour / hard rules | `agents/<agent>.md` |
| Conventions shared by all tasks | `/opt/CLAUDE.md` and the relevant skill |
| Odoo API reference for a version | `skills/odoo-<version>/references/` |
| Test runner instructions | `skills/odoo-test/SKILL.md` |
| Code review criteria | `agents/odoo-code-review.md` |
| MCP servers | `.mcp.json` |
