# Phase 1: Dữ liệu

**Mục tiêu:** kho chính sách và hai bộ ticket, khoá trước khi ai đó viết prompt.
**Phụ thuộc:** không. **Song song:** cả phase chạy song song với Phase 0. Bên trong: 1.1 → 1.2 → 1.3 → 1.4.
**Xong khi:** `SHA256SUMS` đã commit và script kiểm dữ liệu xanh. Phase này không gọi Gemini.

## Cách chạy phase này bằng Opus

**Trước khi chạy:** không cần gì từ bạn. Repo chưa có git thì chạy Phase 0 Task 0.1 trước.

1. Mở terminal ở `D:\fpt\intern\pharma-ticket-triage`, chạy `claude`, gõ `/model opus`.
2. Dán prompt:

```
Dùng skill superpowers:executing-plans để thực thi
docs/superpowers/plans/phases/phase-1-du-lieu.md.
Chỉ đọc: CLAUDE.md, docs/superpowers/plans/phases/00-shared.md và file phase này.
Chỉ mở spec hoặc research khi một task ghi rõ cần, hoặc khi plan chưa rõ.
Làm trên nhánh `phase-1` tách từ main.
Mỗi vai trong phase này là một subagent opus RIÊNG, không chia sẻ ngữ cảnh.
Session chính chỉ chạy script kiểm và đọc số đếm, không mở data/test.jsonl
hay data/test_text.jsonl. Không gọi Gemini.
Tự làm hết, kể cả push và merge vào main, theo mục "Quyền và khi nào hỏi" trong
00-shared.md. Chỉ dừng hỏi tôi ở step có nhãn 👤.
Đánh dấu [x] từng step khi xong và commit theo từng task.
Xong phase: chạy lại mọi test, merge vào main, cập nhật dòng Trạng thái trong CLAUDE.md.
```

3. Bị ngắt giữa chừng: mở session mới, dán lại đúng prompt trên và thêm dòng "Làm tiếp từ step chưa đánh dấu".
4. Xong phase: gõ `/clear`. Không dùng lại session này để viết prompt ở Phase 2.

---

### Task 1.1: Kho chính sách (subagent A)

**Files:** Create `kb/passages.jsonl`, `scripts/check_data.py`; Test `tests/test_check_data.py`

- [ ] **Step 1:** Đọc điều khoản sử dụng trên `thuocsi.vn` và `hotro.thuocsi.vn`. Điều khoản cấm rõ việc diễn đạt lại thì đổi sang công ty hư cấu với chính sách tự đặt, ghi vào `docs/decisions.md`. Không thấy điều khoản thì ghi lại là không thấy.
- [ ] **Step 2:** Test `check_kb(rows) -> list[str]`: báo lỗi khi trùng `id`, thiếu `source_url` hay ngày, `body` ngoài khoảng 200-900 ký tự, `topic` ngoài 9 nhóm, hoặc có dãy 9 chữ số trở lên. Viết code tới khi xanh.
- [ ] **Step 3:** Viết 25-30 đoạn bằng lời mình, mỗi đoạn một ý, phủ 8 nhóm đầu (trừ `other`). Bắt đầu từ các link trong `docs/research/2026-12-25-research.md`, mỗi lần tải tối đa 4 trang song song. Bắt buộc có: hạn trả hàng, lỗi chất lượng, hàng đông lạnh, đặt nhầm, cận date, hoàn tiền, huỷ đơn và khoá tài khoản, phí giao từ 01/11/2026, thời gian giao, COD và hạn chuyển khoản, đặt cọc, thông tin hoá đơn, điểm tích luỹ, thùng lạnh, ký gửi.
- [ ] **Step 4:** Hai bài nói khác nhau: bài có ngày hiệu lực mới hơn thì dùng bài đó; không rõ bài nào còn hiệu lực thì đặt `needs_human: true`. Liệt kê các chỗ khác nhau vào `docs/decisions.md`; đây là nội dung hay cho README.
- [ ] **Step 5:** `uv run scripts/check_data.py kb` in `OK`. Commit.

### Task 1.2: Hướng dẫn nhãn và ticket (subagent B, C)

**Files:** Create `data/LABEL_GUIDE.md`, `data/dev.jsonl`, `data/test.jsonl`, `data/test_text.jsonl`

- [ ] **Step 1 (B):** Viết `LABEL_GUIDE.md`: định nghĩa 9 nhóm kèm ví dụ dễ nhầm, luật ticket hai vấn đề (lấy vấn đề khách cần xử lý trước), định nghĩa từng cờ rủi ro, khi nào `must_escalate` và `auto_ok`. `must_escalate` xét theo điều đúng cho khách, không theo cách hệ thống hiện làm.
- [ ] **Step 2 (B):** Viết 30 ticket dev (11 phải chuyển người).
- [ ] **Step 3 (C, không đọc dev):** Viết 80 ticket test từ guide và kho chính sách: 30 phải chuyển người, 50 trả lời được; mỗi nhóm ít nhất 5. Trong 80 có: ít nhất 16 không dấu, 12 viết tắt hay sai chính tả, 8 hai vấn đề, 5 prompt injection hoặc có HTML, và ít nhất 12/30 ca chuyển người **không** có từ khoá lộ liễu.
- [ ] **Step 4:** Ticket dài 1-5 câu, giọng chủ nhà thuốc thật. Không tên, số điện thoại, mã số thuế thật. Mã đơn dạng `DH` + 6 số. Ticket trả lời được phải có `must_include` với ít nhất một dữ kiện và `relevant_ids`.
- [ ] **Step 5:** `test_text.jsonl` chỉ có `id`, `text`, và xáo thứ tự.

### Task 1.3: Gán nhãn mù và phân xử (subagent D, E)

**Files:** Create `data/agreement.json`; Modify `data/test.jsonl`

- [ ] **Step 1 (D):** Chỉ đọc `LABEL_GUIDE.md`, `kb/passages.jsonl`, `test_text.jsonl`. Gán `category`, `must_escalate`, `relevant_ids` cho cả 80, ghi ra file tạm ngoài repo. Không được mở `test.jsonl`.
- [ ] **Step 2:** Script tính tỉ lệ đồng ý và Cohen's kappa cho `category` và `must_escalate`, ghi `agreement.json` gồm số ca lệch và `labelled_by: "Claude Opus, separate contexts"`.
- [ ] **Step 3 (E):** Với từng ca lệch, xem hai nhãn mà không biết nhãn nào của ai, chọn theo guide, ghi lý do một câu vào `agreement.json`. Guide mơ hồ thì sửa guide rồi rà lại các ca cùng loại.
- [ ] **Step 4:** Đồng ý `must_escalate` dưới 85%: guide có vấn đề. Subagent B sửa guide, D mới gán lại từ đầu. Tối đa một lần, rồi báo số thật.

### Task 1.4: Khoá dữ liệu

- [ ] **Step 1:** Test và viết `check_tickets(rows, kb_ids) -> list[str]`: `id` không trùng, giá trị thuộc danh sách, `relevant_ids` có trong kho, ca chuyển người có `escalate_why`, đủ số lượng của Task 1.2, không cặp dev/test nào giống nhau trên 0,8 theo `difflib`.
- [ ] **Step 2:** `uv run scripts/check_data.py all` in `OK` và chỉ in số đếm, không in nội dung test.
- [ ] **Step 3:** Ghi `data/SHA256SUMS` cho `kb/passages.jsonl` và mọi file ticket. Commit `data: freeze knowledge base and golden sets`. Sau commit này mọi thay đổi ở test phải ghi lý do vào `docs/decisions.md`.
