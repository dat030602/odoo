---
name: post-task-report
description: >
  Standardizes the final report delivered to the user after completing any task.
  Enforces a concise Vietnamese 6-section structure covering status, changes,
  verified checks, risks, decisions needed, and optional next steps.
---

# Post-Task Report

## Mandatory Language & Style

Every final report to the user **MUST** be written in **Vietnamese**, be concise, and avoid narrating the step-by-step process.

## Required 6-Section Template

Use this exact structure for every final report (omit section 5 only when there is nothing for the user to decide; section 6 is optional):

```markdown
### 1. Kết quả
- Trạng thái: ✅ Xong / ⚠️ Xong một phần / ❌ Chưa làm được
- Tóm tắt 1-2 câu: đã làm được gì.

### 2. Thay đổi
- Liệt kê theo file/model/view: `đường/dẫn/file` — thay đổi gì (1 dòng/mục).

### 3. Đã kiểm chứng
- Những gì đã THỰC SỰ chạy/test và kết quả (lệnh, log, screenshot nếu có).
- Nếu chưa test, ghi rõ: "Chưa test: <lý do>". Không được ngầm hiểu là đã ổn.

### 4. Vấn đề & rủi ro
- Lỗi còn tồn tại, giả định đã tự đặt ra, chỗ không chắc chắn.
- Nếu không có, ghi "Không có".

### 5. Cần bạn quyết định
- Câu hỏi/lựa chọn cụ thể, kèm đề xuất của bạn. Nếu không có, bỏ mục này.

### 6. Bước tiếp theo (tùy chọn)
- Tối đa 3 gạch đầu dòng.
```

## Additional Rules

1. **No full code blocks**: Never paste entire code blocks in the report; only state file paths and describe changes.
2. **Word limit for small tasks**: Do not exceed 200 words if the task is small.
3. **No request echo**: Never repeat the user's original request.
4. **Project terminology**: Use project terminology; do not re-explain concepts the user already knows.

## Compatibility with `odoo-routing`

If `odoo-routing` pipeline metadata (tier, stages, subagents, verdicts) applies, include it concisely inside sections **1. Kết quả** and **3. Đã kiểm chứng** without breaking or adding to the 6-section structure.
