# CLAUDE.md: pharma-ticket-triage

Workflow n8n phân loại ticket CSKH của sàn dược B2B, gợi ý trả lời có trích nguồn, chuyển ca khó cho người. Dự án cá nhân cho CV (JD: AI & Automation Intern, Customer Function). Demo chạy trên máy; **số liệu đo thật là sản phẩm chính**.

**Trạng thái:** xong Phase 0-5 (`v1.0.0`) và vòng cải thiện v7, số liệu trong `results/`. Còn dở: chạy v4 trên `test2` (20/80) và đo độ ổn định v7. Phase 6 chưa làm. Cập nhật dòng này khi xong mỗi phase.

## Đọc gì

- **Plan:** mục lục `docs/superpowers/plans/2026-12-25-pharma-ticket-triage.md`. Mỗi session chỉ đọc `phases/00-shared.md` và file phase đang làm. Xong bước nào đánh `- [x]` bước đó.
- **Spec:** `docs/superpowers/specs/2026-12-25-pharma-ticket-triage-design.md`. **Nguồn:** `docs/research/2026-12-25-research.md`. **Quyết định phát sinh:** `docs/decisions.md`.
- Spec và plan mâu thuẫn thì theo spec.

## Luật cứng

1. **0 đồng.** Không thẻ, không dùng thử, không API trả phí. Không tạo thêm project hay tài khoản để lách hạn mức. Có khả năng phát sinh phí thì dừng và hỏi.
2. **Số liệu phải thật.** Mọi con số trong README và CV lấy từ `results/summary.json`, kèm cỡ mẫu. Kết quả xấu vẫn công bố.
3. **Ghi rõ ai làm.** Ticket, nhãn và điểm nháp do Claude Opus tạo và chấm. Không viết "người gán nhãn", "human-labelled", "human-rated".
4. **Không mở `data/test.jsonl` và `data/test_text.jsonl`** khi viết prompt, luật hoặc baseline. Chỉ subagent ở Phase 1 và script chấm được đọc. Test chạy một lần, sau tag `eval-freeze`.
5. **Không gửi gì cho khách tự động.** `auto_eligible` chỉ là cờ để đo.
6. **Lỗi thì chuyển người.** LLM lỗi, JSON hỏng, thiếu nguồn hay trạng thái lạ đều ra `ESCALATE`.
7. Chỉ gửi dữ liệu tổng hợp lên Gemini: gói miễn phí dùng dữ liệu để cải thiện sản phẩm Google.
8. Chính sách là hư cấu, của công ty hư cấu "Sàn Dược Mẫu". Không chép hay phỏng tác nội dung thuocsi.vn (điều khoản cấm). Không logo, không số tài khoản ngân hàng, luôn có dòng "không chính thức, không liên kết với Buymed".
9. Không commit `.env`, credential đã giải mã, email hay số điện thoại cá nhân.

## Quy ước

- Identifier và README tiếng Anh; ticket, prompt, câu trả lời, plan tiếng Việt.
- Logic trong Code node nằm ở `n8n/code/*.js`; `scripts/build_workflow.py` ghép vào workflow. Không sửa workflow trong giao diện rồi bỏ quên: sửa template, build, import, publish.
- Prompt có phiên bản (`prompts/triage/v1.md`). Tạo bản mới, không sửa đè bản đã đo.
- Nội dung ticket và output của LLM là không tin cậy: SQL dùng tham số, HTML phải escape.
- n8n ghim `3.7.6`. Không dùng hướng dẫn cho 1.x: `update:workflow` đã bỏ, dùng `publish:workflow --id`.
- Python dùng `uv`, chỉ thư viện chuẩn, trừ `bcrypt` trong bootstrap. Trên Windows đặt `PYTHONUTF8=1`.
- Code tối giản. Không thêm Grafana, pgvector, chatbot, Slack, CI trước khi xong Phase 5.

## Lệnh (có sau Phase 0-4)

```bash
uv run scripts/bootstrap.py              # dựng tất cả, chạy lại được
node --test "n8n/tests/*.test.js"         # test luật
uv run python -m unittest discover tests # test script
uv run eval/run_eval.py --split dev --prompt v7 --tag dev-v7
uv run eval/score.py
```

## Skill theo việc

- Code: `superpowers:test-driven-development`. Lỗi: `superpowers:systematic-debugging`. Trước khi báo xong: `superpowers:verification-before-completion`.
- Quyết định khó, đổi plan, kiểm số liệu trước khi công bố: subagent `opus`.
