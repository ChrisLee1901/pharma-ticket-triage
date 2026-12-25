# Ràng buộc và hợp đồng chung

## Ràng buộc

- 0 đồng, không thẻ. Model `gemini-3.5-flash-lite`, `temperature: 0`.
- n8n `3.7.6`, `postgres:18`, Python 3.12. Cổng chỉ mở ở `127.0.0.1`: n8n 5678, Postgres 5433.
- Hạn mức Gemini: 15 lượt/phút, 500 lượt/ngày, đặt lại 15:00 giờ Việt Nam. Dự án chạy tối đa **12 lượt/phút**.
- Unit test không gọi mạng. Test cần n8n đặt trong `tests/integration/` và không nằm trong lệnh test mặc định.

## Ngân sách lượt gọi (từ 15:00 ngày 25/12)

| Việc | Lượt |
|---|---|
| Sửa lỗi, thử tay | 50 |
| Dev: 30 ticket × 3 prompt | khoảng 144 |
| Test: 80 ticket × 1 | khoảng 130 |
| Độ ổn định: 20 ticket × 2 lần thêm | khoảng 64 |
| **Tổng** | **khoảng 388, dư 112** |

Trước mỗi lượt đo, đếm số lượt đã dùng từ bảng `triage_runs`. Còn dưới 130 lượt mà chưa chạy test thì dừng mọi việc khác dùng Gemini.

## Quyền và khi nào hỏi

Người dùng cho phép ngày 25/12/2026, chỉ cho repo này: tạo repo GitHub **public** `pharma-ticket-triage`, commit, push, merge vào `main`, gắn tag.

- Trước mỗi lần push: test xanh và `uv run scripts/scan_public.py` sạch.
- Commit bằng email noreply của GitHub, đặt trong git config của repo.
- Không force-push `main`, không xoá repo.

**Chỉ hỏi khi:** cần đăng nhập hoặc key; có khả năng phát sinh phí; phải phá luật cứng trong `CLAUDE.md`. Còn lại giao subagent `opus` quyết rồi ghi vào `docs/decisions.md`.

## Cây file

```
docker-compose.yml  .env.example  .gitignore  README.md  LICENSE (MIT)
db/schema.sql
kb/passages.jsonl
prompts/{triage,draft}/v{1,2,3}.md
n8n/triage.template.json          nguồn của workflow, có chỗ chèn code
n8n/workflows/triage.json         sinh ra, có commit để người khác import
n8n/code/{gemini,route,check_draft,html}.js
n8n/tests/*.test.js
scripts/{bootstrap,build_workflow,seed,scan_public}.py
data/{LABEL_GUIDE.md,dev.jsonl,test_text.jsonl,test.jsonl,SHA256SUMS,agreement.json}
eval/{run_eval,score,baseline,facts}.py
results/{raw/,summary.json,report.md}
tests/  tests/integration/
```

## Giá trị cố định

- `category`: `account`, `product`, `order`, `return_refund`, `promotion`, `payment_invoice`, `consignment`, `shipping`, `other`
- `urgency`: `low`, `normal`, `high`
- `risk_flags`: `medical_advice`, `adverse_reaction`, `legal_threat`, `money_dispute`, `account_locked`, `human_request`, `prompt_injection`
- `route`: `SUGGEST`, `ESCALATE`
- `reasons`: `risk:<flag>`, `needs_account_data`, `no_passage`, `kb_needs_human`, `llm_error`, `cannot_answer`, `bad_citation`, `ungrounded_number`

`money_dispute` là tranh chấp số tiền cụ thể (hoàn thiếu, trừ sai). Hỏi quy định hoàn tiền thì không phải.

## Hợp đồng

**Webhook** `POST http://localhost:5678/webhook/ticket`

```
vào:  {ticket_id, text (1-4000 ký tự), mode: "live"|"eval", prompt_version?: "v1".., run_tag?}
ra:   {run_id, ticket_id, run_tag, prompt_version, category, urgency, summary, risk_flags,
       needs_account_data, search_query, passage_ids, route, reasons, reply|null, cited_ids,
       auto_eligible, llm_calls, tokens_in, tokens_out, error_code|null, review_url|null}
sai đầu vào: HTTP 400 {error}
```

`mode=live` luôn dùng `run_tag="live"` và prompt đang `active`. Cặp (`ticket_id`, `run_tag`) đã có kết quả thì trả lại kết quả cũ, trừ khi kết quả cũ có `llm_error`: khi đó chạy lại và ghi đè.

**LLM 1:** `{category, urgency, summary, risk_flags[], needs_account_data, search_query}`
**LLM 2:** `{can_answer, reply, cited_ids[]}`

**JavaScript** (hàm thuần, không `require`):

```
parseGemini(httpItem)  -> {ok, data|null, tokensIn, tokensOut, errorCode|null}
routeTicket({triage, passages}) -> {route, reasons}          // triage null nghĩa là LLM lỗi
checkDraft({ticketText, passages, draft}) -> {route, reasons, autoEligible}
escapeHtml(s) -> string
```

`autoEligible` = route `SUGGEST` và `urgency` khác `high`; `checkDraft` nhận thêm `urgency`.

**Bảng:** `kb_passages`, `prompts`, `triage_runs`, `reviews` (định nghĩa ở Task 0.2).

**Một dòng trong `kb/passages.jsonl`:** `{id: "KB-01", topic, title, body, source_url, article_date, retrieved_date, needs_human}`

**Một dòng trong `data/*.jsonl`:** `{id, text, category, must_escalate, escalate_why|null, relevant_ids[], must_include[], must_not_include[], auto_ok, tags[]}`. `must_include` là danh sách nhóm; mỗi nhóm là các cách viết chấp nhận được, ví dụ `[["5 ngày"],["30.000","30k"]]`. `test_text.jsonl` chỉ có `{id, text}`.
