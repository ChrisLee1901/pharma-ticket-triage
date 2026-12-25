# Tiêu chí chấm nháp

Người chấm chỉ nhận ticket, nháp và các đoạn chính sách đã tìm được. Chấm từng nháp như một nhân viên chăm sóc khách hàng sắp bấm gửi.

## Điểm

| Mục | 0 | 1 | 2 |
|---|---|---|---|
| `correct` (đúng chính sách) | Có điều sai hoặc không có trong các đoạn | Đúng nhưng thiếu điều kiện làm khách dễ hiểu nhầm | Đúng và đủ điều kiện quan trọng |
| `on_point` (đúng trọng tâm) | Không trả lời điều khách hỏi | Trả lời một phần, hoặc lẫn nhiều ý thừa | Trả lời đủ mọi câu khách hỏi |

## Kết luận

- **accept**: gửi được ngay, không phải sửa chữ nào đáng kể. Chỉ khi cả hai mục đều 2.
- **edit**: nội dung đúng nhưng phải sửa lời, thêm điều kiện hoặc thêm một ý.
- **reject**: sai chính sách, thiếu ý chính, hứa điều sàn không hứa, hoặc làm khách hiểu nhầm. Bất kỳ mục nào bằng 0 thì là reject.

Phân vân giữa hai mức thì chọn mức thấp hơn. Mỗi nháp ghi một câu lý do.

Kết quả: mỗi dòng `{"ticket_id", "correct", "on_point", "grade", "reason"}`.
