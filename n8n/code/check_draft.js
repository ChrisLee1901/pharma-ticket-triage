// Blocks drafts that cite a passage we did not retrieve, or state a number found in
// neither the cited passages nor the ticket.
// shortcut: compares numbers only, so "7 giờ" passes when the source says "7 ngày", and numbers
// written in words are not checked. Compare units too if evaluation shows this slipping through.
function checkDraft({ ticketText, passages, draft, urgency }) {
  const UNIT = { k: 1e3, "nghìn": 1e3, "ngàn": 1e3, tr: 1e6, "triệu": 1e6 };
  const numbers = (text) => {
    const clean = text.normalize("NFC").toLowerCase()
      .replace(/kb-\d+/g, " ")
      // "1 triệu 45" is 1.450.000: write it as "1,45 triệu"
      .replace(/(?<![\d.,])(\d+)\s*(triệu|tr)\s*(\d{1,3})(?!\d|[.,]\d|\s*(?:ngày|giờ|hộp|chai|đơn|lần|k(?!\p{L})|nghìn|ngàn|%))/gu, "$1,$3 triệu")
      .replace(/^\s*\d+[.)]\s/gm, " ")
      .replace(/(?<!\d)1[89]00[ .]\d{4}(?!\d)/g, " ");
    return [...clean.matchAll(/(\d{1,3}(?:[.,]\d{3})+(?!\d)|\d+(?:[.,]\d+)?)(?:\s*(k|nghìn|ngàn|triệu|tr)(?!\p{L}))?/gu)]
      .map(([, n, unit]) => {
        const grouped = /^\d{1,3}([.,]\d{3})+$/.test(n);
        return Number(grouped ? n.replace(/[.,]/g, "") : n.replace(",", ".")) * (UNIT[unit] ?? 1);
      });
  };
  const escalate = (...reasons) => ({ route: "ESCALATE", reasons, autoEligible: false });

  if (!draft) return escalate("llm_error");
  if (!draft.can_answer || draft.unanswered.length || !draft.reply.trim()) return escalate("cannot_answer");

  const reasons = [];
  const cited = passages.filter((p) => draft.cited_ids.includes(p.id));
  if (!cited.length || draft.cited_ids.some((id) => !cited.find((p) => p.id === id))) reasons.push("bad_citation");
  if (cited.some((p) => p.needs_human)) reasons.push("kb_needs_human");
  const known = new Set(numbers([ticketText, ...cited.flatMap((p) => [p.title, p.body])].join("\n")));
  if (numbers(draft.reply).some((n) => !known.has(n))) reasons.push("ungrounded_number");
  if (reasons.length) return escalate(...reasons);
  return { route: "SUGGEST", reasons: [], autoEligible: urgency !== "high" };
}
