# Phase 4: Đo

**Mục tiêu:** số liệu thật, kiểm lại được, cho README và CV.
**Phụ thuộc:** 4.1 cần Phase 1; 4.2 trở đi cần Phase 1 và 2. **Song song:** 4.1 ∥ Phase 2. Còn lại tuần tự: 4.2 → 4.3 → 4.4.
**Xong khi:** `results/summary.json` và `results/report.md` được sinh bằng lệnh, và một subagent tính lại khớp.

## Cách chạy phase này bằng Opus

**Trước khi chạy:** Phase 1 và 2 đã merge, Docker đang mở, và **đã qua 15:00** để có hạn mức mới. 👤 Trong AI Studio, xem lại hạn mức của `gemini-3.5-flash-lite` nếu nghi đã đổi.

1. Mở terminal ở `D:\fpt\intern\pharma-ticket-triage`, chạy `claude`, gõ `/model opus`.
2. Dán prompt:

```
Dùng skill superpowers:executing-plans để thực thi
docs/superpowers/plans/phases/phase-4-do.md.
Chỉ đọc: CLAUDE.md, docs/superpowers/plans/phases/00-shared.md và file phase này.
Chỉ mở spec hoặc research khi một task ghi rõ cần, hoặc khi plan chưa rõ.
Làm trên nhánh `phase-4` tách từ main.
Không mở data/test.jsonl và data/test_text.jsonl; chỉ script được đọc.
Lượt đo dài chạy ở nền, đúng nhịp 12 lượt/phút, không tăng nhịp để nhanh hơn.
Không sửa prompt, luật hay nhãn sau khi thấy kết quả test.
Tự làm hết, kể cả push và merge vào main, theo mục "Quyền và khi nào hỏi" trong
00-shared.md. Chỉ dừng hỏi tôi ở step có nhãn 👤.
Đánh dấu [x] từng step khi xong và commit theo từng task.
Xong phase: chạy lại mọi test, merge vào main, cập nhật dòng Trạng thái trong CLAUDE.md.
```

3. Bị ngắt giữa chừng: mở session mới, dán lại đúng prompt trên và thêm dòng "Làm tiếp từ step chưa đánh dấu".
4. Xong phase: gõ `/clear`, sang Phase 5.

---

### Task 4.1: Script đo và chấm

**Files:** Create `eval/{run_eval,score,facts,baseline}.py`; Test `tests/test_{run_eval,score,facts,baseline}.py`

- [x] **Step 1:** Test `facts.contains(reply, group) -> bool`: "30.000đ", "30,000 VNĐ", "30k" đều khớp `["30.000"]`; "15 ngày" **không** khớp `["5 ngày"]`; không phân biệt hoa thường, chuẩn hoá Unicode NFC.
- [x] **Step 2:** Test `score.wilson(k, n)`: (30,30) → 0,886-1,000; (28,30) → 0,787-0,982; (72,80) → 0,815-0,948; n = 0 → `None`.
- [x] **Step 3:** Test `score.score(gold, runs)` trên 5 ticket tự viết, tính tay sẵn: accuracy, macro-F1, recall và precision chuyển người, recall@3 (chỉ ticket có `relevant_ids`), đúng dữ kiện (đủ mọi nhóm `must_include`, không có `must_not_include`; mẫu số là ticket trả lời được **và** có nháp), precision của `auto_eligible`. Ticket thiếu kết quả làm script báo lỗi, không bỏ qua.
- [x] **Step 4:** `run_eval.py --split --prompt --tag [--limit]`: tuần tự; sau mỗi ticket ngủ sao cho trung bình không quá 12 lượt/phút; gặp `error_code: "429"` thì chờ 60 giây, thử tối đa 3 lần, rồi dừng hẳn với hướng dẫn chạy tiếp; ghi từng dòng vào `results/raw/<tag>.jsonl`; chạy lại cùng `tag` thì bỏ qua ticket đã xong. Test bằng server giả: ngắt ở ticket 3/5 rồi chạy tiếp → chỉ gọi 2 ticket.
- [x] **Step 5:** Độ trễ đo ở phía script, cho lần gọi thành công, không tính thời gian ngủ.
- [x] **Step 6:** `baseline.py`: phân loại và chuyển người bằng từ khoá, viết khi chỉ xem dev và kho chính sách. Commit.

### Task 4.2: Chọn prompt trên dev

- [x] **Step 1:** Chạy ba lượt nối tiếp, mỗi lượt khoảng 4 phút: `--split dev --prompt v1 --tag dev-v1`, rồi v2, v3.
- [x] **Step 2:** Xem lỗi trên dev. Được sửa: luật JavaScript, câu tìm kiếm, và thêm **tối đa một** bản v4 nếu có lỗi rõ ràng và còn trên 250 lượt. Recall@3 dưới 90% thì xem `search_query` trước.
- [x] **Step 3:** Chọn theo luật đã chốt: recall chuyển người cao nhất → macro-F1 cao nhất → số phiên bản nhỏ hơn. Đặt `active`, ghi lý do vào `docs/decisions.md`. 30 ticket chỉ đủ để chọn, không đủ để nói bản này hơn bản kia.
- [x] **Step 4:** Commit và gắn tag `eval-freeze`.

### Task 4.3: Test một lần, độ ổn định

- [ ] **Step 1:** Kiểm `sha256sum -c data/SHA256SUMS` đạt, còn ít nhất 200 lượt (còn 130-199 thì bỏ Step 3).
- [ ] **Step 2:** `--split test --prompt <đã chọn> --tag test`, khoảng 11 phút. Lỗi hạ tầng thì chạy tiếp cùng tag. Lỗi code buộc phải sửa thì ghi vào `docs/decisions.md` và công bố rằng test đã chạy lại.
- [ ] **Step 3:** Độ ổn định: 20 ticket có sha256 của `id` nhỏ nhất, thêm hai lượt tag `rep1`, `rep2`, khoảng 6 phút. Báo tỉ lệ ticket có cùng `route` cả 3 lần và cùng `category` cả 3 lần.
- [ ] **Step 4:** Chạy baseline trên test (không tốn lượt).

### Task 4.4: Chấm nháp và báo cáo

**Files:** Create `eval/RUBRIC.md`, `results/draft_grades.jsonl`, `results/summary.json`, `results/report.md`

- [ ] **Step 1:** Viết `RUBRIC.md` trước khi xem nháp: **accept** (gửi được ngay), **edit** (đúng nhưng cần sửa lời hoặc thêm ý), **reject** (sai, thiếu ý chính hoặc gây hiểu nhầm); kèm điểm đúng và đúng trọng tâm, mỗi mục 0-2.
- [ ] **Step 2:** Subagent `opus` mới chấm 20 nháp `SUGGEST` có sha256 của `id` nhỏ nhất. Chỉ đưa ticket, nháp, các đoạn chính sách và rubric; không đưa nhãn, tên prompt hay mục đích dự án. Ít hơn 20 nháp thì chấm hết và ghi đúng số.
- [ ] **Step 3:** `score.py` sinh `summary.json` (mỗi chỉ số có `k`, `n`, `value`, `ci95`; kèm ngày, model, prompt, commit, `labelled_by`, `graded_by`) và `report.md`: bảng dev, bảng test so với baseline, ma trận nhầm lẫn, mọi ca bỏ sót chuyển người, số lần từng luật kiểm nháp chặn.
- [ ] **Step 4:** Subagent `opus` khác tính lại mọi con số chính từ `results/raw/` bằng code tự viết. Lệch thì tìm nguyên nhân trước khi đi tiếp.
- [ ] **Step 5:** Viết mục phân tích lỗi: 3-5 kiểu lỗi có ví dụ, và đề xuất cải thiện cho từng kiểu. Từ lúc này được xem test. Commit.
