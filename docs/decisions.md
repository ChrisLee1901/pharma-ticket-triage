# Quyết định phát sinh

## 25/12/2026: kho chính sách dùng công ty hư cấu "Sàn Dược Mẫu" (Task 1.1)

**Quyết định:** toàn bộ `kb/passages.jsonl` là chính sách tự đặt cho "Sàn Dược Mẫu", một sàn dược B2B không có thật. Không đoạn nào mô tả chính sách của Buymed hay thuocsi.vn.

**Lý do:** Task 1.1 Step 1 yêu cầu đổi sang công ty hư cấu nếu điều khoản cấm diễn đạt lại.

| Trang | Kết quả đọc ngày 25/12/2026 |
|---|---|
| https://thuocsi.vn/terms-and-condition | Có điều khoản, trang không ghi ngày. Mục 3.1 cấm sao chép, chỉnh sửa, phỏng tác hoặc tạo sản phẩm phái sinh từ nội dung của sàn; cấm dùng robot, công cụ tự động hoặc cách thủ công để sao chép khi chưa có đồng ý bằng văn bản. Mục 1.1 tính cả văn bản, dữ liệu của các dịch vụ liên quan. |
| https://hotro.thuocsi.vn | Không thấy điều khoản riêng. `robots.txt` không chặn trang bài viết, nhưng đó không phải sự đồng ý bằng văn bản. Coi như thuộc phạm vi mục 1.1. |

**Việc đã xảy ra trước khi đọc được điều khoản:** subagent A đã tải các bài của `hotro.thuocsi.vn` qua API công khai và đã đọc chúng. Khi thấy mục 3.1 thì ngừng tải và xoá bản tải về; không nội dung nào được chép vào repo. Vì đã đọc, các con số trong kho được đặt khác đi có chủ ý. Danh sách chủ đề lấy từ plan; những thông lệ chung của ngành (trả hàng, COD, đặt cọc, hoá đơn) có thể vẫn giống về ý.

**Quy ước trong kho:**

- `source_url` dùng tên miền dành riêng `example.com`, nên link không mở ra bài chính sách nào.
- `article_date` là ngày hiệu lực tự đặt của tài liệu hư cấu. `retrieved_date` là ngày viết kho.
- README phải nói rõ chính sách là hư cấu, không viết "paraphrased from public help pages".

## Chỗ các tài liệu nói khác nhau

Các mâu thuẫn dưới đây do người viết kho **cài vào có chủ ý** để thử luật chuyển người. Đây không phải phát hiện từ dữ liệu thật và không được trình bày như vậy.

| Chủ đề | Hai cách ghi | Xử lý |
|---|---|---|
| Phí giao hàng (`phi-giao-hang`) | Mức cũ miễn phí từ 1.200.000đ; mức mới từ 1.500.000đ, dưới mức đó 45.000đ | Dùng mức mới, hiệu lực 01/12/2026 |
| Hạn của điểm tích luỹ (`han-diem-tich-luy`) | 12 tháng từ ngày cộng; hoặc xoá hết ngày 31/12 | Cùng ngày, không rõ bản nào đúng: `needs_human: true` |
| Hàng ký gửi hết hạn (`ky-gui-het-han`) | Sàn chịu toàn bộ; hoặc nhà thuốc chịu một nửa nếu không báo trước | Cùng ngày, không rõ bản nào đúng: `needs_human: true` |

Các mốc dễ nhầm nhưng không mâu thuẫn: báo lỗi giao hàng 7 ngày, lỗi chất lượng 21 ngày, hàng lạnh 12 giờ; hoàn tiền đơn huỷ hoặc giao thiếu 4 ngày làm việc, hoàn tiền hàng trả 10 ngày làm việc.
