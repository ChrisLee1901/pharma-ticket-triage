# Phase 6: Nâng cấp (tuỳ chọn)

**Mục tiêu:** tăng giá trị khi còn giờ và hạn mức. **Không** bắt đầu trước khi xong Phase 5.
**Phụ thuộc:** Phase 5. **Song song:** các task độc lập, trừ 6.3 và 6.4 cùng sửa workflow nên làm tuần tự.
**Xong khi:** mỗi task tự hoàn chỉnh; dừng sau task nào cũng được.

## Cách chạy phase này bằng Opus

**Trước khi chạy:** Phase 5 đã xong và CV đã có bản nộp được.

1. Mở terminal ở `D:\fpt\intern\pharma-ticket-triage`, chạy `claude`, gõ `/model opus`.
2. Dán prompt:

```
Dùng skill superpowers:executing-plans để thực thi
docs/superpowers/plans/phases/phase-6-nang-cap.md.
Chỉ đọc: CLAUDE.md, docs/superpowers/plans/phases/00-shared.md và file phase này.
Chỉ mở spec hoặc research khi một task ghi rõ cần, hoặc khi plan chưa rõ.
Làm trên nhánh `phase-6` tách từ main.
Làm lần lượt từ trên xuống, dừng khi hết giờ hoặc hết hạn mức.
Không làm hỏng bản v1.0.0; số liệu cũ giữ nguyên, số mới ghi thành dòng riêng.
Tự làm hết, kể cả push và merge vào main, theo mục "Quyền và khi nào hỏi" trong
00-shared.md. Chỉ dừng hỏi tôi ở step có nhãn 👤.
Đánh dấu [x] từng step khi xong và commit theo từng task.
Xong phase: chạy lại mọi test, merge vào main, cập nhật dòng Trạng thái trong CLAUDE.md.
```

3. Bị ngắt giữa chừng: mở session mới, dán lại đúng prompt trên và thêm dòng "Làm tiếp từ step chưa đánh dấu".
4. Xong phase: cập nhật README, push, tag bản mới.

---

### Task 6.1: Chạy v1 trên test

- [ ] Còn ít nhất 130 lượt trong ngày thì chạy `--split test --prompt v1 --tag test-v1` (khoảng 11 phút). Không dùng kết quả để đổi bản đang `active`.
- [ ] Báo chênh lệch theo cặp giữa v1 và bản đã chọn, kèm McNemar chính xác. Không có ý nghĩa thống kê thì nói rõ.

### Task 6.2: GIF demo

- [ ] Quay một ticket `SUGGEST` và một `ESCALATE` từ lúc gửi tới lúc duyệt, dưới 30 giây, dưới 8 MB. Đặt ngay dưới câu mô tả trong README.

### Task 6.3: Nhận ticket bằng form

- [ ] Workflow thứ hai dùng Form Trigger để người xem demo tự gõ ticket, gọi webhook chính, hiện kết quả và link duyệt.

### Task 6.4: Workflow báo lỗi

- [ ] Error Trigger ghi lỗi vào bảng `workflow_errors`. Test bằng một lỗi cố ý.

### Task 6.5: Tìm kiếm bằng embedding

- [ ] Chỉ làm khi recall@3 trên dev dưới 90%, hoặc khi đã xong mọi mục trên. Đọc hạn mức embedding miễn phí trong AI Studio trước.
- [ ] Thêm pgvector, đo recall@3 của full-text, vector và kết hợp trên dev, chọn trên dev, báo cả ba.
