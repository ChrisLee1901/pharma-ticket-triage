// Turns one HTTP Request item into validated data or an error code. Never throws.
function parseGemini(item) {
  const CATEGORIES = ["account", "product", "order", "return_refund", "promotion", "payment_invoice", "consignment", "shipping", "other"];
  const URGENCY = ["low", "normal", "high"];
  const FLAGS = ["medical_advice", "adverse_reaction", "legal_threat", "money_dispute", "account_locked", "human_request", "prompt_injection"];

  const KINDS = ["policy", "status", "action"];

  const body = item?.body;
  const usage = body?.usageMetadata ?? {};
  const result = (data, errorCode) => ({
    ok: !errorCode,
    data,
    tokensIn: usage.promptTokenCount ?? 0,
    tokensOut: (usage.candidatesTokenCount ?? 0) + (usage.thoughtsTokenCount ?? 0),
    errorCode,
  });

  if (!item?.statusCode) return result(null, "network");
  if (item.statusCode !== 200) return result(null, String(item.statusCode));
  const text = (body?.candidates?.[0]?.content?.parts ?? []).filter((p) => !p.thought).map((p) => p.text ?? "").join("");
  if (!text) return result(null, "empty");

  let d;
  try {
    d = JSON.parse(text);
  } catch {
    return result(null, "bad_json");
  }
  const strings = (v) => Array.isArray(v) && v.every((x) => typeof x === "string");
  const valid = d && typeof d === "object" && ("can_answer" in d
    ? strings(d.unanswered) && typeof d.can_answer === "boolean" && typeof d.reply === "string" && strings(d.cited_ids)
    : CATEGORIES.includes(d.category) && URGENCY.includes(d.urgency) && typeof d.summary === "string" &&
      strings(d.risk_flags) && d.risk_flags.every((f) => FLAGS.includes(f)) &&
      Array.isArray(d.questions) && d.questions.every((q) =>
        typeof q?.question === "string" && KINDS.includes(q.kind) && typeof q.search_query === "string"));
  return valid ? result(d, null) : result(null, "bad_schema");
}
