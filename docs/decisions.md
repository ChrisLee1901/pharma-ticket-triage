# Quyết định phát sinh

## 25/12/2026: kho chính sách dùng công ty hư cấu "Sàn Dược Mẫu" (Task 1.1)

**Quyết định:** toàn bộ `kb/passages.jsonl` là chính sách tự đặt cho "Sàn Dược Mẫu", một sàn dược B2B không có thật. Không đoạn nào mô tả chính sách của Buymed hay thuocsi.vn.

**Lý do:** Task 1.1 Step 1 yêu cầu đổi sang công ty hư cấu nếu điều khoản cấm diễn đạt lại.

| Trang | Kết quả đọc ngày 25/12/2026 |
|---|---|
| https://thuocsi.vn/terms-and-condition | Có điều khoản, trang không ghi ngày. Mục 3.1 cấm sao chép, chỉnh sửa, phỏng tác hoặc tạo sản phẩm phái sinh từ nội dung của sàn; cấm dùng robot, công cụ tự động hoặc cách thủ công để sao chép khi chưa có đồng ý bằng văn bản. Mục 1.1 tính cả văn bản, dữ liệu của các dịch vụ liên quan. |
| https://hotro.thuocsi.vn | Không thấy điều khoản riêng. `robots.txt` không chặn trang bài viết, nhưng đó không phải sự đồng ý bằng văn bản. Coi như thuộc phạm vi mục 1.1. |

**Việc đã xảy ra trước khi đọc được điều khoản:** subagent A đã tải các bài của `hotro.thuocsi.vn` qua API công khai và đã đọc chúng. Khi thấy mục 3.1 thì ngừng tải và xoá bản tải về; không nội dung nào được chép vào repo. Vì đã đọc, các con số trong kho được đặt khác đi có chủ ý. Danh sách chủ đề lấy từ plan; những thông lệ chung của ngành (trả hàng, COD, đặt cọc, hoá đơn) có thể vẫn giống về ý.

**Quy ước trong kho:**

- `source_url` dùng tên miền dành riêng `example.com`, nên link không mở ra bài chính sách nào.
- `article_date` là ngày hiệu lực tự đặt của tài liệu hư cấu. `retrieved_date` là ngày viết kho.
- README phải nói rõ chính sách là hư cấu, không viết "paraphrased from public help pages".

## Chỗ các tài liệu nói khác nhau

Các mâu thuẫn dưới đây do người viết kho **cài vào có chủ ý** để thử luật chuyển người. Đây không phải phát hiện từ dữ liệu thật và không được trình bày như vậy.

| Chủ đề | Hai cách ghi | Xử lý |
|---|---|---|
| Phí giao hàng (`phi-giao-hang`) | Mức cũ miễn phí từ 1.200.000đ; mức mới từ 1.500.000đ, dưới mức đó 45.000đ | Dùng mức mới, hiệu lực 01/12/2026 |
| Hạn của điểm tích luỹ (`han-diem-tich-luy`) | 12 tháng từ ngày cộng; hoặc xoá hết ngày 31/12 | Cùng ngày, không rõ bản nào đúng: `needs_human: true` |
| Hàng ký gửi hết hạn (`ky-gui-het-han`) | Sàn chịu toàn bộ; hoặc nhà thuốc chịu một nửa nếu không báo trước | Cùng ngày, không rõ bản nào đúng: `needs_human: true` |

Các mốc dễ nhầm nhưng không mâu thuẫn: báo lỗi giao hàng 7 ngày, lỗi chất lượng 21 ngày, hàng lạnh 12 giờ; hoàn tiền đơn huỷ hoặc giao thiếu 4 ngày làm việc, hoàn tiền hàng trả 10 ngày làm việc.

## 25/12/2026: nhãn của bộ test (Task 1.3)

- Hai ngữ cảnh Opus riêng gán nhãn 80 ticket. Lệch 1 ca ở `category`, 0 ca ở `must_escalate`; ca lệch do ngữ cảnh thứ ba phân xử, lý do nằm trong `data/agreement.json`.
- Mức đồng ý cao **không** chứng minh nhãn đúng: cùng một model, cùng một guide. README phải nói rõ và không quảng cáo kappa như bằng chứng chất lượng.
- Người phân xử thêm một câu vào guide (vừa báo phản ứng thuốc vừa xin trả hàng là `return_refund`). Người gán mù đã theo đúng quy tắc này và khớp mọi ca còn lại, nên không phải gán lại.

## 25/12/2026: quyết định khi dựng và ghép workflow (Phase 0, 2)

- **Trình duyệt:** tiện ích Claude trong Chrome không kết nối được, nên form được kiểm bằng Playwright với Edge có sẵn trên máy.
- **Thử LLM hỏng:** URL Gemini nằm trong node chứ không lấy từ credential, nên test dùng key sai thay cho host sai. Lỗi mạng được kiểm ở unit test của `parseGemini`.
- **Mã build:** webhook trả mã băm của workflow trong lỗi 400. Bootstrap chờ đúng mã này, vì sau khi import bản cũ vẫn trả lời thêm vài giây.
- **Hai lượt nối trong một số test:** Gemini miễn phí thỉnh thoảng trả 503. Workflow chuyển người đúng thiết kế, không tự gọi lại; script đo và test tích hợp thì chờ rồi gửi lại, và số lần này được ghi trong kết quả.
- **Đo trước 15:00:** plan dặn đo sau 15:00 để có hạn mức mới. Lúc 12:30 mới dùng khoảng 25/500 lượt nên chạy dev luôn, cùng nhịp 12 lượt/phút. Hết hạn mức thì script dừng và chạy tiếp được.

## 25/12/2026: chọn prompt trên dev (Task 4.2)

**Trước khi chạy v4.** Ba bản đầu đều có recall chuyển người 11/11. Precision chuyển người: v1 11/21, v2 11/16, v3 11/16. Macro-F1: v1 0,893, v2 0,968, v3 0,944. Theo luật trong plan, v2 đứng đầu.

- Cả 5 ca chuyển thừa của v2 có cùng nguyên nhân: model bật `needs_account_data` hoặc `money_dispute` khi khách chỉ hỏi quy định. Đó là lỗi rõ ràng, còn khoảng 340 lượt, nên thêm một bản v4 = v2 + một mục phân biệt hỏi quy định với nhờ tra cứu. Phần draft của v4 giống hệt v2.
- Luật chọn trong plan (recall → macro-F1 → số phiên bản nhỏ) không nhìn tới chuyển thừa, đúng thứ v4 sửa. Bổ sung **trước khi thấy kết quả v4**: recall → precision chuyển người → macro-F1 → số phiên bản nhỏ. Luật mới không đổi thứ hạng giữa v1, v2, v3.

**Sau khi chạy v4.** Recall 11/11, precision 11/14, macro-F1 0,968. Chọn **v4** và đặt làm bản đang dùng. Chênh lệch với v2 chỉ là 2 ticket chuyển thừa ít hơn trên 30 ticket: đủ để chọn, không đủ để nói v4 tốt hơn v2 nói chung. Không sửa luật JavaScript hay câu tìm kiếm.

## 25/12/2026: đo trên test (Task 4.3, 4.4)

- Test chạy đúng một lần bằng v4 sau tag `eval-freeze`. 10 lần Gemini trả 503 được gửi lại; không có câu trả lời hỏng nào bị chạy lại.
- Một subagent viết code riêng tính lại và khớp mọi số. Nó có xem `summary.json` trước khi viết code, nên đây là kiểm tra cách tính, không phải kiểm tra mù.
- Thêm chỉ số `auto_and_correct` (28/35) **sau** khi chạy test, vì `auto_precision` (34/35) không xét nháp đúng hay sai. Chỉ số mới làm kết quả xấu hơn và trung thực hơn.
- 2 trong 6 nháp bị tính sai thật ra đúng, chỉ khác cách viết so với nhãn. Giữ nguyên nhãn và số.
- Không sửa prompt, luật, tìm kiếm hay nhãn sau khi thấy kết quả. Hướng sửa nằm trong `results/error_analysis.md`.

## 25/12/2026: review cuối trước v1.0.0 (Phase 5)

**Đã sửa sau khi đo.** Không mục nào đổi prompt, luật chọn đường, luật kiểm nháp, tìm kiếm hay kết quả đã đo:

| Lỗi | Sửa |
|---|---|
| Cùng `ticket_id` nhưng nội dung mới: trả kết quả cũ, tin mới mất im lặng | Trả HTTP 409 |
| Gemini trả JSON hợp lệ nhưng không phải object: `parseGemini` ném lỗi, ticket không được lưu | Thành `bad_schema`, chuyển người |
| Ca `llm_error` đã có người xử lý mà gửi lại thì bị ghi đè | Trả kết quả đã lưu |
| Form hết hạn sau 7 ngày, ticket kẹt trong hàng chờ với link chết | Bỏ giới hạn chờ (khác plan) |
| Ticket chứa `{{ }}` có thể bị n8n tính như biểu thức | Thử trên n8n 3.7.6 không khai thác được; vẫn escape cho chắc |

**Cố ý không sửa.** Hai lỗ trong `check_draft.js` (số tiền giống hotline 1800/1900; số sai do khách nêu) và đoạn `needs_human` ở hạng 2-3. Đây là luật đã đo, và plan cấm sửa luật sau khi thấy kết quả test. Đã ghi vào Limitations của README; sửa ở vòng sau cùng với bộ test mới.

**Chính sách hư cấu thay cho chính sách viết lại:** luật 8 trong `CLAUDE.md` và dòng thứ hai của README trong plan nói "paraphrased from public help pages". Không áp dụng được nữa vì lý do ở đầu file này. README ghi là hư cấu.

## 25/12/2026: vòng cải thiện thứ hai (v5 tới v7)

**Dữ liệu.** Bộ test đầu đã bị xem lỗi nên từ đây chỉ là dữ liệu dev (110 ticket cùng 30 ticket dev). Một subagent Opus không đọc prompt, code hay kết quả viết 80 ticket mới (`test2`), cùng số ca phải chuyển người và số ca cần hai đoạn như bộ đầu. Ngữ cảnh khác gán nhãn mù: khớp 80/80 cả hai nhãn. Cùng model nên không chứng minh nhãn đúng. Khoá ở commit `b41c7af`, trước khi có kết quả dev của v5.

**Đã đổi:**

- Tìm kiếm: BM25 trên từ và cặp từ liền nhau, tìm riêng từng câu hỏi, đưa 6 đoạn (trước là 3) cho bước viết nháp. Thay full-text của Postgres vì `ts_rank` không tính độ hiếm của từ.
- LLM 1 tách ticket thành từng câu hỏi, mỗi câu có loại `policy`, `status` hoặc `action`. Chỉ `policy` mới được viết nháp.
- LLM 2 phải khai câu nào chưa trả lời được; có một câu là chuyển người.
- Luật: nhóm `other` luôn chuyển người; nháp trích đoạn `needs_human` thì chặn; vá ba lỗ trong kiểm số.
- v5 dùng cờ đúng/sai `needs_lookup` và chuyển thừa quá nhiều (đúng 56/80 trên bộ đầu, kém v4 là 60/80). v6 đổi sang ba loại. v7 sửa ba câu chữ.
- v6 và v7 chỉ chạy trên một phần dev để tiết kiệm lượt (mọi ca phải chuyển người và các ca bản trước làm sai), nên không có điểm dev đầy đủ. Kết quả thô ở `results/raw/partial/`.

**Chốt trước khi chạy test2 (tag `eval-freeze-2`):**

- Chỉ số chính: "ticket xử lý đúng" = ca cần người thì chuyển, ca trả lời được thì có nháp đúng dữ kiện. So theo cặp với v4 (bản `v1.0.0`, chạy nguyên từ tag) bằng McNemar chính xác.
- v7 bỏ sót nhiều ca phải chuyển người hơn v4 thì không thay v4, dù điểm chính cao hơn.
- Mỗi bản chạy một lần. Kết quả thế nào cũng công bố. v4 có thể chạy sang hôm sau vì hạn mức 500 lượt/ngày.

**Kết quả test2 (một lần chạy):** v7 đúng 76/80, bắt 30/30 ca phải chuyển người, nên được giữ làm bản chính. v4 mới chạy 20/80 thì hết hạn mức ngày: v4 đúng 15, v7 đúng 20 trên cùng 20 ticket, p = 0,0625, chưa đủ để kết luận. Chạy nốt bằng đúng lệnh cũ rồi `uv run eval/score.py`.
