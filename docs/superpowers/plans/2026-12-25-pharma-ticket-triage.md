# pharma-ticket-triage Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan phase by phase. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Workflow n8n phân loại ticket CSKH ngành dược, gợi ý trả lời có trích nguồn, chuyển ca khó cho người, kèm số đo thật để đưa vào CV.

**Architecture:** Webhook n8n gọi Gemini hai lượt, ở giữa là tìm kiếm Postgres và luật cố định viết bằng JavaScript có test. Nhân viên duyệt qua form của n8n. Script Python gọi đúng webhook đó để đo.

**Tech Stack:** n8n 3.7.6, Postgres 18, Docker Compose, Gemini 3.5 Flash-Lite (miễn phí), JavaScript, Python 3.12 + uv.

**Spec:** `../specs/2026-12-25-pharma-ticket-triage-design.md`

**Global Constraints và hợp đồng dữ liệu:** `phases/00-shared.md` (mọi task đều áp dụng).

## Prompt chung

👤 Trước lần chạy đầu, hai việc, khoảng 3 phút: mở Docker Desktop; tạo file `D:\fpt\intern\pharma-ticket-triage\.env` có một dòng `GEMINI_API_KEY=<key của bạn>`.

Mở terminal ở `D:\fpt\intern\pharma-ticket-triage`, chạy `claude`, gõ `/model opus`, dán:

```
Thực thi plan docs/superpowers/plans/2026-12-25-pharma-ticket-triage.md, bắt đầu từ step
chưa đánh dấu đầu tiên, lần lượt Phase 0 đến Phase 5. Không làm Phase 6.
Mỗi phase: làm đúng prompt trong mục "Cách chạy phase này bằng Opus" của file phase đó,
xong thì tự merge vào main và sang phase kế.
Phase 1 giao cho subagent opus như file phase ghi; bạn không mở data/test.jsonl
hay data/test_text.jsonl. Chỉ hỏi tôi ở step có nhãn 👤.
```

Bị ngắt thì mở lại và dán đúng prompt đó.

## Bản đồ phase

| Phase | Kết quả | Phụ thuộc | Song song | Ước tính Opus chạy |
|---|---|---|---|---|
| [0 Dựng nền](phases/phase-0-nen.md) | Một lệnh dựng xong; một ticket đi hết đường | — | ∥ 1 | 30 phút |
| [1 Dữ liệu](phases/phase-1-du-lieu.md) | Kho chính sách, 30 + 80 ticket đã khoá | — | ∥ 0 | 25 phút |
| [2 Lõi xử lý](phases/phase-2-loi.md) | Phân loại, tìm kiếm, luật, nháp, kiểm nháp | 0, 1.1 | 2.1 ∥ 2.2; ∥ 4.1 | 35 phút |
| [3 Người duyệt](phases/phase-3-nguoi-duyet.md) | Form duyệt, xử lý lỗi | 2 | ∥ 4.2 | 20 phút |
| [4 Đo](phases/phase-4-do.md) | Bảng số liệu trong `results/` | 4.1: 1; còn lại: 1, 2 | 4.1 ∥ 2 | 50 phút |
| [5 README và CV](phases/phase-5-cv.md) | Repo công khai, CV có số thật | 3, 4 | 5.1 ∥ 4 | 25 phút |
| **Mốc nộp CV** | | 5 | | **khoảng 3 giờ nếu chạy tuần tự** |
| [6 Nâng cấp](phases/phase-6-nang-cap.md) | Tuỳ chọn, khi còn giờ và hạn mức | 5 | — | tuỳ mục |

Thời gian là ước tính cho Opus tự chạy, gồm cả chờ Docker và nhịp gọi Gemini, chưa đo thật.

```
0 ─────┬─► 2.1 ∥ 2.2 ─► 2.3 ─► 2.4 ─┬─► 3 ────────┬─► 5 ─► nộp CV ─► (6)
1.1 ───┘                            │             │
 └─► 1.2 ─► 1.3 ─► 1.4 ─► 4.1 ──────┴─► 4.2 ─► 4.3 ┘
```

- Làm song song thì mỗi nhánh một git worktree. Chỉ một session được sửa `n8n/triage.template.json` tại một thời điểm.
- Phase 3 chạy cùng 4.2 thì Phase 3 không được gọi Gemini và không khởi động lại n8n giữa lượt đo.
- **Đo sau 15:00**, khi hạn mức ngày được đặt lại.
- **Hạn cắt:** 22:00 ngày 25/12 mà Phase 4 chưa xong thì bỏ phần độ ổn định và chấm nháp, chuyển thẳng sang Phase 5 với số đã có.

## Review Focus

Năm tình huống dễ gây hại nhất, và nơi có test:

1. Khách nói phản ứng thuốc mà không dùng từ rõ ràng ("uống xong người nổi mẩn"): phải chuyển người (Task 1.2, 2.3).
2. Gemini trả 429 hoặc JSON hỏng giữa chừng: chuyển người, không mất ticket (Task 2.4, 3.2).
3. Ticket chứa HTML hoặc lệnh cho AI: form hiện chữ thuần, không đổi đường đi (Task 2.1, 3.1).
4. Gửi trùng một ticket: không tốn thêm lượt gọi, không tạo form thứ hai (Task 2.4).
5. Nháp nêu con số không có trong chính sách ("7 ngày" thay vì "5 ngày"): bị chặn (Task 2.1).
