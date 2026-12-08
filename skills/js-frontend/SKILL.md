---
id: js-frontend
name: Odoo JavaScript / OWL Frontend
file: skills/js-frontend/SKILL.md
description: Reference for Odoo frontend development (JavaScript, OWL components, XML views, Chrome DevTools MCP). Use when writing or editing .js, .jsx, .ts, .tsx files or XML view templates in Odoo 19. Covers OWL component structure, RPC calls, console/network error checking via Chrome DevTools MCP, and view action guards.
risk: safe
category: frontend
source: local
plugin: { setup: { type: "none" } }
---

# Odoo JavaScript / OWL Frontend Skill

## When to use

Activate this skill when writing or editing:
- JavaScript / TypeScript files (`.js`, `.jsx`, `.ts`, `.tsx`) in Odoo modules
- XML view templates (`.xml`) with OWL components or actions
- Any frontend change that runs in the Odoo web client

## Required tool: Chrome DevTools MCP

Before reporting any frontend task as done, you **must** open Chrome DevTools via MCP (`chrome-devtools-mcp`) and verify:

1. **Console**: no JavaScript errors, no OWL render errors, no RPC failure logs.
2. **Network**: XML-RPC / JSON-RPC calls return expected responses (200 OK, no 500 errors).
3. **Elements / DOM**: OWL components mount correctly; `groups=` attributes hide/show elements as expected.

## OWL component checklist

- [ ] Props declared with `useProps()`
- [ ] State uses `proxy()` or `signals()` (if reactive)
- [ ] Template expressions use explicit `this.` (e.g. `<t t-esc="this.state.x"/>`)
- [ ] No `console.log` or `debugger` left in committed code
- [ ] Component registered in `registry.category("owls").add(...)` or equivalent

## XML view action guard

For every `<button type="action">` or `<menuitem action="...">` that opens a cross-domain view:
- [ ] Button carries `groups=` matching the target model's access group
- [ ] Menu item's `groups=` is a superset of the linked action's `groups=`

## Related files

- `.claude/rules/js-devtools.md` — automatic DevTools invocation rule
- `.claude/agents/odoo-coder.md` — coder must invoke DevTools for JS work
- `.claude/.mcp.json` — Chrome DevTools MCP server configuration
