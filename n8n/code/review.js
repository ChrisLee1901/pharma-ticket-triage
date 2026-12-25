// Needs html.js
function reviewHtml({ run, ticketText, passages }) {
  const REASONS = {
    "risk:medical_advice": "Khách hỏi về cách dùng hoặc chọn thuốc",
    "risk:adverse_reaction": "Có dấu hiệu phản ứng sau khi dùng thuốc",
    "risk:legal_threat": "Khách nhắc tới kiện, cơ quan chức năng hoặc đăng công khai",
    "risk:money_dispute": "Khách tranh chấp một khoản tiền cụ thể",
    "risk:account_locked": "Tài khoản của khách đang bị khoá",
    "risk:human_request": "Khách muốn gặp người",
    "risk:prompt_injection": "Ticket có lệnh nhắm vào AI",
    needs_account_data: "Phải tra đơn hàng hoặc tài khoản của khách",
    no_question: "AI không thấy câu hỏi nào trong ticket",
    category_other: "Việc nằm ngoài các nhóm có chính sách",
    no_passage: "Kho chính sách không có đoạn phù hợp",
    kb_needs_human: "Chính sách về việc này chưa rõ, cần người quyết",
    llm_error: "AI không trả lời được",
    cannot_answer: "AI thấy chính sách không đủ để trả lời",
    bad_citation: "Nháp trích nguồn không hợp lệ nên đã bị bỏ",
    ungrounded_number: "Nháp có con số không thấy trong chính sách nên đã bị bỏ",
  };
  const URGENCY = { high: "Gấp", normal: "Bình thường", low: "Không gấp" };
  const text = (s) => escapeHtml(s).replace(/\r?\n/g, "<br>");

  const reasons = run.reasons.map((r) => `<li>${text(REASONS[r] ?? r)}</li>`).join("");
  const sources = passages.map((p) =>
    `<div><b>${text(p.id)}${run.cited_ids.includes(p.id) ? " (đã trích)" : ""}: ${text(p.title)}</b><br>${text(p.body)}<br>` +
    `<a href="${escapeHtml(p.source_url)}" target="_blank">Nguồn</a>, ngày ${text(p.article_date)}</div><br>`).join("");
  return [
    `<h3>${run.route === "SUGGEST" ? "Có câu trả lời gợi ý" : "Cần người xử lý"}</h3>`,
    reasons && `<ul>${reasons}</ul>`,
    run.error_code && `<div>Mã lỗi: ${text(run.error_code)}</div>`,
    `<div><b>Tóm tắt:</b> ${text(run.summary ?? "chưa có")}</div>`,
    `<div><b>Mức gấp:</b> ${text(URGENCY[run.urgency] ?? "chưa rõ")}</div>`,
    `<h4>Ticket gốc</h4><div>${text(ticketText)}</div>`,
    `<h4>Chính sách tìm được</h4>${sources || "<div>Không có đoạn nào.</div>"}`,
  ].filter(Boolean).join("");
}

function readDecision({ choice, finalReply, note, draft }) {
  const clean = (s) => String(s ?? "").replace(/\r\n/g, "\n").trim();
  const reply = clean(finalReply);
  const comment = clean(note);
  if (choice === "Từ chối") return { decision: "reject", finalReply: null, note: comment || null };
  if (!reply) {
    return { decision: "reject", finalReply: null, note: [comment, `Chọn "${choice}" nhưng câu trả lời để trống`].filter(Boolean).join(". ") };
  }
  const unchanged = choice === "Duyệt" && reply === clean(draft);
  return { decision: unchanged ? "approve" : "edit", finalReply: reply, note: comment || null };
}
