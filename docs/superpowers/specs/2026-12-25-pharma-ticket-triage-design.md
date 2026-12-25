# Thiết kế: pharma-ticket-triage

## Mục đích

Một repo để đưa vào CV ứng tuyển AI & Automation Intern (Customer Function) tại Buymed, nộp sáng 26/12/2026. CV hiện thiếu n8n, tự động hoá quy trình, người duyệt trong vòng lặp và nghiệp vụ CSKH; dự án này lấp đúng chỗ đó.

**Thành công:** người lạ clone repo, dán key, chạy một lệnh là có demo; README có bảng số đo thật và phần hạn chế; CV có 3 gạch đầu dòng dùng số đó.

**Không làm:** hosting, gửi trả lời tự động, tích hợp hệ thống thật, chatbot, giao diện riêng.
**Coi như hỏng nếu:** số liệu bịa hoặc nói quá, lộ secret, phát sinh phí, hoặc trông như sản phẩm chính thức của Buymed.

## JD và phần đáp ứng

| JD | Trong dự án |
|---|---|
| Ticket classification, intelligent routing | LLM phân loại 9 nhóm, luật cố định chọn đường đi |
| Automated response suggestions, knowledge retrieval, RAG | Nháp chỉ dựa trên đoạn chính sách tìm được, có mã nguồn |
| Conversation summarization | Tóm tắt một câu cho nhân viên |
| Automated handling of common inquiries | Cờ `auto_eligible` và độ chính xác của cờ |
| Evaluate accuracy, relevance, consistency | Accuracy/F1 và đúng dữ kiện; recall@3; chạy lặp 3 lần |
| Document results, limitations, improvements | `results/`, mục Limitations trong README |
| n8n, prompt engineering, Python, SQL, API | n8n, 3 phiên bản prompt, script eval, Postgres, Gemini API |

## Các hướng đã cân nhắc

1. **n8n + Postgres, luật cố định giữa hai lượt LLM (đã chọn).** Kiểm được bằng test, dễ giải thích. Đổi lại phải tự viết luật.
2. **n8n AI Agent tự gọi công cụ.** Nhiều node AI đẹp mắt, nhưng tốn nhiều lượt gọi hơn và khó đo vì sao chuyển người.
3. **FastAPI làm lõi, n8n chỉ nhận ticket.** Dễ test nhất, nhưng n8n thành phụ trong khi JD hỏi n8n.

## Luồng

```
POST /webhook/ticket
 → kiểm đầu vào → lưu (một lần cho mỗi ticket_id + run_tag)
 → LLM 1 Triage: category, urgency, summary, risk_flags, needs_account_data, search_query
 → tìm chính sách (Postgres full-text, OR, top 3)
 → Router (luật)
     ├─ ESCALATE ─────────────────────────────┐
     └─ LLM 2 Draft → kiểm nháp ─ hỏng ──────►│
                          └─ đạt: SUGGEST ────┤
 → lưu kết quả → trả lời webhook ◄────────────┘
 → live: form cho nhân viên (duyệt / sửa / từ chối) → lưu quyết định
   eval: dừng tại đây
```

**Chuyển người khi:** có cờ rủi ro; cần tra dữ liệu tài khoản hay đơn cụ thể; không tìm được đoạn nào; đoạn đứng đầu đánh dấu `needs_human`; LLM lỗi; LLM 2 nói không đủ căn cứ; nháp trích mã không có trong kết quả tìm; nháp có con số không nằm trong đoạn trích hay trong ticket.

Không dùng độ tự tin do LLM tự khai làm điều kiện, vì số này thường không đáng tin.

## Công nghệ

- n8n 3.7.6 và Postgres 18 qua Docker Compose, cổng chỉ mở ở `127.0.0.1`.
- `gemini-3.5-flash-lite` bản miễn phí, gọi bằng HTTP Request node với `responseSchema`. Node Gemini Chat Model của n8n không gửi schema và không trả số token.
- Full-text `simple` + `unaccent`, nối từ bằng OR. pgvector chỉ là phần nâng cấp.

## Đo lường

- **Dữ liệu:** 25-30 đoạn chính sách; dev 30 ticket; test 80 ticket (30 phải chuyển người, 50 trả lời được). Có ca không dấu, sai chính tả, hai vấn đề, rủi ro nói gián tiếp, prompt injection.
- **Chọn prompt** trên dev theo thứ tự: recall chuyển người, rồi macro-F1, rồi số phiên bản nhỏ hơn. Test chạy một lần.
- **Chỉ số:** accuracy và macro-F1 phân loại; recall, precision chuyển người và tỉ lệ chuyển; recall@3; đúng dữ kiện chính sách; số lần luật kiểm nháp chặn; độ chính xác `auto_eligible`; độ ổn định qua 3 lần; p50/p95; token. Tỉ lệ kèm khoảng Wilson 95%.
- **Mốc so sánh:** luật từ khoá, viết khi chỉ xem dev.
- **Chấm nháp:** 20 nháp, rubric cố định, Opus chấm mù phiên bản.

## Ai làm phần kiểm

Người dùng quyết định ngày 25/12/2026: Opus làm và Opus chấm toàn bộ. Để giảm thiên lệch, mỗi vai là một subagent với ngữ cảnh riêng: viết ticket, gán nhãn mù, phân xử, chấm nháp. Hạn chế còn lại phải công bố: cùng một model nên lỗi có thể giống nhau, và chưa có người thật kiểm.

## Rủi ro

| Rủi ro | Cách giảm |
|---|---|
| Workflow JSON viết tay bị hỏng | Phase 0 thử sớm cả đường đi; thêm node từng bước |
| Hết 500 lượt/ngày | Nhịp 12 lượt/phút, chạy tiếp được, giữ 130 lượt cho test |
| Số đẹp nhưng vô nghĩa | Test khoá trước, ca rủi ro gián tiếp, precision đi cùng recall |
| Lộ secret, số tài khoản | Quét trước mỗi lần push |
| Chính sách cũ hoặc bị hiểu là chính thức | Ghi ngày, link, dòng không chính thức |
