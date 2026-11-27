# HTML Specification — Odoo Module index.html

Detailed CSS rules, per-section HTML templates, and Odoo sanitizer explanations.
Read this file when `odoo-module-index-html/SKILL.md` directs you here for a specific section.

---

## Odoo Store Sanitizer — Properties That Get Stripped

When Odoo renders `index.html` on the App Store, `odoo.tools.mail.html_sanitize` strips:

| Stripped | Consequence | Replacement |
|----------|------------|-------------|
| `background: linear-gradient(...)` or `url(...)` | Background disappears; white text becomes invisible | `background-color: #hex` |
| `box-shadow` | Cards lose shadow separation | `border: 1px solid #cbd5e1` |
| `gap` (flexbox) | Flex items collapse together | `margin-right` / `margin-bottom` on children |
| `backdrop-filter` | Filter has no effect | Do not use |

---

## Font Awesome Trap

> [!CAUTION]
> **NEVER use `<i class="fa fa-*">` in `index.html`!**
> `apps.odoo.com` does NOT load Font Awesome 4. The browser will display system emojis, random characters, or empty squares.

**Full replacements:**
- **Card/feature icon**: 64×64 or 48×48 PNG in `assets/`
- **Checkmark**: `<span style="display:inline-flex; align-items:center; justify-content:center; width:22px; height:22px; border-radius:50%; background-color:#dcfce7; color:#15803d; font-size:13px; font-weight:bold;">&#x2713;</span>`
- **Crossmark**: `<span style="display:inline-flex; align-items:center; justify-content:center; width:22px; height:22px; border-radius:50%; background-color:#fee2e2; color:#b91c1c; font-size:12px; font-weight:bold;">&#x2715;</span>`
- **Dot badge**: `<span style="display:inline-block; width:8px; height:8px; border-radius:50%; background-color:#017e84; margin-right:6px;"></span>`

---

## Writing Rules

| Rule | Detail |
|------|--------|
| **Language** | English only — no other languages inside `index.html` |
| **Styling** | Inline CSS only — no `<style>` tags, no external CSS |
| **Framework** | Bootstrap 4 — use `col-12`, `col-lg-6`, `row`, `mb-5` |
| **Icons** | Zero Font Awesome. PNG in `assets/` + pure-CSS Unicode badges |
| **Images** | `alt` text, `width:100%`, `height:auto` for screenshots; explicit w/h for icons |
| **No JS** | No `<script>` — backend strips them all |
| **Colors** | Odoo teal: `#017e84` (primary), `#0f172a` (dark text), `#334155` (body), `#f8fafc` (card bg) |

---

## Section 1 — Hero Banner

```html
<section class="oe_container" style="font-family:'Montserrat','Segoe UI',Roboto,sans-serif;">
    <div class="row align-items-center" style="background-color:#f8fafc; border:1px solid #cbd5e1;
         border-radius:20px; padding:48px 36px; margin:0 0 32px 0;">

        <!-- Left: title + description + pills -->
        <div class="col-12 col-lg-8" style="padding-right:24px;">
            <!-- Badge -->
            <div style="display:inline-flex; align-items:center;
                 background-color:#f0fdfa; border:1px solid #017e84;
                 border-radius:9999px; padding:6px 16px; margin-bottom:20px;">
                <span style="display:inline-block; width:8px; height:8px; border-radius:50%; background-color:#017e84; margin-right:8px;"></span>
                <span style="color:#017e84; font-size:12px; font-weight:700; letter-spacing:0.8px; text-transform:uppercase;">
                    Odoo 19 Ready &bull; Community &amp; Enterprise
                </span>
            </div>

            <h1 style="color:#0f172a; font-size:34px; font-weight:800; line-height:1.25; margin:0 0 16px;">
                Module Name
                <span style="display:block; font-size:20px; font-weight:400; color:#334155; margin-top:6px;">
                    One-line subtitle
                </span>
            </h1>

            <p style="color:#334155; font-size:16px; line-height:1.65; margin:0 0 24px;">
                Short description of what the module does.
            </p>

            <!-- Feature pills -->
            <div style="margin-bottom:12px;">
                <span style="display:inline-block; background-color:#ffffff; border:1px solid #cbd5e1;
                      color:#1e293b; padding:6px 14px; border-radius:8px; font-size:12px; font-weight:600;
                      margin-right:8px; margin-bottom:8px;">
                    <span style="display:inline-block; width:8px; height:8px; border-radius:50%; background-color:#017e84; margin-right:6px;"></span>Feature A
                </span>
            </div>
        </div>

        <!-- Right: summary panel with module icon -->
        <div class="col-12 col-lg-4 text-center mt-4 mt-lg-0">
            <div style="background-color:#ffffff; border:1px solid #cbd5e1; border-radius:16px; padding:24px;">
                <img src="icon.png" alt="Module Icon" style="width:80px; height:80px; display:inline-block; margin-bottom:16px; border-radius:16px; border:1px solid #cbd5e1;">
                <h4 style="color:#0f172a; font-size:18px; font-weight:700; margin-bottom:8px;">Key Concept</h4>
                <p style="color:#334155; font-size:13px; line-height:1.5; margin:0 0 16px;">
                    Brief supporting text.
                </p>
            </div>
        </div>
    </div>
</section>
```

---

## Section 3 — Demo Screenshots

```html
<section class="oe_container mb-5" style="font-family:'Montserrat','Segoe UI',Roboto,sans-serif;">
    <div class="row align-items-center g-4">
        <div class="col-12 col-lg-7">
            <img src="assets/screenshot1.jpg"
                 alt="Description of what is shown"
                 style="display:block;width:100%;height:auto;
                        border:1px solid #cbd5e1;border-radius:12px;">
        </div>
        <div class="col-12 col-lg-5">
            <h2 style="color:#0f172a;font-size:26px;font-weight:800;margin:0 0 12px;">
                What this screenshot shows
            </h2>
            <p style="color:#475569;font-size:15px;line-height:1.7;margin:0;">
                Explain what the user is seeing and why it matters.
            </p>
        </div>
    </div>
</section>
```

---

## Section 4 — Value Highlight Cards (3-column)

```html
<section class="oe_container mb-5" style="font-family:'Montserrat','Segoe UI',Roboto,sans-serif;">
    <div class="row g-4">
        <div class="col-12 col-md-4">
            <div style="background-color:#ffffff;border:1px solid #e2e8f0;border-radius:16px;
                 padding:28px 24px;height:100%;">
                <div style="width:52px;height:52px;background-color:#ecfdf5;border-radius:12px;
                     display:flex;align-items:center;justify-content:center;margin-bottom:20px;">
                    <img src="assets/feature_benefit1.png" alt="Benefit" style="width:28px;height:28px;">
                </div>
                <h3 style="color:#1e293b;font-size:18px;font-weight:700;margin-bottom:12px;">
                    Benefit Title
                </h3>
                <p style="color:#334155;font-size:14px;line-height:1.6;margin:0;">
                    Two to three sentences explaining this benefit clearly.
                </p>
            </div>
        </div>
        <!-- repeat col-12 col-md-4 blocks -->
    </div>
</section>
```

---

## Asset Guidelines

| Asset | Size | Notes |
|-------|------|-------|
| `banner.png` | 1200 × 300 px | Wide landscape; App Store thumbnail |
| `icon.png` | 256 × 256 px | Square; transparent background preferred |
| `assets/icon_*.png` | 64×64 or 48×48 px | Transparent PNG; replaces Font Awesome |
| `assets/*.jpg` | 1280–1920 px wide | JPEG 85–90%; keep under 300 KB each |
