# Tài liệu Mô tả Webservice Hóa đơn điện tử Viettel API

**Hà Nội, 01/2019**

---

## Mục lục

1. [Thuật ngữ và viết tắt](#1-thuật-ngữ-và-viết-tắt)
2. [Mục đích và phạm vi](#2-mục-đích-và-phạm-vi)
3. [Mô hình kết nối](#3-mô-hình-kết-nối)
4. [Một số luồng cơ bản](#4-một-số-luồng-cơ-bản)
5. [Các tiêu chuẩn](#5-các-tiêu-chuẩn)
6. [Đặc tả chi tiết đầu vào lập hóa đơn](#6-đặc-tả-chi-tiết-đầu-vào-lập-hóa-đơn)
7. [Các API kết nối](#7-các-api-kết-nối)
8. [Mapping giữa các trường thông tin và mẫu hóa đơn](#8-mapping-giữa-các-trường-thông-tin-và-mẫu-hóa-đơn)
9. [Kiểm tra API bằng Postman](#9-kiểm-tra-api-bằng-postman)
10. [Danh sách lỗi trả về của hệ thống](#10-danh-sách-lỗi-trả-về-của-hệ-thống)
11. [Điều chỉnh hóa đơn không tồn tại](#11-điều-chỉnh-hóa-đơn-không-tồn-tại)

---

## Bảng ghi nhận thay đổi

| Phiên bản | Ngày     | Chi tiết |
|-----------|----------|----------|
| 0.1       | 09/2017  | Phiên bản khởi tạo |
| 0.2       | 03/2018  | Bổ sung thêm mục 2.1.11, 2.1.12, 2.1.13 |
| 0.3       | 09/2018  | Bổ sung thêm 2.1.14, 2.1.15 |
| 1.0       | 09/2018  | Bổ sung thêm chi tiết đặc tả bản tin, tổ chức lại tài liệu |
| 1.1       | 04/2019  | Bổ sung mục 7 mapping trường thông tin và mẫu hóa đơn |
| 2.4       | 05/2022  | Bổ sung mô tả thêm các trường của phiếu xuất kho TT78 ở mục 6.9 Metadata, File json ví dụ tại mục 7.2 |
| 2.5       | 06/2022  | Bổ sung thêm trường lý do huỷ hoá đơn ở mục 7.6<br>Bổ sung thêm trường lý do sai sót hoá đơn điều chỉnh thay thế ở mục 6.2 generalInvoiceInfo, File json tại mục 7.2 và mục 7.15<br>Bổ sung cho truyền giá trị âm số lượng/đơn giá ở mục 6.6 itemInfo<br>Bổ sung thêm trường Điều chỉnh hóa đơn không tồn tại qua API ở mục 6.2 generalInvoiceInfo, File json tại mục 7.2 và mục 7.15 |

### Tài khoản demo

- **Tài khoản Hệ thống vinvoice 2.0**
  - Link: [vinvoice.viettel.vn](https://vinvoice.viettel.vn)
  - User: `0100109106-509`
  - Pass: `123456a@A`

---

## 1. Thuật ngữ và viết tắt

| STT | Từ viết tắt | Nghĩa đầy đủ |
|-----|-------------|--------------|
| 1   | XML         | eXtensible Markup Language - Ngôn ngữ Đánh dấu Mở rộng |
| 2   | VAN         | Taxation Value Added Network |
| 3   | ICC         | Invoice Certification Center |
| 4   | PSD         | Portable Security Device |
| 5   | SGML        | Standard Generalized Markup Language |
| 6   | W3C         | World Wide Web Consortium, viết tắt W3C, lập ra các chuẩn cho Internet, nhất là cho World Wide Web |
| 7   | SInvoice    | Dịch vụ/hệ thống hóa đơn điện tử của Viettel |
| 8   | HTTH        | Hệ thống phần mềm kế toán, quản trị doanh nghiệp tích hợp với hệ thống SInvoice để phát hành hóa đơn |

---

## 2. Mục đích và phạm vi

Mô tả chi tiết chuẩn kết nối để các hệ thống có thể kết nối vào dịch vụ Hóa đơn điện tử đại trà của Viettel nhằm đảm bảo phát hành đúng thông tin.

---

## 3. Mô hình kết nối

Hệ thống SInvoice đóng vai trò nhận dữ liệu hóa đơn từ các hệ thống bên ngoài (hệ thống tích hợp) gửi về và phát hành thành hóa đơn theo mẫu mà doanh nghiệp đã chọn. Các API của hệ thống SInvoice được cung cấp theo chuẩn **Restful Webservice**.

Ban đầu, doanh nghiệp thực hiện các thao tác khai báo mẫu hóa đơn trên web của hệ thống SInvoice bao gồm:

- Khai báo tên mẫu hóa đơn
- Chọn mẫu hóa đơn
- Khai báo dải hóa đơn
- Lập thông báo phát hành
- Đăng ký thông tin chứng thư số

Chi tiết các bước hướng dẫn có thể xem thêm tại:  
[https://sinvoice.viettel.vn/ho-tro/huong-dan-su-dung/mo-ta-tong-the-cac-buoc-dang-ky-va-su-dung-dich-vu-hoa-don-dien-tu](https://sinvoice.viettel.vn/ho-tro/huong-dan-su-dung/mo-ta-tong-the-cac-buoc-dang-ky-va-su-dung-dich-vu-hoa-don-dien-tu)

---

## 4. Một số luồng cơ bản

Sau khi các thông tin khai báo mẫu hóa đơn đã được thực hiện đầy đủ trên SInvoice, doanh nghiệp có thể thông qua các hệ thống bên ngoài để gọi các API thực hiện việc:

### Luồng đơn giản

- Phát hành / Thay thế / Điều chỉnh hóa đơn  
  (Tương ứng API mục: 7.2 đối với loại chứng thư số HSM hoặc 7.15 và 7.16 đối với loại chứng thư số USB-TOKEN)
- Hủy hóa đơn (Tương ứng API mục: 7.6)
- Tải file hóa đơn (Tương ứng API mục: 7.3)
- Tra cứu hóa đơn (Tương ứng API mục: 7.7)
- Lập hóa đơn nháp (Tương ứng API mục: 7.9)

### Luồng hóa đơn có phát sinh các trường thông tin thêm

(Các thông tin ngoài các khai báo chuẩn trong phần 5. VD: Điện nước, bệnh viện, hàng hóa, xuất nhập kho ….)

- Lấy danh sách trường động được khai báo theo mẫu hóa đơn (Tương ứng API mục: 7.8 và mục 7.9)
- Phát hành / Thay thế / Điều chỉnh hóa đơn  
  (Tương ứng API mục: 7.2 đối với loại chứng thư số HSM hoặc 7.15 và 7.16 đối với loại chứng thư số USB-TOKEN)
- Hủy hóa đơn (Tương ứng API mục: 7.6)
- Tải file hóa đơn (Tương ứng API mục: 7.3)
- Tra cứu hóa đơn (Tương ứng API mục: 7.7)
- Lập hóa đơn nháp (Tương ứng API mục: 7.9)

> **Lưu ý 1:** Lập hóa đơn sử dụng chữ ký số HSM và USB token sử dụng các hàm khác nhau. HSM sử dụng 1 hàm duy nhất, việc tương tác với chữ ký do hệ thống Hóa đơn điện tử đảm nhiệm. USB sử dụng 2 hàm khác nhau, việc tương tác với chữ ký do phần mềm tích hợp đảm nhiệm. Khách hàng cần được tư vấn trước khi sử dụng.

> **Lưu ý 2:** Một doanh nghiệp có thể có nhiều mã số thuế (doanh nghiệp, chi nhánh), mẫu hóa đơn, ký hiệu hóa đơn. Vì vậy các hệ thống tích hợp phải cho phép DN cấu hình nhiều thông tin để gửi sang hệ thống SInvoice.

---

## 5. Các tiêu chuẩn

### 5.1. Tiêu chuẩn thời gian

Toàn bộ trường dữ liệu chỉ định sử dụng tiêu chuẩn này, kiểu `datetime` (đầy đủ giờ, phút, giây. Hiện tại hệ thống chỉ ghi nhận đến giá trị giây, không ghi nhận giá trị mili giây) đầu vào và đầu ra của các API theo tiêu chuẩn này chuyển hết về dạng **longTime**.

**Ví dụ:** `1587797116000`

Cách tính toán DATE tham khảo: [https://currentmillis.com/](https://currentmillis.com/)

### 5.2. Tiêu chuẩn dữ liệu

- Hệ thống SInvoice hỗ trợ dữ liệu chuẩn **Unicode (UTF-8)**
- Đối với các dữ liệu gửi sang, hệ thống SInvoice sẽ để nguyên format dữ liệu để hiển thị. Ngoại trừ với dữ liệu số (liên quan đến tiền, số lượng, đơn giá, thuế suất), tên ngân hàng, tài khoản ngân hàng. Dữ liệu số gửi sang luôn có định dạng là `[0-9.]+`. Ví dụ như `100000.1234`. Template của SInvoice sẽ tự động format hiển thị. Đối với dữ liệu như tên ngân hàng, tài khoản có thể nhập nhiều, cách nhau bởi dấu `;`.

#### Các ký tự đặc biệt

Các ký tự đặc biệt cần lưu ý và cách xử lý theo đúng chuẩn JSON (cần ký tự đánh dấu để nhận dạng ký tự đặc biệt).

Trong JSON cần thêm ký tự đánh dấu `\` trước các ký tự đặc biệt.

**Ví dụ:**

Muốn truyền dữ liệu là: `Nguyễn Văn A "B"`

Thì cần truyền trong JSON như sau:

```json
"buyerName": "Nguyễn Văn A \"B\""
```

### 5.3. Cơ chế kiểm trùng giao dịch

- Phần mềm tích hợp và SInvoice giao tiếp qua môi trường mạng, vì vậy rất có thể trong quá trình giao dịch phát sinh ra lỗi về đường truyền (lỗi mạng, hệ thống cao tải…). Để tránh một giao dịch được tạo thành 2 hóa đơn, với mỗi request hóa đơn gửi sang trong các thao tác lập hóa đơn, hệ thống tích hợp tự sinh ra `transactionUuid` là duy nhất cho hóa đơn đó và gửi kèm trong request lập hóa đơn.
- Sau khi request được thực hiện, cần đợi request phản hồi xem kết quả đúng hay sai, hoặc request không phản hồi sau khoảng thời gian timeout (**tối thiểu 90 giây**). Sau đó mới được gửi request khác với trùng `transactionUuid`. Việc gửi 2 request đồng thời cùng một thời điểm với trùng `transactionUuid` sẽ không được hệ thống xử lý kiểm soát mà tạo thành 2 hóa đơn khác nhau.
- Trong trường hợp chưa nhận được thông tin phản hồi. Có thể chủ động tra cứu lại thông tin hóa đơn dựa theo `transactionUuid` để biết hóa đơn đã được sinh ra hay chưa. Chi tiết xem mục **Tra cứu hóa đơn bằng transactionUuid**.

### 5.4. Tiêu chuẩn bảo mật kết nối

- API kết nối được mã hóa sử dụng giao thức **HTTPS** với xác thực bằng **Token**.

#### Lấy thông tin Token

**API:** `/auth/login`  
**Method:** `POST`  
**Content-Type:** `application/json`

**Body:**

```json
{
  "username": "0100109106-712",
  "password": "12345678aA@"
}
```

Lấy giá trị `access_token` sinh ra từ API trên để sử dụng trong các lần gọi API tương đương với việc xác thực:

- Truyền vào **Header** của các API thông tin `access_token`
  - **Key:** `Cookie`
  - **Value:** `access_token=abc…def`

---

## 6. Đặc tả chi tiết đầu vào lập hóa đơn

### 6.1. Tổng quan

Đối với các API lập hóa đơn, điều chỉnh hóa đơn, thay thế hóa đơn, lập hóa đơn nháp, lập hóa đơn USB token, xem trước hóa đơn nháp các trường dữ liệu truyền vào sẽ có dạng chung:

```json
{
  "generalInvoiceInfo": {},   // Thông tin chung của hóa đơn
  "buyerInfo": {},            // Thông tin người mua
  "sellerInfo": {},           // Thông tin người bán
  "payments": [],             // Thông tin thanh toán
  "itemInfo": [],             // Thông tin hàng hóa
  "metadata": [],             // Thông tin trường động
  "meterReading": [],         // Thông tin đặc biệt dành cho hóa đơn điện nước
  "summarizeInfo": {},        // Thông tin tổng hợp tiền của hóa đơn
  "taxBreakdowns": []         // Thông tin gom nhóm tiền hóa đơn theo thuế suất
}
```

| Tên trường          | Mô tả |
|---------------------|-------|
| `generalInvoiceInfo`| Thông tin chung để phát hành hóa đơn (ký hiệu mẫu, ký hiệu hóa đơn, loại hóa đơn, ngày lập…) |
| `sellerInfo`        | Thông tin về bên bán trên hóa đơn. Nếu gửi MST thì hệ thống lấy toàn bộ dữ liệu do bên tích hợp gửi sang, nếu không thì lấy thông tin cấu hình trên hệ thống. |
| `buyerInfo`         | Thông tin về bên mua trên hóa đơn |
| `extAttribute`      | Trường dữ liệu mở rộng, để tùy biến thêm trên mẫu hóa đơn |
| `payments`          | Tên phương thức thanh toán của hóa đơn |
| `itemInfo`          | Thông tin chi tiết hàng hóa của hóa đơn |
| `taxBreakdowns`     | Tổng hợp thông tin thuế suất của hóa đơn theo mức thuế suất (ví dụ -2, -1, 0, 5, 10) |
| `summarizeInfo`     | Tổng hợp tiền hàng của cả hóa đơn |
| `metadata`          | Thông tin trường động của hóa đơn |
| `meterReading`      | Thông tin đặc biệt, dùng cho hóa đơn điện/nước |

---

### 6.2. generalInvoiceInfo

Chứa thông tin cơ bản của hóa đơn.

| Tên trường                  | Kiểu dữ liệu | Required | Mô tả |
|-----------------------------|--------------|----------|-------|
| `invoiceType`               | String       | false    | Mã loại hóa đơn. **TT32:** `01GTKT`, `02GTTT`, `07KPTQ`, `03XKNB`, `04HGDL`, `01BLP`. **TT78:** `1`, `2`, `3`, `4` |
| `templateCode`              | String       | true     | Ký hiệu mẫu hóa đơn. Max 20 ký tự. VD TT32: `01GTKT0/001`, TT78: `1/001` |
| `invoiceSeries`             | String       | true     | Ký hiệu hóa đơn. Max 7 ký tự. Format: `^[a-zA-Z0-9/]*$`. VD: `AA/20E` |
| `invoiceIssuedDate`         | Datetime     | false    | Ngày lập hóa đơn (milliseconds long). Nếu không gửi, hệ thống lấy thời gian hiện tại GMT+7 |
| `currencyCode`              | String       | true     | Mã tiền tệ 3 ký tự (VND, USD, EUR…) |
| `adjustmentType`            | String       | false    | Trạng thái điều chỉnh: `1`=Gốc, `3`=Thay thế, `5`=Điều chỉnh, `7`=Xóa bỏ. Mặc định `1` |
| `adjustedNote`              | String       | false    | Lý do sai sót (max 255 ký tự) |
| `adjustmentInvoiceType`     | String       | false    | Loại điều chỉnh (bắt buộc nếu `adjustmentType=5`): `1`=Điều chỉnh tiền, `2`=Điều chỉnh thông tin |
| `originalInvoiceId`         | String       | false    | Số hóa đơn gốc (dạng `AA20E00000001`) khi thay thế/điều chỉnh |
| `originalInvoiceIssueDate`  | Date         | false    | Thời gian lập hóa đơn gốc (bắt buộc khi thay thế/điều chỉnh) |
| `additionalReferenceDesc`   | String       | false    | Thông tin tham khảo (văn bản thỏa thuận). Bắt buộc khi thay thế/điều chỉnh |
| `additionalReferenceDate`   | Date         | false    | Thời gian phát sinh văn bản thỏa thuận (milliseconds) |
| `paymentStatus`             | Boolean      | true     | `true`=Đã thanh toán, `false`=Chưa thanh toán |
| `cusGetInvoiceRight`        | Boolean      | false    | Cho phép người dùng tra cứu hóa đơn. Mặc định `true` |
| `exchangeRate`              | BigDecimal   | false    | Tỷ giá ngoại tệ quy đổi ra VND (phần nguyên max 11 chữ số, thập phân max 2) |
| `transactionUuid`           | String       | false    | ID kiểm trùng giao dịch (10–36 ký tự). Khuyến cáo dùng UUID v4. Hiệu lực 3 ngày |
| `certificateSerial`         | String       | false    | Serial Number chứng thư số (dùng khi lập hóa đơn USB Token). Định dạng Hex |
| `originalInvoiceType`       | String       | true*    | Loại hóa đơn gốc: `0`=Không tồn tại, `1`=TT78, `2`=QĐ 1209, `3`=TT32, `4`=Giấy TT78 |
| `originalTemplateCode`      | String       | conditional | Bắt buộc nếu `originalInvoiceType` là 1, 2, 3 hoặc 4 |

#### Ví dụ dữ liệu

**Hóa đơn thường:**

```json
{
  "generalInvoiceInfo": {
    "transactionUuid": "859f390a-1e59-4a05-9663-1e9ec7afdb8f",
    "invoiceType": "01GTKT",
    "templateCode": "01GTKT0/001",
    "invoiceSeries": "AB/20E",
    "invoiceIssuedDate": 1605027600000,
    "currencyCode": "VND",
    "adjustmentType": "1",
    "paymentStatus": true,
    "cusGetInvoiceRight": true
  }
}
```

**Hóa đơn điều chỉnh tiền:**

```json
{
  "generalInvoiceInfo": {
    "transactionUuid": "859f390a-1e59-4a05-9663-1e9ec7afdb8f",
    "invoiceType": "01GTKT",
    "templateCode": "01GTKT0/001",
    "invoiceSeries": "AB/20E",
    "invoiceIssuedDate": 1605027600000,
    "currencyCode": "VND",
    "adjustmentType": "5",
    "adjustmentInvoiceType": "1",
    "originalInvoiceId": "AB/20E0000036",
    "originalInvoiceIssueDate": 1605027600000,
    "additionalReferenceDesc": "Văn bản",
    "additionalReferenceDate": 1605027600000,
    "paymentStatus": true,
    "cusGetInvoiceRight": true
  }
}
```

**Hóa đơn điều chỉnh thông tin:**

```json
{
  "generalInvoiceInfo": {
    "transactionUuid": "859f390a-1e59-4a05-9663-1e9ec7afdb8f",
    "invoiceType": "01GTKT",
    "templateCode": "01GTKT0/001",
    "invoiceSeries": "AB/20E",
    "invoiceIssuedDate": 1605027600000,
    "currencyCode": "VND",
    "adjustmentType": "5",
    "adjustedNote": "",
    "adjustmentInvoiceType": "2",
    "originalInvoiceId": "AB/20E0000036",
    "originalInvoiceIssueDate": 1605027600000,
    "additionalReferenceDesc": "Văn bản",
    "additionalReferenceDate": 1605027600000,
    "originalInvoiceType": "1",
    "originalTemplateCode": "1/0224",
    "paymentStatus": true,
    "cusGetInvoiceRight": true
  }
}
```

**Hóa đơn thay thế:**

```json
{
  "generalInvoiceInfo": {
    "transactionUuid": "859f390a-1e59-4a05-9663-1e9ec7afdb8f",
    "invoiceType": "01GTKT",
    "templateCode": "01GTKT0/001",
    "invoiceSeries": "AB/20E",
    "invoiceIssuedDate": 1605027600000,
    "currencyCode": "VND",
    "adjustmentType": "3",
    "adjustedNote": "",
    "originalInvoiceId": "AB/20E0000037",
    "originalInvoiceIssueDate": 1605027600000,
    "additionalReferenceDesc": "Văn bản",
    "additionalReferenceDate": 1605027600000,
    "originalInvoiceType": "1",
    "originalTemplateCode": "1/0224",
    "paymentStatus": true,
    "cusGetInvoiceRight": true
  }
}
```

---

### 6.3. sellerInfo

Thông tin người bán trên hóa đơn. Có thể được truyền sang hoặc lấy tự động trên hệ thống.

> **Chú ý 1:** Các trường có `required = true` khi có truyền `sellerTaxCode`. Nếu không truyền `sellerTaxCode` thì các trường khác được lấy từ hệ thống HDDT.  
> **Chú ý 2:** `sellerTaxCode` phải trùng khớp với `taxCode` của user đăng nhập.

| Tên trường            | Kiểu dữ liệu | Required | Mô tả |
|-----------------------|--------------|----------|-------|
| `sellerLegalName`     | String       | true     | Tên đăng ký kinh doanh của người bán (max 255) |
| `sellerTaxCode`       | String       | true     | Mã số thuế người bán (max 20). VD: `0312770607` hoặc `0312770607-001` |
| `sellerAddressLine`   | String       | true     | Địa chỉ bên bán (max 255) |
| `sellerPhoneNumber`   | String       | false    | Số điện thoại (max 50) |
| `sellerFaxNumber`     | String       | false    | Số fax (max 50) |
| `sellerEmail`         | String       | false    | Email (max 50) |
| `sellerBankName`      | String       | false    | Tên ngân hàng (max 400) |
| `sellerBankAccount`   | String       | false    | Tài khoản ngân hàng (max 200) |
| `sellerDistrictName`  | String       | false    | Quận/Huyện (max 50) |
| `sellerCityName`      | String       | false    | Tỉnh/Thành phố (max 600) |
| `sellerCountryCode`   | String       | false    | Mã quốc gia (max 15) |
| `sellerWebsite`       | String       | false    | Website (max 200) |

**Ví dụ:**

```json
{
  "sellerInfo": {
    "sellerLegalName": "Người bán hàng",
    "sellerTaxCode": "0100109106",
    "sellerAddressLine": "Thành Phố Hà Nội - Việt Nam",
    "sellerPhoneNumber": "0123456789",
    "sellerFaxNumber": "0123456789",
    "sellerEmail": "email@gmail.com",
    "sellerBankName": "Ngân hàng",
    "sellerBankAccount": "012345678901",
    "sellerDistrictName": "",
    "sellerCityName": "Thành Phố Hà Nội",
    "sellerCountryCode": "84",
    "sellerWebsite": "sinvoice.viettel.vn"
  }
}
```

---

### 6.4. buyerInfo

Thông tin người mua trên hóa đơn.

| Tên trường              | Kiểu dữ liệu | Required | Mô tả |
|-------------------------|--------------|----------|-------|
| `buyerName`             | String       | false    | Tên người mua lẻ/cá nhân (max 800). Bắt buộc khi `buyerNotGetInvoice = 0` |
| `buyerCode`             | String       | false    | Mã khách hàng (max 400) |
| `buyerLegalName`        | String       | false    | Tên đơn vị (max 1200). Bắt buộc một trong hai: `buyerName` hoặc `buyerLegalName` |
| `buyerTaxCode`          | String       | false    | Mã số thuế người mua (max 20). Bắt buộc khi `buyerNotGetInvoice = 0` |
| `buyerAddressLine`      | String       | false    | Địa chỉ xuất hóa đơn (max 1200). Bắt buộc khi `buyerNotGetInvoice = 0` |
| `buyerPhoneNumber`      | String       | false    | Số điện thoại (max 15) |
| `buyerFaxNumber`        | String       | false    | Số fax |
| `buyerEmail`            | String       | false    | Email (max 2000). Nhiều email cách nhau bởi `;` |
| `buyerBankName`         | String       | false    | Tên ngân hàng (max 200) |
| `buyerBankAccount`      | String       | false    | Tài khoản ngân hàng (max 100) |
| `buyerDistrictName`     | String       | false    | Quận/Huyện |
| `buyerCityName`         | String       | false    | Tỉnh/Thành phố |
| `buyerCountryCode`      | String       | false    | Mã quốc gia |
| `buyerIdType`           | String       | false    | Loại giấy tờ: `1`=CMND, `2`=Hộ chiếu, `3`=Giấy phép kinh doanh |
| `buyerIdNo`             | String       | false    | Số giấy tờ (max 200). Bắt buộc nếu có `buyerIdType` |
| `buyerBirthDay`         | Date         | false    | Ngày sinh |
| `buyerNotGetInvoice`    | Integer      | false    | `0`=Có lấy hóa đơn, `1`=Không lấy hóa đơn. Mặc định `0` |

**Ví dụ:**

```json
{
  "buyerInfo": {
    "buyerName": "Tên khách hàng",
    "buyerLegalName": "Tên đơn vị",
    "buyerTaxCode": "0100109106",
    "buyerAddressLine": "An Khánh Hoài Đức Hà Nội",
    "buyerPostalCode": "2342324323",
    "buyerDistrictName": "Số 9, đường 11, VSIP Bắc Ninh, Thị xã Từ Sơn, Tỉnh",
    "buyerCityName": "Thành Phố Hà Nội",
    "buyerCountryCode": "84",
    "buyerPhoneNumber": "987999999",
    "buyerFaxNumber": "0458954",
    "buyerEmail": "minhltt@viettel.com.vn",
    "buyerBankName": "Ngân hàng Quân đội MB",
    "buyerBankAccount": "01578987871236547",
    "buyerIdType": "3",
    "buyerIdNo": "8888899999",
    "buyerCode": "832472343b_b",
    "buyerBirthDay": ""
  }
}
```

---

### 6.5. payments

| Tên trường            | Kiểu dữ liệu | Required | Mô tả |
|-----------------------|--------------|----------|-------|
| `paymentMethod`       | String       | false    | Hình thức thanh toán: `1`=TM, `2`=CK, `3`=TM/CK, `4`=DTCN, `5`=KHAC. Không truyền = `5` |
| `paymentMethodName`   | String       | true     | Tên hình thức thanh toán. Có thể free text khi `paymentMethod = 5` |

**Ví dụ:**

```json
{
  "payments": [
    {
      "paymentMethod": "2",
      "paymentMethodName": "CK"
    }
  ]
}
```

hoặc

```json
{
  "payments": [
    {
      "paymentMethodName": "Truyền trực tiếp giá trị mong muốn vào đây"
    }
  ]
}
```

---

### 6.6. itemInfo

Danh sách các hàng hóa/dịch vụ được hiển thị trên hóa đơn.

| Tên trường                        | Kiểu dữ liệu | Required | Mô tả |
|-----------------------------------|--------------|----------|-------|
| `lineNumber`                      | Integer      | false    | Thứ tự dòng (bắt đầu từ 1). Hệ thống tự sinh nếu không nhập |
| `selection`                       | Integer      | false    | Loại hàng hóa. **TT32:** `1`=Hàng hóa, `2`=Ghi chú, `3`=Chiết khấu, `4`=Bảng kê, `5`=Phí khác. **TT78:** `1`=Hàng hóa, `5`=Khuyến mại, `3`=Chiết khấu, `2`=Ghi chú, `4`=Phí khác |
| `itemCode`                        | String       | false    | Mã hàng hóa (max 50) |
| `itemName`                        | String       | false    | Tên hàng hóa (max 500). Bắt buộc với Hàng hóa, Khuyến mãi, Phí khác |
| `unitCode`                        | String       | false    | Mã đơn vị tính |
| `unitName`                        | String       | false    | Tên đơn vị tính (max 100) |
| `unitPrice`                       | BigDecimal   | false    | Đơn giá. Cho phép giá trị âm với hóa đơn điều chỉnh giảm |
| `quantity`                        | BigDecimal   | false    | Số lượng. Cho phép giá trị âm với hóa đơn điều chỉnh giảm |
| `itemTotalAmountWithoutTax`       | BigDecimal   | true     | Tổng tiền chưa VAT (`quantity * unitPrice`). Cho phép sai số 5 đơn vị |
| `taxPercentage`                   | BigDecimal   | false    | Thuế suất: `-2`=không thuế, `-1`=không kê khai, `0`, `5`, `10` |
| `taxAmount`                       | BigDecimal   | false    | Tổng tiền thuế. Mặc định `0` nếu không truyền |
| `isIncreaseItem`                  | Boolean      | false    | Hóa đơn điều chỉnh: `false`=giảm, `true`=tăng. Hóa đơn thường = `null` |
| `itemNote`                        | String       | false    | Ghi chú cho dòng hàng hóa |
| `batchNo`                         | String       | false    | Số lô (max 50) |
| `expDate`                         | String       | false    | Hạn sử dụng (max 50) |
| `discount`                        | BigDecimal   | false    | % chiết khấu trên dòng sản phẩm |
| `discount2`                       | BigDecimal   | false    | % chiết khấu thứ 2 |
| `itemDiscount`                    | BigDecimal   | false    | Giá trị chiết khấu (hệ thống tự tính) |
| `itemTotalAmountAfterDiscount`    | BigDecimal   | false    | Tổng tiền sau chiết khấu (hệ thống tự tính) |
| `itemTotalAmountWithTax`          | BigDecimal   | false    | Tổng tiền đã bao gồm VAT (hệ thống tự tính) |

> **Lưu ý:** Hệ thống kiểm tra `quantity × unitPrice` lệch không quá 5 đồng so với `itemTotalAmountWithoutTax`.

**Ví dụ hàng hóa thông thường:**

```json
{
  "itemInfo": [
    {
      "lineNumber": 1,
      "itemCode": "PCDELLV3653_i56400_R4H10DVDRW",
      "itemName": "Máy tính để bàn DELL VOSTRO 3653 Desktop Core i5-6400 upto3.30Ghz/ 4GB/ 1TB HDD/DVDRW/NVIDIA Geforce 705 2Gb/ Wireless-Bluetooth/ K/ M/1Yr Pro",
      "unitName": "Cái",
      "itemNote": "",
      "unitPrice": 10300000,
      "quantity": 1,
      "itemTotalAmountWithoutTax": 10300000,
      "itemTotalAmountWithTax": 11330000,
      "itemTotalAmountAfterDiscount": 10300000,
      "taxPercentage": 10,
      "taxAmount": 1030000,
      "discount": 0,
      "itemDiscount": 0,
      "batchNo": "",
      "expDate": ""
    }
  ]
}
```

**Ví dụ hàng hóa kèm ghi chú:**

```json
{
  "itemInfo": [
    {
      "lineNumber": 2,
      "selection": 2,
      "itemName": "Ghi chú cho hóa đơn"
    }
  ]
}
```

**Ví dụ hàng hóa có chiết khấu trên dòng:**

```json
{
  "itemInfo": [
    {
      "lineNumber": 1,
      "itemCode": "LCDLI2215S_LNV",
      "itemName": "Màn hình vi tính LENOVO LCD LI2215S 21.5\" Led (65CCAACC6VN)",
      "unitName": "Cái",
      "unitPrice": 1750000,
      "quantity": 2,
      "itemTotalAmountWithoutTax": 3500000,
      "itemTotalAmountWithTax": 3696000,
      "itemTotalAmountAfterDiscount": 3360000,
      "taxPercentage": 10,
      "taxAmount": 336000,
      "discount": 4,
      "itemDiscount": 140000
    }
  ]
}
```

**Ví dụ hàng hóa dạng chiết khấu:**

```json
{
  "itemInfo": [
    {
      "lineNumber": 2,
      "itemCode": "chieu_khau_hang_hoa",
      "selection": 3,
      "itemName": "Chiếu khấu hàng hóa",
      "itemTotalAmountWithoutTax": 50000,
      "itemTotalAmountWithTax": 50000,
      "itemTotalAmountAfterDiscount": 50000,
      "taxPercentage": 0,
      "taxAmount": 0,
      "isIncreaseItem": false
    }
  ]
}
```

---

### 6.7. taxBreakdowns

Dùng để tổng hợp thuế suất theo mức cho hóa đơn.

| Tên trường             | Kiểu dữ liệu | Required | Mô tả |
|------------------------|--------------|----------|-------|
| `taxPercentage`        | BigDecimal   | false    | Mức thuế: `-2`, `-1`, `0`, `5`, `10`. Mỗi giá trị chỉ xuất hiện 1 lần |
| `taxableAmount`        | BigDecimal   | false    | Tổng tiền chịu thuế của mức thuế tương ứng |
| `taxAmount`            | BigDecimal   | false    | Tổng tiền thuế. Cho phép chênh lệch 20000 so với giá trị hệ thống tự tính |
| `taxableAmountPos`     | Boolean      | false    | `true`/`null` = dương, `false` = âm |
| `taxAmountPos`         | Boolean      | false    | Giống `taxableAmountPos` |
| `taxExemptionReason`   | String       | false    | Lý do miễn giảm thuế (max 255) |

**Ví dụ:**

```json
{
  "taxBreakdowns": [
    {
      "taxPercentage": 5,
      "taxableAmount": 400000,
      "taxAmount": 20000
    },
    {
      "taxPercentage": 10,
      "taxableAmount": 400000,
      "taxAmount": 40000
    }
  ]
}
```

---

### 6.8. summarizeInfo

Dùng để tổng hợp tiền hàng cho toàn bộ hóa đơn. Hệ thống tự tính tổng tiền hóa đơn.

| Tên trường                        | Kiểu dữ liệu | Required | Mô tả |
|-----------------------------------|--------------|----------|-------|
| `sumOfTotalLineAmountWithoutTax`  | BigDecimal   | false    | Tổng thành tiền chưa VAT của tất cả các dòng |
| `totalAmountWithoutTax`           | BigDecimal   | true     | Tổng tiền hóa đơn chưa VAT |
| `totalTaxAmount`                  | BigDecimal   | false    | Tổng tiền thuế |
| `totalAmountWithTax`              | BigDecimal   | false    | Tổng tiền đã bao gồm VAT |
| `totalAmountWithTaxFrn`           | BigDecimal   | false    | Tổng tiền ngoại tệ đã bao gồm VAT |
| `totalAmountWithTaxInWords`       | String       | false    | Số tiền bằng chữ (hệ thống tự sinh) |
| `isTotalAmountPos`                | Boolean      | false    | Đánh dấu tổng tiền sau thuế âm/dương |
| `isTotalTaxAmountPos`             | Boolean      | false    | Đánh dấu tổng tiền thuế âm/dương |
| `isTotalAmtWithoutTaxPos`         | Boolean      | false    | Đánh dấu tổng tiền trước thuế âm/dương |
| `discountAmount`                  | BigDecimal   | true     | Tổng tiền chiết khấu thương mại trước thuế |
| `settlementDiscountAmount`        | BigDecimal   | false    | Tổng tiền chiết khấu thanh toán sau thuế |
| `isDiscountAmtPos`                | Boolean      | false    | Đánh dấu tổng tiền chiết khấu âm/dương |

**Ví dụ hóa đơn thường:**

```json
{
  "summarizeInfo": {
    "sumOfTotalLineAmountWithoutTax": 100000,
    "totalAmountWithoutTax": 100000,
    "totalTaxAmount": 10000,
    "totalAmountWithTax": 110000,
    "totalAmountAfterDiscount": 0,
    "totalAmountWithTaxInWords": "Một trăm mười nghìn đồng",
    "discountAmount": 0,
    "taxPercentage": 10
  }
}
```

---

### 6.9. metadata

Dữ liệu các trường thông tin động (thông tin trường bổ sung).

| Tên trường     | Kiểu dữ liệu | Required | Mô tả |
|----------------|--------------|----------|-------|
| `keyTag`       | String       | false    | Tên dữ liệu |
| `valueType`    | String       | false    | Kiểu dữ liệu: `text`, `number`, `date` |
| `dateValue`    | Date         | false    | Giá trị khi kiểu là `date` |
| `stringValue`  | String       | false    | Giá trị khi kiểu là `text` |
| `numberValue`  | Integer      | false    | Giá trị khi kiểu là `number` |
| `keyLabel`     | String       | false    | Nhãn hiển thị (max 50) |
| `isRequired`   | Boolean      | false    | Có bắt buộc hay không |
| `isSeller`     | Boolean      | false    | `true`=Người bán, `false`=Người mua |

**Một số metadata đặc biệt (Phiếu xuất kho kiêm vận chuyển nội bộ - TT78):**

| Tên trường            | Required | Mô tả (XML Tag) |
|-----------------------|----------|-----------------|
| `economicContractNo`  | true     | Lệnh điều động nội bộ (`LDDNBo`) |
| `transformer`         | false    | Tên người vận chuyển (`TNVChuyen`) |
| `vehicle`             | true     | Phương tiện vận chuyển (`PTVChuyen`) |
| `contractNo`          | false    | Hợp đồng số (`HDSo`) |
| `HVTNXHang`           | false    | Họ và tên người xuất hàng (`HVTNXHang`) |

**Một số metadata đặc biệt (Phiếu xuất kho hàng gửi đại lý - TT78):**

| Tên trường            | Required | Mô tả (XML Tag) |
|-----------------------|----------|-----------------|
| `economicContractNo`  | true     | Hợp đồng kinh tế số (`HDKTSo`) |
| `commandDate`         | true     | Hợp đồng kinh tế ngày (`HDKTNgay`) |
| `transformer`         | true     | Tên người vận chuyển (`TNVChuyen`) |
| `vehicle`             | true     | Phương tiện vận chuyển (`PTVChuyen`) |
| `contractNo`          | false    | Hợp đồng vận chuyển (`HDSo`) |
| `HVTNXHang`           | false    | Họ và tên người xuất hàng (`HVTNXHang`) |

**Ví dụ:**

```json
{
  "metadata": [
    {
      "keyTag": "dueDate",
      "valueType": "date",
      "dateValue": 1544115600000,
      "keyLabel": "Hạn thanh toán",
      "isRequired": false,
      "isSeller": false
    },
    {
      "keyTag": "contractNo",
      "stringValue": "555",
      "valueType": "text",
      "keyLabel": "Hợp đồng số",
      "isRequired": false,
      "isSeller": false
    }
  ]
}
```

---

### 6.10. meterReading

Dữ liệu đặc thù cho hóa đơn điện/nước.

| Tên trường        | Kiểu dữ liệu | Required | Mô tả |
|-------------------|--------------|----------|-------|
| `meterName`       | String       | false    | Tên chỉ số (max 50) |
| `previousIndex`   | String       | false    | Chỉ số cũ |
| `currentIndex`    | String       | false    | Chỉ số mới |
| `factor`          | String       | false    | Hệ số nhân |
| `amount`          | String       | false    | Tổng số |

**Ví dụ:**

```json
{
  "meterReading": [
    {
      "previousIndex": "110",
      "currentIndex": "150",
      "factor": "1",
      "amount": "40"
    },
    {
      "previousIndex": "44",
      "currentIndex": "50",
      "factor": "1",
      "amount": "6"
    }
  ]
}
```

---

### 6.11. invoiceFile

Các file đính kèm khi lập hóa đơn.

| Tên trường        | Kiểu dữ liệu | Required | Mô tả |
|-------------------|--------------|----------|-------|
| `fileContent`     | String       | false    | Nội dung file dạng base64 |
| `fileType`        | Double       | false    | `1`=Bảng kê (xlsx), `2`=Biên bản thỏa thuận (doc, docx, pdf, png, jpg) |
| `fileExtension`   | String       | false    | Định dạng file |

---

## 7. Các API kết nối

### 7.1. Các khái niệm chung

**Thông tin hệ thống tích hợp:**

- Link web: [https://vinvoice.viettel.vn](https://vinvoice.viettel.vn)
- Link API: `https://api-vinvoice.viettel.vn/services/einvoiceapplication/api/`

**Header xác thực:**

```
Cookie: access_token=abc_def
```

**Header định dạng dữ liệu:**

- JSON → `Content-Type: application/json`
- FormParam → `Content-Type: application/x-www-form-urlencoded`
- QueryParam → Không cần header

**Khuyến nghị timeout:** 60–90 giây.

---

### 7.2. Phát hành / Thay thế / Điều chỉnh hóa đơn (CTS HSM)

**Action:** `POST InvoiceAPI/InvoiceWS/createInvoice/{supplierTaxCode}`

**Headers:**
- `Cookie`: access_token
- `Content-Type`: application/json

**Path Parameter:**

| Tên trường         | Required | Mô tả |
|--------------------|----------|-------|
| `supplierTaxCode`  | true     | Mã số thuế doanh nghiệp/chi nhánh phát hành hóa đơn |

**Body:** Cấu trúc JSON như mục 6.

**Response thành công:**

```json
{
  "errorCode": "",
  "description": "",
  "result": {
    "supplierTaxCode": 1258694363,
    "invoiceNo": "AA/20E0000001",
    "transactionID": 12523522245,
    "reservationCode": "AXHBNK8I0H"
  }
}
```

---

### 7.3. Lấy file hóa đơn

**Action:** `POST /InvoiceAPI/InvoiceUtilsWS/getInvoiceRepresentationFile`

**Lưu ý:** Nên gọi sau 2–5 giây sau khi phát hành hóa đơn (hệ thống bất đồng bộ).

**Body (JSON):**

```json
{
  "supplierTaxCode": "0100109106-712",
  "invoiceNo": "AA/20E0000166",
  "templateCode": "01GTKT0/002",
  "transactionUuid": "testuuid9999999",
  "fileType": "ZIP"
}
```

**Response:**

| Tên trường     | Mô tả |
|----------------|-------|
| `errorCode`    | Mã lỗi (null nếu thành công) |
| `description`  | Mô tả lỗi |
| `fileName`     | Tên file tải về |
| `fileToBytes`  | Nội dung file dạng byte (ZIP chứa XML, XSL, logo, watermark, QR code) |

---

### 7.4. Lấy file hóa đơn có mã số bí mật

**Action:** `POST InvoiceAPI/InvoiceUtilsWS/getInvoiceFilePortal`

**Content-Type:** `application/x-www-form-urlencoded`

**Tham số:** `supplierTaxCode`, `templateCode`, `invoiceNo`, `buyerIdNo`, `reservationCode`, `fileType`, `strIssueDate`

---

### 7.5. Lấy file hóa đơn chuyển đổi (PDF)

**Action:** `POST InvoiceAPI/InvoiceWS/createExchangeInvoiceFile`

**Content-Type:** `application/x-www-form-urlencoded`

**Tham số:** `supplierTaxCode`, `invoiceNo`, `strIssueDate`, `exchangeUser` (cần URL encode)

---

### 7.6. Hủy hóa đơn

**Action:** `POST InvoiceAPI/InvoiceWS/cancelTransactionInvoice`

**Content-Type:** `application/x-www-form-urlencoded`

| Tên trường                  | Required | Mô tả |
|-----------------------------|----------|-------|
| `supplierTaxCode`           | true     | MST |
| `templateCode`              | false    | Mẫu hóa đơn |
| `invoiceNo`                 | true     | Số hóa đơn |
| `strIssueDate`              | true     | Ngày lập (milliseconds) |
| `additionalReferenceDesc`   | true     | Tên văn bản thỏa thuận hủy |
| `additionalReferenceDate`   | true     | Ngày thỏa thuận |
| `reasonDelete`              | false    | Lý do hủy (max 255) |

**Response thành công:**

```json
{
  "errorCode": null,
  "description": "CANCEL TRANSACTION INVOICE SUCCESS"
}
```

---

### 7.7. Tra cứu hóa đơn

**Action:** `POST InvoiceAPI/InvoiceUtilsWS/getInvoices/{supplierTaxCode}`

**Body (JSON):**

```json
{
  "startDate": "2020-05-12",
  "endDate": "2020-05-12",
  "invoiceType": "02GTTT",
  "rowPerPage": 20,
  "pageNum": 1,
  "templateCode": null
}
```

---

### 7.8. Lấy thông tin trường động

**Action:** `GET /InvoiceAPI/InvoiceWS/getCustomFields?taxCode=&templateCode=`

**Ví dụ:** `/InvoiceAPI/InvoiceWS/getCustomFields?taxCode=0100109106&templateCode=01GTKT0%2f001`

> **Chú ý:** Mẫu hóa đơn phải có ít nhất 1 thông báo phát hành ở trạng thái dự thảo.

---

### 7.9. Lập hóa đơn nháp

**Action:** `POST InvoiceAPI/InvoiceWS/createOrUpdateInvoiceDraft/{supplierTaxCode}`

Body tương tự lập hóa đơn (mục 7.2). Hóa đơn nháp không có số hóa đơn và không ký số.

---

### 7.10. Lập hóa đơn theo lô

**Action:** `POST InvoiceAPI/InvoiceWS/createBatchInvoice/{supplierTaxCode}`

> **Lưu ý:** Chỉ dùng cho CTS HSM. Tối đa **50 hóa đơn/lô**.

Kết quả trả về theo `transactionUuid` để xác định hóa đơn nào thành công.

---

### 7.11. Cập nhật kê khai thuế

**Action:** `POST InvoiceAPI/InvoiceUtilsWS/updateTaxDeclaration/`

```json
{
  "supplierTaxCode": "0100109106",
  "strIssueDate": "14/03/2018"
}
```

---

### 7.12. Cung cấp tình hình sử dụng hóa đơn theo dải

**Action:** `POST /InvoiceAPI/InvoiceUtilsWS/getProvidesStatusUsingInvoice`

```json
{
  "supplierTaxCode": "0100109106-712",
  "templateCode": "01GTKT0/003",
  "serial": "AA/20E"
}
```

**Response:** `numOfpublishInv` (đã phát hành), `totalInv` (tổng có thể lập)

---

### 7.13. Cung cấp danh sách hóa đơn theo khoảng thời gian

**Action:** `POST /InvoiceAPI/InvoiceUtilsWS/getListInvoiceDataControl`

```json
{
  "supplierTaxCode": "0100109106",
  "fromDate": "10/03/2018",
  "toDate": "16/03/2018"
}
```

---

### 7.14. Gửi email cho các hóa đơn khách hàng

**Action:** `POST /InvoiceAPI/InvoiceUtilsWS/sendHtmlMailProcess`

```json
{
  "supplierTaxCode": "0100109106-712",
  "lstTransactionUuid": "idtest9999999999,testuuid8888888,transactionUuid123"
}
```

---

### 7.15. Phát hành / Thay thế / Điều chỉnh cho USB-TOKEN (Bước 1: Lấy chuỗi hash)

**Action:** `POST InvoiceAPI/InvoiceWS/createInvoiceUsbTokenGetHash/{supplierTaxCode}`

Bổ sung trường `certificateSerial` trong `generalInvoiceInfo`.

**Response:**

```json
{
  "errorCode": "",
  "description": "",
  "result": {
    "hashString": "0HFm34vX525V3Syg5EwdTnfO21s="
  }
}
```

---

### 7.16. Phát hành / Thay thế / Điều chỉnh cho USB-TOKEN (Bước 2: Ký và sinh hóa đơn)

**Action:** `POST InvoiceAPI/InvoiceWS/createInvoiceUsbTokenInsertSignature`

```json
{
  "supplierTaxCode": "0100109106-712",
  "templateCode": "01GTKT0/002",
  "hashString": "0HFm34vX525V3Syg5EwdTnfO21s=",
  "signature": "U0WpJk2Q/rDsnZDz8hiWKvs6QEf5DHTG8JyXjjNMtggZ/MIDP0hn9Mutc2uPZEOxqk2YnMjuRSxU8ST/T+C5i46Vb/0+7uIfzKpPm2yrsOSivCdzr6FrY6nJPkfkOWEdEs/hqDzcf4Vn8ZCVkNfovYR4prPGc7kNpO21sNb9BAI="
}
```

Tham khảo thêm: [https://sinvoice.viettel.vn/download/soft/signhash.rar](https://sinvoice.viettel.vn/download/soft/signhash.rar)

---

### 7.17. Chuyển font

**Action:** `POST InvoiceAPI/InvoiceUtilsWS/convertFont`

```json
{
  "font": "TCVN3",
  "data": "D÷ liÖu kh«ng ®óng chuÈn Unicode cÇn convert"
}
```

Hỗ trợ: `VNI`, `TCVN3`, `TCVN1`.

---

### 7.18. Cập nhật trạng thái thanh toán

**Action:** `POST InvoiceAPI/InvoiceWS/updatePaymentStatus`

**Content-Type:** `application/x-www-form-urlencoded`

---

### 7.19. Hủy trạng thái thanh toán

**Action:** `POST InvoiceAPI/InvoiceWS/cancelPaymentStatus`

---

### 7.20. Xem trước hóa đơn nháp

**Action:** `POST InvoiceAPI/InvoiceUtilsWS/createInvoiceDraftPreview/{supplierTaxCode}`

Trả về file PDF dạng base64, dữ liệu không được lưu vào hệ thống.

---

### 7.21. Tra cứu hóa đơn bằng transactionUuid

**Action:** `POST InvoiceAPI/InvoiceWS/searchInvoiceByTransactionUuid`

**Content-Type:** `application/x-www-form-urlencoded`

```
supplierTaxCode=0100109106&transactionUuid=0100109106_test3_268_1
```

**Response ví dụ (TT78 có mã CQT):**

```json
{
  "errorCode": null,
  "description": null,
  "transactionUuid": "4543Gfd565h",
  "result": [
    {
      "supplierTaxCode": "0100109106-710",
      "invoiceNo": "K21DTT4",
      "reservationCode": "UFODH7MN7LT0GW5",
      "issueDate": 1638852198000,
      "status": "Hóa đơn điều chỉnh tiền",
      "exchangeStatus": "Mã CQT cấp: 00BDD6525B75646655B654665B65466565",
      "exchangeDes": null,
      "codeOfTax": "00BDD6525B75646655B654665B65466565"
    }
  ]
}
```

---

## 8. Mapping giữa các trường thông tin và mẫu hóa đơn

Các trường thông tin sẽ được mapping lên mẫu hóa đơn phụ thuộc vào thiết kế chi tiết của mẫu hóa đơn đó.

> **Lưu ý:** Trong trường hợp trường thông tin không hiển thị đúng, nguyên nhân có thể do dữ liệu gửi sang chưa đúng hoặc mẫu hóa đơn thiết kế không hiển thị đúng thông tin. Kiểm tra dữ liệu trong file hóa đơn gốc (XML) tải về xem đúng chưa.

---

## 9. Kiểm tra API bằng Postman

Trước khi lập trình, các phần mềm tích hợp nên kiểm tra trước các API bằng Postman để hiểu các dữ liệu cần phải truyền vào/trả về của hệ thống.

Chi tiết xem tại:  
[https://sinvoice.viettel.vn/ho-tro/huong-dan-su-dung/35-huong-dan-su-dung-postman-goi-api-webservice-hoa-don-dien-tu](https://sinvoice.viettel.vn/ho-tro/huong-dan-su-dung/35-huong-dan-su-dung-postman-goi-api-webservice-hoa-don-dien-tu)

---

## 10. Danh sách lỗi trả về của hệ thống

Đối tượng Response mô tả trạng thái lỗi Webservice trả về và đối tượng dữ liệu Webservice trả về. Bao gồm mã lỗi và mô tả lỗi.

> **Note:** Khi phát sinh lỗi việc đầu tiên kiểm tra mã lỗi trong danh sách lỗi để nắm được tại sao lỗi và cách khắc phục.

---

## 11. Điều chỉnh hóa đơn không tồn tại

Bổ sung thêm trong `generalInvoiceInfo` hai thẻ:

| Tên trường              | Required | Mô tả |
|-------------------------|----------|-------|
| `originalInvoiceType`   | true     | `0`=Không tồn tại trên hệ thống, `1`=TT78, `2`=QĐ 1209, `3`=TT32, `4`=Giấy TT78 |
| `originalTemplateCode`  | conditional | Bắt buộc nếu `originalInvoiceType` là 1, 2, 3 hoặc 4. VD: `01GTKT0/001` hoặc `1/0224` |

### Xử lý luồng sự kiện

- Trường hợp `originalInvoiceType` không truyền hoặc truyền giá trị rỗng/`0` → không bắt buộc truyền `originalTemplateCode`, hệ thống xác thực như hiện trạng.
- Trường hợp `originalInvoiceType` truyền giá trị `1`, `2`, `3` hoặc `4` → bắt buộc truyền `originalTemplateCode`. Khi lập hóa đơn, hệ thống **không kiểm tra** tính tồn tại của hóa đơn gốc trên hệ thống.

**Ví dụ response khi truyền sai:**

```json
{
  "code": 400,
  "message": "BAD_REQUEST_ORIGINAL_INVOICE_TYPE_INVALID",
  "data": "BAD_REQUEST_ORIGINAL_INVOICE_TYPE_INVALID"
}
```

---

*Tài liệu được chuyển đổi sang Markdown từ nguồn gốc của Viettel SInvoice.*
