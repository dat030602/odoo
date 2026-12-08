---
trigger: file_match
description: Tu dong kich hoat Chrome DevTools MCP khi viet/sua JavaScript, TypeScript, OWL template hoac XML view trong Odoo 19.
match:
  - "\\.(js|jsx|ts|tsx)$"
  - "\\.xml$"
---

# JavaScript / Frontend DevTools Rule (luon ap dung khi code frontend)

## Muc tieu

Khi viet hoac sua ma JavaScript/TypeScript/OWL trong du an Odoo 19, Claude phai tu dong mo Chrome DevTools qua MCP de kiem tra loi runtime truoc khi coi nhu task xong.

## Quy trinh bat buoc

### 1. Truoc khi viet code JS/OWL

- Xac dinh entry point: controller, OWL component, widget, hoac view XML tuong ung.
- Neu la OWL component, kiem tra useProps(), proxy(), signals(), template dung this. (quy uoc Odoo 20/OWL 3, nhung ap dung tu dy tuong tu cho Odoo 19 OWL 1).
- Neu la XML view, xac dinh action/menu ma view duoc gan vao, xem co groups= guard hay khong.

### 2. Trong luc viet code

- Su dung Chrome DevTools MCP (chrome-devtools-mcp@latest) de:
  - Mo trinh duyet tai trang Odoo tuong ung.
  - Xem Console — bat loi JavaScript, loi OWL render, loi RPC.
  - Xem Network — kiem tra response cua cac lenh XML-RPC / JSON-RPC goi di kem.
  - Xem Elements / DOM — kiem tra OWL component da mount dung chua, thuoc tinh groups= da an/hien nhu mong doi.

### 3. Sau khi sua xong

- Reload trang Odoo, thuc thien thao tac business ma code JS/OWL phuc vu.
- Xac nhan khong co loi moi trong Console va Network.
- Neu co loi, ghi lai file:line va chinh sua, sau do kiem tra lai qua DevTools.

## Cach goi MCP

mcp__chrome-devtools.<tool>(...)

Vi du: mo tab, lay console logs, chu ping screenshot, kiem tra network response.

## Canh bao (blocking neu vi pham)

- Khong duoc coi task JS xong chi bang viec chay test backend (Python) — phai kiem tra ca runtime frontend qua DevTools.
- Khong duoc de console.log, debugger, hoac commented-out code trong file JS commit cuoi cung.
- OWL component thieu useProps() hoac thieu this. trong template la loi phai sua truoc khi bao xong.

## Liet quan

- .claude/skills/odoo-19.0/references/odoo-19-owl-guide.md (neu co)
- .claude/agents/build-error-resolver.md — khi build/type loi
- .claude/agents/odoo-code-tracer.md — khi can trace luong thuc thi JS -> Python
