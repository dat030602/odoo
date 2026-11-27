Đã hoàn thành toàn bộ hệ thống tích hợp MISA trên Odoo 19 theo đúng kiến trúc **Decoupled Document Models** (Tách bảng độc lập), tuân thủ tuyệt đối quy chuẩn Odoo 19 và tiêu chuẩn phát triển module `dn_*` (`Author='Dyan'`, `Version='19.0.1.0'`, `License='LGPL-3'`, **One-model-per-file** cho cả `.py` và `_views.xml`).

Cả 3 module đã trải qua đầy đủ quy trình kiểm soát chất lượng (Stage separation): **PLAN $\rightarrow$ EXECUTE $\rightarrow$ REVIEW (APPROVED) $\rightarrow$ TEST (100% PASS, 36/36 tests)**.

---

### TỔNG KẾT HỆ THỐNG 3 MODULE TẠI `/opt/odoo19/19.0-home/`

#### 1. [`dn_misa_connector_base`](file:///opt/odoo19/19.0-home/dn_misa_connector_base) (Hạ tầng, Kết nối & Điều phối chung)
- **Quản lý cấu hình & Xác thực kép (`res.company`, `res.config.settings`)**:
  - Nhánh 1 - **meInvoice**: Cấu hình Base URL, `ClientID`, `ClientSecret`, MST, tài khoản, mật khẩu, `DeviceID`, token cache 14 ngày (`misa_meinvoice_token`, `misa_meinvoice_token_draft`, `misa_meinvoice_token_expiry`), tách biệt hàm lấy token phát hành và token nháp, xử lý 2FA qua OTP.
  - Nhánh 2 - **INBOT**: Xác thực 2 bước (`POST /validateuser` tách `securetoken` $\rightarrow$ `POST /auth/jwttoken` lấy JWT), token cache 23 giờ (`misa_inbot_jwt_token`), cơ chế auto re-auth khi token hết hạn (`TokenExpiredCode`, `InvalidTokenCode`, `INVALIDTOKEN`).
  - Nút Test kết nối meInvoice và Test kết nối INBOT trực tiếp trên Company settings.
- **Cơ cấu tổ chức & Tài nguyên (`misa.organization`)**:
  - Lưu trữ cơ cấu phòng ban/chi nhánh INBOT (`GET /subscribers/code/{taxcode}` $\rightarrow$ `GET /{SubscribersId}/organizations`), phân quyền truy xuất dữ liệu theo chi nhánh.
  - Theo dõi và cảnh báo hạn mức gói dịch vụ từ đối tượng `Other` (`ProductPackCode`, `StartDate`, `ExpiredDate`, `NumberOfInvoice`, `NumberInvUsed`, `NumberInvStill`, `Status`).
- **Ghi log API tập trung (`misa.api.log`)**:
  - Lưu đầy đủ thông tin: endpoint, http_method, request headers & body, response status & body, duration, error code/message.
  - Tự động lọc và che mờ (mask `***`) các dữ liệu nhạy cảm: `password`, `ClientSecret`, `securetoken`, token Authorization Bearer.
- **Hàng đợi xử lý tuần tự & Rate Limit (`misa.queue.job`)**:
  - Khóa tuần tự bản ghi theo ký hiệu hóa đơn (`inv_series`) với row lock `with_for_update(nowait=True)` chống trùng số và race-condition.
  - Kiểm soát giới hạn lô (Batch Limit: max 30 hóa đơn/request, max 400 dòng/hóa đơn) và Rate Limit (10 req/60s).
  - Tự động xếp lịch gọi lại khi gặp HTTP 429 hoặc lỗi `InvoiceDuplicated`, `InvoiceNumberNotCotinuous`.
- **Kiểm thử**: Đạt **13/13 unit tests PASS** ([`test_misa_base.py`](file:///opt/odoo19/19.0-home/dn_misa_connector_base/tests/test_misa_base.py)).

---

#### 2. [`dn_misa_connector_meinvoice`](file:///opt/odoo19/19.0-home/dn_misa_connector_meinvoice) (Phát hành Hóa đơn / Biên lai / PXK đầu ra)
- **Danh mục mẫu & Chứng thư số (`misa.invoice.template`, `misa.certificate`)**:
  - Đồng bộ danh sách mẫu (`GET /invoice/templates`): bóc tách tự động `InvSeries` (Ký tự 1: Loại 1-GTGT, 2-Bán hàng, 5-Vé, 6-PXK; Ký tự 2: C-Có mã CQT, K-Không mã; Ký tự 5: T-Thường, M-Máy tính tiền/POS).
  - Đồng bộ chứng thư số HSM/eSign (`GET /invoice/get-certificates`): kiểm tra hiệu lực trước khi phát hành với `SignType=2`.
- **Model trung tâm Decoupled Document (`misa.einvoice.document`, `misa.einvoice.document.line`, `misa.einvoice.tax.line`)**:
  - Thin Link: liên kết mỏng với `move_id`, `pos_order_id`, `picking_id`, `origin_einvoice_id`. Tuyệt đối không nhồi trường vào core tables của Odoo.
  - Người mua & Ràng buộc: `buyer_tax_code` hoặc `buyer_budget_code` bắt buộc có `buyer_legal_name` và `buyer_address`.
  - Làm tròn từng dòng chi tiết (`cur.round`) trước khi cộng tổng tiền `total_sale_amount_oc`, chiết khấu, VAT và tiền quy đổi VND.
  - **Thay thế & Điều chỉnh theo Phụ lục XVII Thông tư 91 (áp dụng từ 15/12/2026)**: bắt buộc chọn mã lý do `adjust_replace_reason_code` từ 1..14 (mã 13 cho sai sót thường, 14 cho máy tính tiền sai sót); tự động bóc tách ký hiệu gốc thành mẫu số (ký tự đầu) và ký hiệu (chuỗi còn lại).
  - Điều phối 3 luồng ký: HSM (`SignType=2`) & Máy tính tiền (`SignType=5`), USB Token (`SignType=1` qua raw XML $\rightarrow$ local MISA SignedService $\rightarrow$ signed XML), và Xem trước/Nháp (link token 5 phút).
  - Hỗ trợ đầy đủ trường Phiếu xuất kho điện tử (PXK kiêm vận chuyển nội bộ), ngành xe (số khung, số máy, biển số), khách sạn và điện nước.
- **Thin Link trên Odoo models**:
  - `account.move`, `pos.order`, `stock.picking` chỉ giữ `misa_einvoice_id`, `misa_einvoice_ids`, smart button đếm hóa đơn và nút bấm sinh chứng từ MISA tương ứng.
- **Kiểm thử**: Đạt **11/11 unit tests PASS** ([`test_misa_meinvoice.py`](file:///opt/odoo19/19.0-home/dn_misa_connector_meinvoice/tests/test_misa_meinvoice.py)).

---

#### 3. [`dn_misa_connector_meinvoicebot`](file:///opt/odoo19/19.0-home/dn_misa_connector_meinvoicebot) (Đồng bộ Hóa đơn Đầu vào / Đầu ra INBOT)
- **Model trung tâm Decoupled Document (`misa.inbot.document`, `misa.inbot.document.line`, `misa.inbot.related.line`, `misa.inbot.fee.line`)**:
  - Thin Link: `move_id = fields.Many2one('account.move')`.
  - Lưu toàn bộ dữ liệu INBOT: thông tin người bán/mua, mẫu số, ký hiệu, ngày, MCCQT, tiền nguyên tệ & quy đổi, tiền giảm thuế NQ43, danh sách hóa đơn liên quan (`InvoiceRelateds`) và chi phí khác (`Fees`).
  - **Lưu trữ độc lập trường Nghị định 70**: Vận tải, xe cộ, MSDVCQHVNS, hợp đồng, cước phí trên header và lines mà không làm phình bảng `account.move`.
  - **Kiểm tra rủi ro thuế & Chặn tự động (`CheckingResult`, `SellerRiskStatus`)**: Cảnh báo và tự động chặn tạo hóa đơn `account.move` nếu người bán thuộc mã rủi ro `2` (Danh sách đen thuế) hoặc `4` (Ngừng hoạt động tại địa chỉ ĐKKD).
  - **Quy tắc chống ghi đè XML**: Nếu hóa đơn do người dùng tự upload XML (`source_type == '1'`), quá trình đồng bộ định kỳ và tải ZIP không ghi đè file XML gốc của người dùng.
  - **Hàm sinh hóa đơn kế toán (`action_create_account_move`)**: Tự động tìm/tạo Vendor theo MST, tạo các dòng chi phí/thuế/chiết khấu và gắn kết nối mỏng 2 chiều `move.misa_inbot_id = self.id`.
- **Đồng bộ ngược 2 chiều từ Odoo sang INBOT**:
  - Khi `account.move` được vào sổ (`action_post`), tự động gọi API `invoiceaccountingdateV2` đẩy tên kế toán, ngày hạch toán và số chứng từ lên MISA.
  - Khi `account.move` thay đổi trạng thái thanh toán / reconcile (`_compute_payment_state`), tự động gọi API `invoicepayment` đẩy ngày thanh toán, số tiền đã trả, còn nợ và mã trạng thái (2: đủ, 5: một phần, 1: chưa trả) lên MISA.
- **Hàng đợi tải tệp ZIP bất đồng bộ & Wizard đồng bộ**:
  - `misa.inbot.zip.downloader`: Xin key tải qua `POST /download/zip`, thiết lập độ trễ tự động tối thiểu $\ge (10 \times \text{số lượng hóa đơn})$ giây (và $\ge 15$ giây) để máy chủ MISA hoàn tất nén ZIP, cron tự động giải nén Base64 trích xuất XML và PDF lưu vào attachment của document.
  - `misa.inbot.sync.wizard`: Đồng bộ hóa đơn theo khoảng ngày, chọn phòng ban/tổ chức, loại đầu vào/đầu ra, phân trang `take` $\le$ 100.
- **Kiểm thử**: Đạt **12/12 unit tests PASS** ([`test_misa_inbot.py`](file:///opt/odoo19/19.0-home/dn_misa_connector_meinvoicebot/tests/test_misa_inbot.py)).

---

### Danh mục đường dẫn các module đã hoàn thiện:
1. Module Base: [`/opt/odoo19/19.0-home/dn_misa_connector_base/`](file:///opt/odoo19/19.0-home/dn_misa_connector_base/)
2. Module meInvoice: [`/opt/odoo19/19.0-home/dn_misa_connector_meinvoice/`](file:///opt/odoo19/19.0-home/dn_misa_connector_meinvoice/)
3. Module meInvoice Bot: [`/opt/odoo19/19.0-home/dn_misa_connector_meinvoicebot/`](file:///opt/odoo19/19.0-home/dn_misa_connector_meinvoicebot/)