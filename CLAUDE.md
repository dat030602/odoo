# CLAUDE.md — Odoo 19 workspace conventions

Knowledge base của workspace nằm ở `/opt/.claude/` (`agents/`, `skills/`, `.env.local`, `.mcp.json`); bản upstream ở `/opt/odoo19/.agents/`. **Không còn thư mục `rules/`** — mọi rule cũ đã thành skill và được gắn vào subagent qua frontmatter `skills:` trong `agents/*.md`.

## Không được bịa (bắt buộc)

- Không bịa model, field, method, đích view/xpath, CLI flag, đường dẫn file, tên agent/skill, kết quả tool, kết quả test hay output lệnh.
- Chỉ được khẳng định điều đã xác minh trong session (đọc source, chạy lệnh, nhận response). Nếu chưa, nói rõ "chưa xác minh" rồi xác minh hoặc hỏi lại.
- Không mô tả một lần chạy subagent/test/tool không thực sự xảy ra.

## Index-first (bắt buộc)

- Không đọc toàn bộ skill/agent. Tra skill qua `.claude/skills/index.json` (fallback `.claude/skills_index.json`), subagent qua `.claude/agents/index.json`.
- Tìm theo từ khóa task, đọc mô tả đầy đủ và `risk`, rồi chỉ mở file được chọn cùng reference liên quan. Index thiếu/sai thì báo và xác minh, không đoán, không quét hàng loạt.
- Không in toàn bộ index hay danh sách file không liên quan.

## Bắt đầu tác vụ code Odoo

1. Đọc `.claude/.env.local` lấy `ODOO_VERSION`.
2. Tra skill `odoo-<ODOO_VERSION>`; chỉ đọc `SKILL.md`, `references/api-highlights.md` và một reference phù hợp task. Mở đầu câu trả lời bằng `Skill: odoo-<ODOO_VERSION> (read: <files>)`.
3. Gọi subagent `odoo-planner` trước khi sửa file; chỉ chạy các stage mà planner chỉ định. Contract đầy đủ (anti-fabrication, tier Q/T/S/M/L, stage gates) ở `skills/odoo-routing/SKILL.md`.
4. Báo cáo cuối theo `skills/post-task-report/SKILL.md` (tiếng Việt, 6 phần).

## Khi code JavaScript / OWL / frontend

- Nạp `skills/odoo-js-frontend/SKILL.md` — chứa gate Chrome DevTools bắt buộc (trước/trong/sau khi sửa, điều kiện blocking).
- Kiểm tra runtime qua `chrome-devtools-mcp` khai báo trong `.claude/.mcp.json`; test backend một mình không đủ để coi task JS là xong.

## Quy ước đặt tên

- Mọi thứ đặc thù Odoo mang tiền tố `odoo-`: `odoo-planner`, `odoo-coder`, `odoo-tester`, `odoo-module-standards`, `odoo-js-frontend`, …
- Skill/agent dùng chung cho mọi dự án giữ tên trơn: `coding-style`, `security-review`, `tdd-workflow`, `post-task-report`, `security-reviewer`, `build-error-resolver`, `doc-updater`.

## Rule cũ → skill (tra khi cần)

| Trước đây | Nay |
|-----------|-----|
| `rules/subagent-routing.md`, `rules/odoo-bootstrap.md` | `skills/odoo-routing/SKILL.md` |
| `rules/coding-style.md` | `skills/coding-style/SKILL.md` |
| `rules/security.md` | `skills/security-review/SKILL.md` (mục Odoo Pre-Commit Security Gate) |
| `rules/js-devtools.md` | `skills/odoo-js-frontend/SKILL.md` (gate Chrome DevTools) |
| `rules/post-task-report.md` | `skills/post-task-report/SKILL.md` |

## Quy tắc then chốt

- Không bịa model / field / method / XML id — xác minh trong `odoo/`, `addons/` hoặc custom addons.
- Không tạo `res.groups` mới trừ khi người dùng yêu cầu rõ ràng.
- Một model = một file Python + một file XML views.
- Không trộn quy ước giữa các phiên bản Odoo (`<tree>` vs `<list>`, `attrs=` vs biểu thức trực tiếp, `ir.model.access` vs `ir.access`, …).
- `.env.local` là dữ liệu nội bộ: không commit secret/credential.

## Cấu trúc module mới

Skeleton chuẩn: `skills/odoo-module-standards/templates/dn_template/` (xem `skills/odoo-module-standards/SKILL.md`).
