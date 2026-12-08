# Odoo 19 — Antigravity Agent Conventions

Knowledge base source of truth: `.agents/`; `.claude/` is a convenience mirror.

## Index-first loading (mandatory)

- Do not read every skill, rule, or subagent definition. Discover skills via `.agents/skills/index.json` (legacy fallback: `.agents/skills_index.json`), rules via `.agents/rules/index.json`, and subagents via `.agents/agents/index.json`.
- Search by task keywords, read matching descriptions and risk metadata, then load only selected files and task-relevant references. If an index entry is missing or unresolved, verify and report it; do not guess or bulk-scan.
- Always-on rules still apply; load the relevant ones, not unrelated rules. Do not print entire indexes or unrelated file lists.

## Khi bắt đầu tác vụ code Odoo

1. Đọc rule áp dụng qua index, gồm `odoo-bootstrap` và `subagent-routing`.
2. Xác nhận `ODOO_VERSION` từ `.claude/.env.local`.
3. Tra skill version tương ứng trong index; chỉ đọc `SKILL.md`, `references/api-highlights.md` và reference phù hợp task.
4. Gọi planner trước khi sửa file; chỉ gọi các subagent/stage mà planner chỉ định.
5. Báo cáo theo `.agents/skills/post-task-report/SKILL.md`.

## Khi code JavaScript / OWL / frontend

- Nạp rule `js-devtools` và skill `js-frontend` qua index khi liên quan; bắt buộc kiểm tra runtime qua Chrome DevTools.
- Chỉ đọc/gọi các subagent cần cho task.

## Quy tắc then chốt

- Không bịa model / field / method / XML id — xác minh trong `odoo/`, `addons/` hoặc custom addons.
- Không tạo `res.groups` mới trừ khi người dùng yêu cầu rõ ràng.
- Một model = một file Python + một file XML views.
- Không trộn quy ước giữa các phiên bản Odoo.
