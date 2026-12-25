# Phase 3: Người duyệt

**Mục tiêu:** nhân viên mở một link, thấy đủ thông tin, duyệt, sửa hoặc từ chối.
**Phụ thuộc:** Phase 2. **Song song:** ∥ Task 4.2 nếu không gọi Gemini và không khởi động lại n8n giữa lượt đo. Bên trong tuần tự.
**Xong khi:** hai ticket (một `SUGGEST`, một `ESCALATE`) đi trọn vòng và có dòng trong `reviews`.

## Cách chạy phase này bằng Opus

**Trước khi chạy:** Phase 2 đã merge, Docker Desktop đang mở, Chrome có tiện ích Claude.

1. Mở terminal ở `D:\fpt\intern\pharma-ticket-triage`, chạy `claude`, gõ `/model opus`.
2. Dán prompt:

```
Dùng skill superpowers:executing-plans để thực thi
docs/superpowers/plans/phases/phase-3-nguoi-duyet.md.
Chỉ đọc: CLAUDE.md, docs/superpowers/plans/phases/00-shared.md và file phase này.
Chỉ mở spec hoặc research khi một task ghi rõ cần, hoặc khi plan chưa rõ.
Làm trên nhánh `phase-3` tách từ main.
Tốn tối đa 6 lượt Gemini. Nếu Phase 4 đang đo thì đợi lượt đo xong mới import workflow.
Tự làm hết, kể cả push và merge vào main, theo mục "Quyền và khi nào hỏi" trong
00-shared.md. Chỉ dừng hỏi tôi ở step có nhãn 👤.
Đánh dấu [x] từng step khi xong và commit theo từng task.
Xong phase: chạy lại mọi test, merge vào main, cập nhật dòng Trạng thái trong CLAUDE.md.
```

3. Bị ngắt giữa chừng: mở session mới, dán lại đúng prompt trên và thêm dòng "Làm tiếp từ step chưa đánh dấu".
4. Xong phase: gõ `/clear`, sang Phase 4 (hoặc Phase 5 nếu Phase 4 đã xong).

---

### Task 3.1: Form duyệt

**Files:** Modify `n8n/triage.template.json`; Test `tests/integration/test_review.py`

- [x] **Step 1:** Sau `Respond`, chỉ khi `mode=live`: Wait "On Form Submitted". Giới hạn chờ 7 ngày.
- [x] **Step 2:** Form hiện, theo thứ tự: đường đi và lý do bằng tiếng Việt; tóm tắt; mức gấp; ticket gốc; các đoạn chính sách kèm link. Mọi giá trị đi qua `escapeHtml`.
- [x] **Step 3:** Ô nhập: `decision` (Duyệt / Sửa / Từ chối), `final_reply` có sẵn nháp (trống khi `ESCALATE`), `note`. Lưu vào `reviews`. "Duyệt" mà nội dung khác nháp thì lưu là `edit`; "Duyệt" với ô trống thì lưu là `reject` kèm ghi chú.
- [x] **Step 4:** Test: ticket chứa `<img src=x onerror=alert(1)>` → HTML của form không có thẻ `<img` đó; `mode=eval` → `review_url` null và không có lượt chạy nào đang chờ.
- [x] **Step 5:** Đi hết hai ticket bằng trình duyệt, kiểm dòng trong `reviews`. Commit.

### Task 3.2: Danh sách chờ và lỗi

**Files:** Create `db/queue.sql`; Modify `n8n/triage.template.json`

- [x] **Step 1:** View `review_queue`: các run `live` chưa có trong `reviews`, sắp theo `ESCALATE` trước, `urgency` cao trước, cũ trước, kèm `review_url`.
- [x] **Step 2:** Kiểm: khởi động lại n8n khi có form đang chờ, form vẫn mở và gửi được.
- [x] **Step 3:** Kiểm: tắt Postgres rồi gửi ticket → webhook trả lỗi 5xx, không trả thành công giả. Bật lại thì gửi được. Commit.
