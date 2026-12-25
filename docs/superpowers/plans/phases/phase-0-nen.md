# Phase 0: Dựng nền và thử đường đi

**Mục tiêu:** một lệnh dựng xong n8n và Postgres, và một ticket đi hết: webhook → Gemini → Postgres → form → lưu.
**Phụ thuộc:** không. **Song song:** cả phase này chạy song song với Phase 1. Bên trong làm tuần tự.
**Xong khi:** xoá hết volume của dự án rồi chạy lại `bootstrap.py` vẫn đạt Task 0.4.

## Cách chạy phase này bằng Opus

**Trước khi chạy:** 👤 mở Docker Desktop, và tạo `.env` ở gốc repo có dòng `GEMINI_API_KEY=<key>`. Không cần phase nào xong trước.

1. Mở terminal ở `D:\fpt\intern\pharma-ticket-triage`, chạy `claude`, gõ `/model opus`.
2. Dán prompt:

```
Dùng skill superpowers:executing-plans để thực thi
docs/superpowers/plans/phases/phase-0-nen.md.
Chỉ đọc: CLAUDE.md, docs/superpowers/plans/phases/00-shared.md và file phase này.
Chỉ mở spec hoặc research khi một task ghi rõ cần, hoặc khi plan chưa rõ.
Làm trên nhánh `phase-0` tách từ main.
Nếu thư mục chưa có git: chạy `git init -b main`, tạo .gitignore (có .env) TRƯỚC, kiểm
`git status` không thấy .env, commit tài liệu hiện có vào main rồi mới tạo nhánh.
Phase này tốn tối đa 15 lượt Gemini.
Tự làm hết, kể cả push và merge vào main, theo mục "Quyền và khi nào hỏi" trong
00-shared.md. Chỉ dừng hỏi tôi ở step có nhãn 👤.
Đánh dấu [x] từng step khi xong và commit theo từng task.
Xong phase: chạy lại mọi test, merge vào main, cập nhật dòng Trạng thái trong CLAUDE.md.
```

3. Bị ngắt giữa chừng: mở session mới, dán lại đúng prompt trên và thêm dòng "Làm tiếp từ step chưa đánh dấu".
4. Xong phase: gõ `/clear`, chuyển sang Phase 2 nếu Phase 1 đã xong.

---

### Task 0.1: Repo và Compose

**Files:** Create `.gitignore`, `.env.example`, `LICENSE`, `docker-compose.yml`, `scripts/scan_public.py`; Test `tests/test_scan_public.py`

- [ ] **Step 1:** `.gitignore` gồm `.env`, `.venv/`, `__pycache__/`, `graphify-out/`, `*.decrypted.json`. Kiểm `git check-ignore .env` in ra `.env`.
- [ ] **Step 2:** Viết `docker-compose.yml`:
  - `postgres:18`, volume riêng, healthcheck `pg_isready`, `127.0.0.1:5433:5432`, hai database `n8n` và `app`.
  - `docker.n8n.io/n8nio/n8n:3.7.6`, `127.0.0.1:5678:5678`, mount `./n8n/workflows:/files:ro`, chờ Postgres khoẻ.
  - Biến n8n: `DB_TYPE=postgresdb`, `DB_POSTGRESDB_*`, `N8N_ENCRYPTION_KEY`, `N8N_WEBHOOK_URL=http://localhost:5678/`, `GENERIC_TIMEZONE=Asia/Ho_Chi_Minh`, `N8N_DIAGNOSTICS_ENABLED=false`, `N8N_INSTANCE_OWNER_MANAGED_BY_ENV=true` cùng `_EMAIL=owner@example.com`, `_FIRST_NAME`, `_LAST_NAME`, `_PASSWORD_HASH`.
- [ ] **Step 3:** Viết test cho `scan(paths) -> list[str]` của `scan_public.py`: bắt được chuỗi dạng key Google (`AIza` + 35 ký tự), mọi giá trị dài từ 8 ký tự trong `.env`, dãy 9-15 chữ số trong `kb/`, `data/`, `docs/`, địa chỉ email khác `example.com`; file sạch trả danh sách rỗng. Chạy thấy đỏ, viết code, chạy thấy xanh.
- [ ] **Step 4:** `docker compose config -q` không lỗi. Commit `chore: compose stack and public scan`.

Script chỉ quét file do git theo dõi hoặc sắp commit. Hotline `1800 2038` không bị báo.

### Task 0.2: Bảng dữ liệu

**Files:** Create `db/schema.sql`

- [ ] **Step 1:** Viết schema, chạy lại nhiều lần không lỗi:
  - `CREATE EXTENSION IF NOT EXISTS unaccent`.
  - `kb_passages(id text PK, topic, title, body, source_url text, article_date date, retrieved_date date, needs_human bool, tsv tsvector)` và index GIN trên `tsv`.
  - `prompts(stage text, version text, body text, sha256 text, active bool, PK(stage, version))`.
  - `triage_runs(run_id uuid PK default gen_random_uuid(), ticket_id, run_tag, mode, ticket_text, …mọi trường đầu ra của webhook, latency_ms int, created_at timestamptz, UNIQUE(ticket_id, run_tag))`; mảng lưu `jsonb`.
  - `reviews(run_id uuid PK references triage_runs, decision text check in ('approve','edit','reject'), final_reply text, note text, created_at)`.
- [ ] **Step 2:** Chạy hai lần liên tiếp bằng `psql -v ON_ERROR_STOP=1`, cả hai lần mã thoát 0. Commit.

### Task 0.3: Bootstrap một lệnh

**Files:** Create `scripts/bootstrap.py`, `scripts/build_workflow.py`; Test `tests/test_build_workflow.py`, `tests/test_bootstrap.py`

**Interfaces:** Produces `ensure_env(path) -> dict`, `build(template: str, code_dir: Path) -> str`.

- [ ] **Step 1:** Test `ensure_env`: giữ nguyên `GEMINI_API_KEY` và mọi giá trị đã có; sinh các secret còn thiếu; hash bcrypt được bọc nháy đơn để Compose không hiểu nhầm `$`; thiếu `GEMINI_API_KEY` thì thoát với thông báo nêu đúng file và dòng cần thêm.
- [ ] **Step 2:** Test `build`: thay chỗ chèn `__CODE:route.js__` bằng nội dung file đã escape đúng JSON; kết quả đọc được bằng `json.loads`; tên file không tồn tại thì báo lỗi.
- [ ] **Step 3:** Viết code tới khi xanh. `bootstrap.py` khai báo `bcrypt` theo PEP 723 và làm lần lượt: kiểm Docker đang chạy → `ensure_env` → `docker compose up -d --wait` → schema → build workflow → import credential → import workflow → publish → chờ webhook trả 400 cho body rỗng (tối đa 60 giây).
- [ ] **Step 4:** Import credential: đưa JSON qua stdin vào `/tmp` trong container, chạy `n8n import:credentials --input=…`, luôn xoá file sau đó, và **báo lỗi nếu log thiếu "Successfully imported 2 credentials"** vì lệnh có thể thoát 0 khi hỏng. Dạng dữ liệu:

```json
[{"id":"pgtriage","name":"App Postgres","type":"postgres","data":{"host":"postgres","port":5432,"database":"app","user":"…","password":"…","ssl":"disable"}},
 {"id":"gemini","name":"Gemini","type":"googlePalmApi","data":{"host":"https://generativelanguage.googleapis.com","apiKey":"…"}}]
```

- [ ] **Step 5:** Workflow có `id` cố định `triagemain000001`. Sau mỗi lần import phải `publish:workflow --id=triagemain000001`. Commit.

### Task 0.4: Thử cả đường đi

**Files:** Create `n8n/triage.template.json`, `tests/integration/test_spike.py`

- [ ] **Step 1:** Workflow tối thiểu: Webhook (Respond bằng node riêng) → HTTP Request tới `https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent` bằng credential `googlePalmApi`, có `responseMimeType: application/json` và `responseSchema` → Postgres insert → Respond kèm `review_url` → Wait "On Form Submitted" → Postgres insert `reviews`.
- [ ] **Step 2:** `test_spike.py` gửi một ticket, kiểm HTTP 200, `category` thuộc danh sách, có một dòng trong `triage_runs`, và `review_url` mở ra HTTP 200.
- [ ] **Step 3:** Mở `review_url` bằng trình duyệt (claude-in-chrome), kiểm ô trả lời có sẵn nội dung và sửa được, bấm gửi, kiểm có dòng trong `reviews`.
- [ ] **Step 4:** Export workflow đang chạy và so với template; đưa các trường n8n tự thêm mà cần thiết vào template.
- [ ] **Step 5:** `docker compose down -v` (chỉ volume của dự án này, lúc này chỉ có dữ liệu thử), chạy lại `bootstrap.py` và `test_spike.py`. Phải đạt. Commit, tạo repo GitHub, quét, push.

**Nếu bí quá 30 phút ở Step 1:** dựng luồng này trong giao diện n8n qua trình duyệt, export JSON rồi dùng bản đó làm template. Form Wait không chạy thì thay bằng workflow thứ hai dùng Form Trigger nhận `run_id`. Ghi vào `docs/decisions.md`.
