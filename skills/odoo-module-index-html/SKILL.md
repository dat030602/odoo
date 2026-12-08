---
name: odoo-module-index-html
description: >
  Guide for creating a professional static/description/index.html for any Odoo module.
  Covers the standard section layout (hero banner, feature highlights, demo screenshots,
  syntax showcase, comparison table, how-it-works steps, technical specs, support footer),
  asset organization (banner.png, icon.png, assets/ folder), manifest image declaration,
  and writing conventions (English only, inline CSS, Odoo Bootstrap classes, zero Font Awesome,
  self-contained PNG icons, and pure-CSS badges).
  Use whenever a module needs a new or improved App Store / module info page.
globs: "**/static/description/index.html"
license: MIT
author: Dat Nguyen
version: 1.2.0
---

# Odoo Module `index.html` — Creation Guide

> **Reference implementation**: `index.html` in this skill folder was built for
> `dn_excel_template_report`. Use it as the visual and structural template.

## CRITICAL: Required Local Assets (READ FIRST)

**MUST** run `ls -la` on this skill folder before doing anything.
This skill folder contains ready-made standard assets — **DO NOT create new images or HTML from scratch**:

| File | Purpose | Action |
|------|---------|--------|
| `icon.png` | Module icon 256×256 px | Copy directly to `static/description/` |
| `banner.png` | Banner 1200×300 px | Copy directly to `static/description/` |
| `index.html` | Standard HTML template (layout, font, sections) | **MUST read and follow closely** |
| `assets/` | Reference icon/image folder | Use as PNG icon source |

**Confirm reuse**: before writing any code, list the files above and write `✓ will copy/reuse`.

---

## 4-Step Process

### Step 1 — Scan the skill folder
```bash
ls -la .agents/skills/odoo-module-index-html/
ls -la .agents/skills/odoo-module-index-html/assets/
```
Print the list and confirm which files will be copied.

### Step 2 — Copy assets
```bash
cp .agents/skills/odoo-module-index-html/icon.png   <module>/static/description/icon.png
cp .agents/skills/odoo-module-index-html/banner.png <module>/static/description/banner.png
cp -r .agents/skills/odoo-module-index-html/assets/ <module>/static/description/assets/
```
Take real screenshots of the module and place them in `assets/screenshot*.jpg` (1280–1920 px, JPEG 85–90%).

### Step 3 — Create index.html
Open the reference `index.html` from the skill folder, follow the 8-section structure and CSS rules.
Full CSS/HTML detail: see `references/html-spec.md`.

### Step 4 — Declare manifest & verify
```python
# __manifest__.py
'images': ['static/description/banner.png'],
```
Run the acceptance checklist (see end of this file).

---

## Module Directory Layout

```
<module>/static/description/
├── index.html      ← page you are building
├── banner.png      ← 1200×300 px (copied from skill)
├── icon.png        ← 256×256 px  (copied from skill)
└── assets/
    ├── icon_*.png  ← 64×64 px, transparent PNG
    └── screenshot*.jpg
```

---

## 8 Standard Sections (summary)

```
1. HERO BANNER          Light card: title, subtitle, pills, right panel
2. WORKFLOW OPTIONS     Two-column cards (e.g. No-Code vs Python-Code)
3. DEMO SCREENSHOTS     Full-width images with captions
4. VALUE HIGHLIGHTS     3-column benefit cards (icon + heading + paragraph)
5. SYNTAX / FEATURES    Code blocks or feature detail panels
6. COMPARISON TABLE     Module vs alternatives
7. HOW IT WORKS         Step 1 → Step N cards
8. TECH SPECS           Two-column spec list + author/support footer
```

Only include sections relevant to the module. Full HTML templates per section: see `references/html-spec.md`.

---

## Hard Constraints (summary — full detail in references/html-spec.md)

| ❌ NEVER | ✅ ALWAYS |
|---------|---------|
| `<i class="fa ...">` Font Awesome | PNG icon in `assets/` + Unicode badge |
| `background: linear-gradient(...)` | Explicit `background-color: #hex` |
| `box-shadow`, `gap`, `backdrop-filter` | `border: 1px solid #cbd5e1` + `margin-right` |
| `<script>`, `<style>` blocks | Inline CSS only |
| Vietnamese text in `index.html` | English only |
| White/light-gray text color | Dark palette: `#0f172a`, `#334155` |

---

## Acceptance Checklist

- [ ] `__manifest__.py` has `'images': ['static/description/banner.png']`
- [ ] `banner.png` and `icon.png` exist in `static/description/`
- [ ] All `<img src="assets/...">` files exist on disk
- [ ] At least 1 real screenshot is included
- [ ] All text is in English
- [ ] No `<script>` tags, no `<style>` blocks
- [ ] **0 occurrences** of `<i class="fa `
- [ ] **0 occurrences** of shorthand `background:` (only `background-color:`)
- [ ] **0 occurrences** of `linear-gradient`, `box-shadow`, `gap`, `backdrop-filter`
- [ ] Text uses dark colors (`#0f172a`, `#1e293b`, `#334155`, `#475569`)
