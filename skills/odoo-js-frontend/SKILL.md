---
id: odoo-js-frontend
name: Odoo JavaScript / OWL Frontend
file: skills/odoo-js-frontend/SKILL.md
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

## Required tool: Chrome DevTools MCP (mandatory gate)

This section replaces the former `rules/js-devtools.md`. It is **blocking**: a frontend task is not done until the runtime check below has actually been performed.

**1. Before writing JS/OWL**

- Identify the entry point: controller, OWL component, widget, or the view XML that hosts it.
- For an OWL component, confirm `useProps()`, `proxy()`/`signals()`, and explicit `this.` usage in the template (OWL 3 conventions apply from Odoo 20; map them onto OWL 1 for Odoo 19).
- For an XML view, identify the action/menu the view is attached to and whether a `groups=` guard is required.

**2. While writing**

- Open the Odoo page through `chrome-devtools-mcp`.
- Console: catch JavaScript errors, OWL render errors, and RPC failures.
- Network: inspect the XML-RPC / JSON-RPC responses of the requests the change depends on.
- Elements / DOM: confirm the OWL component mounted and `groups=` visibility matches expectations.

**3. After the change**

- Reload the Odoo page and perform the real business action the code serves.
- Confirm no new Console error and no new Network failure.
- If something fails, record `file:line`, fix it, then re-check through DevTools.

**Blocking conditions**

- Backend Python tests alone never prove a JS/OWL change is finished — the runtime check is also required.
- No `console.log`, `debugger`, or commented-out code may remain in committed JS.
- An OWL component missing `useProps()` or missing `this.` in its template must be fixed before reporting done.

**Which browser tool.** `chrome-devtools-mcp` is the mandated gate above because it attaches to the real Odoo page (console, network, DOM). The `playwright` MCP server in `.claude/.mcp.json` is a headless alternative for scripted navigation and screenshots; it does not replace the DevTools console/network evidence.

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

- `.claude/agents/odoo-coder.md` — coder must invoke DevTools for JS work
- `.claude/.mcp.json` — Chrome DevTools MCP server configuration
