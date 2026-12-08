# 📚 Claude Knowledge Base — Antigravity (Odoo 19)

`.claude/` là mirror tiện dụng của knowledge base nguồn `.agents/` cho Claude Code trong dự án Odoo 19.

## Quy tắc sử dụng — index trước, chỉ tải phần cần

Không đọc toàn bộ thư mục hoặc toàn bộ nội dung knowledge base.

1. Tra `.agents/skills/index.json` theo từ khóa task; đọc mô tả đầy đủ, kiểm tra `risk`, rồi chỉ mở skill được chọn và references cần thiết. Với `risk` khác `safe`, báo người dùng và chờ phê duyệt.
2. Tra `.agents/rules/index.json` và chỉ đọc các rule áp dụng. Rule `always_on` liên quan vẫn bắt buộc.
3. Tra `.agents/agents/index.json` và chỉ mở subagent cần cho checklist của planner.
4. Nếu index hay entry không tồn tại/không khớp, xác minh và báo rõ; không đoán, không quét hàng loạt thay thế.
5. Không in toàn bộ index hoặc danh sách file không liên quan.

## Odoo và frontend

- Trước khi viết/sửa/review/debug Odoo, đọc `.claude/.env.local` để lấy `ODOO_VERSION`; tra index rồi chỉ đọc skill version tương ứng, `references/api-highlights.md` và reference cụ thể của task.
- Trước yêu cầu đổi file, gọi planner trước và làm đúng pipeline planner chỉ định.
- Không bịa model/trường/hàm/XML ID; xác minh trong source. Không tạo `res.groups` mới trừ khi được yêu cầu rõ. Mỗi model = một file Python và một file XML views.
- Báo cáo cuối tuân theo `.agents/skills/post-task-report/SKILL.md`.
- Với JavaScript/OWL, tra index để nạp đúng rule `js-devtools` và skill `js-frontend`; kiểm tra runtime bằng Chrome DevTools theo rule.
- `.env.local` chứa thông tin nội bộ; không commit secrets hoặc credentials.

Nguồn chi tiết: `.agents/`. Hãy dùng index tương ứng để tìm đúng file thay vì duyệt toàn bộ thư mục.
