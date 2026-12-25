# Phase 5: README, công khai và CV

**Mục tiêu:** nhà tuyển dụng hiểu dự án trong một phút; CV có số thật.
**Phụ thuộc:** Phase 3 và 4. **Song song:** khung README (5.1 Step 1) làm được từ khi xong Phase 2. 5.1 ∥ 5.2, rồi 5.3.
**Xong khi:** repo public chạy được từ bản clone mới, và có file CV PDF để bạn duyệt.

## Cách chạy phase này bằng Opus

**Trước khi chạy:** Phase 3 và 4 đã merge. Docker đang mở.

1. Mở terminal ở `D:\fpt\intern\pharma-ticket-triage`, chạy `claude`, gõ `/model opus`.
2. Dán prompt:

```
Dùng skill superpowers:executing-plans để thực thi
docs/superpowers/plans/phases/phase-5-cv.md.
Chỉ đọc: CLAUDE.md, docs/superpowers/plans/phases/00-shared.md và file phase này.
Chỉ mở spec hoặc research khi một task ghi rõ cần, hoặc khi plan chưa rõ.
Làm trên nhánh `phase-5` tách từ main.
Mọi con số trong README và CV phải lấy từ results/summary.json.
Không ghi đè file CV nào đang có. Không gửi CV đi đâu.
Tự làm hết, kể cả push và merge vào main, theo mục "Quyền và khi nào hỏi" trong
00-shared.md. Chỉ dừng hỏi tôi ở step có nhãn 👤.
Đánh dấu [x] từng step khi xong và commit theo từng task.
Xong phase: chạy lại mọi test, merge vào main, cập nhật dòng Trạng thái trong CLAUDE.md.
```

3. Bị ngắt giữa chừng: mở session mới, dán lại đúng prompt trên và thêm dòng "Làm tiếp từ step chưa đánh dấu".
4. Xong phase: đọc CV, kiểm link, rồi tự nộp.

---

### Task 5.1: README

**Files:** Create `README.md`, `docs/images/*.png`; Test `tests/test_readme_numbers.py`

- [ ] **Step 1:** Thứ tự: một câu mô tả → ảnh canvas → bảng kết quả → sơ đồ Mermaid → chạy thử → cách đo → Limitations → What I would do next. Tiếng Anh, có đoạn tóm tắt tiếng Việt.
- [ ] **Step 2:** Dòng thứ hai: "Unofficial demo, not affiliated with Buymed. Policies are paraphrased from public help pages (dates per passage) and may be outdated."
- [ ] **Step 3:** Ảnh: canvas n8n, form duyệt `SUGGEST`, form `ESCALATE`. Chụp bằng Playwright, mật khẩu đọc từ `.env`; ảnh không có email, key hay token trong thanh địa chỉ.
- [ ] **Step 4:** Limitations phải nói: ticket tổng hợp do AI viết; nhãn và điểm nháp do Claude Opus, chưa có người kiểm; cỡ mẫu và khoảng tin cậy; một model, một lần đo; độ trễ trên máy cá nhân với API miễn phí.
- [ ] **Step 5:** Test đối chiếu: mỗi số trong bảng README khớp `summary.json`. Commit.

### Task 5.2: Kiểm từ bản clone mới

- [ ] **Step 1:** Clone vào thư mục tạm, chép `.env` chỉ gồm `GEMINI_API_KEY`, đổi tên project Compose và cổng để không đụng bản đang chạy, làm đúng README. Tốn tối đa 5 lượt gọi. Dọn container và volume của bản thử.
- [ ] **Step 2:** `scan_public.py` sạch trên toàn bộ lịch sử git. Có secret trong lịch sử thì dừng, 👤 thu hồi key trước khi làm gì khác.
- [ ] **Step 3:** Subagent `opus` đọc repo như nhà tuyển dụng, chỉ ra chỗ khó hiểu hoặc nói quá. Sửa. Push, đặt mô tả và topics cho repo, tag `v1.0.0`.

### Task 5.3: CV

**Files:** Create `C:\Users\ADMIN\Desktop\cv_build\build_cv_buymed.py`, `C:\Users\ADMIN\Desktop\cv_build\buymed\LeNguyenThienDanh_Buymed_AI_Automation_Intern.pdf`

- [ ] **Step 1:** Chép `build_cv_goldenowl.py` thành file mới. Đặt dự án này đầu mục Projects; thêm vào Skills "Workflow automation: n8n (self-hosted), human-in-the-loop workflows". Chỉnh Summary theo JD, giữ nguyên mọi sự thật khác.
- [ ] **Step 2:** Ba gạch đầu dòng, số lấy từ `summary.json`:
  1. Làm gì: n8n + Postgres workflow, phân loại, nháp có trích nguồn, chuyển người, form duyệt; Docker một lệnh.
  2. Prompt engineering và an toàn: các bản prompt so trên dev; luật cố định chặn nháp trích sai nguồn hoặc nêu số không có căn cứ.
  3. Kết quả: "On 80 held-out **synthetic** Vietnamese tickets: …" gồm accuracy so với baseline, recall **cùng** precision chuyển người, p50. Chọn số quan trọng nhất, không chọn số đẹp nhất.
- [ ] **Step 3:** Quá một trang thì rút gọn dự án ít liên quan JD nhất, không giảm cỡ chữ dưới 9,5. Xuất PDF, xem ảnh từng trang, kiểm các link mở được.
- [ ] **Step 4:** Viết `docs/interview-notes.md` (không commit, thêm vào `.gitignore`): 8 câu dễ bị hỏi và câu trả lời ngắn, gồm "vì sao không để AI tự trả lời", "nhãn do AI gán thì tin được tới đâu", "đưa vào hệ thống thật cần gì".
- [ ] **Step 5:** 👤 Đọc CV và notes, tự nộp.
