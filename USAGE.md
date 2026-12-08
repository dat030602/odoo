# 📚 Claude Knowledge Base — Antigravity (Odoo 19)

`.claude/` là knowledge base đang dùng trong workspace; quy ước always-on nằm ở `/opt/CLAUDE.md` (Claude Code nạp file này), không còn `AGENTS.md` hay `rules/`.

## Quy tắc sử dụng — index trước, chỉ tải phần cần

Không đọc toàn bộ thư mục hoặc toàn bộ nội dung knowledge base.

1. Tra `.claude/skills/index.json` theo từ khóa task; đọc mô tả đầy đủ, kiểm tra `risk`, rồi chỉ mở skill được chọn và references cần thiết. Với `risk` khác `safe`, báo người dùng và chờ phê duyệt.
2. Không còn thư mục `rules/`. Các quy ước trước đây nay là skill: `odoo-routing` (anti-fabrication, tier, pipeline), `coding-style`, `security-review`, `odoo-js-frontend`, `post-task-report`.
3. Tra `.claude/agents/index.json` và chỉ mở subagent cần cho checklist của planner; mỗi agent đã khai báo `skills:` trong frontmatter.
4. Nếu index hay entry không tồn tại/không khớp, xác minh và báo rõ; không đoán, không quét hàng loạt thay thế.
5. Không in toàn bộ index hoặc danh sách file không liên quan.

## Odoo và frontend

- Trước khi viết/sửa/review/debug Odoo, đọc `.claude/.env.local` để lấy `ODOO_VERSION`; tra index rồi chỉ đọc skill version tương ứng, `references/api-highlights.md` và reference cụ thể của task.
- Trước yêu cầu đổi file, gọi planner trước và làm đúng pipeline planner chỉ định.
- Không bịa model/trường/hàm/XML ID; xác minh trong source. Không tạo `res.groups` mới trừ khi được yêu cầu rõ. Mỗi model = một file Python và một file XML views.
- Báo cáo cuối tuân theo `.claude/skills/post-task-report/SKILL.md`.
- Với JavaScript/OWL, nạp skill `odoo-js-frontend` — gate Chrome DevTools bắt buộc đã nằm trong skill này.
- Skeleton module `dn_` mới: copy từ `.claude/skills/odoo-module-standards/templates/dn_template/`.
- MCP: `.mcp.json` khai báo 12 server; chỉ `chrome-devtools` được pre-approve, các server còn lại hỏi quyền ở lần dùng đầu.
- `.env.local` chứa thông tin nội bộ; không commit secrets hoặc credentials.

Nguồn chi tiết: `.claude/` (và `CLAUDE.md` ở workspace root). Hãy dùng index tương ứng để tìm đúng file thay vì duyệt toàn bộ thư mục.
