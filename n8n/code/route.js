// Decides from fixed rules, never from the model's own confidence.
function routeTicket({ triage, passages }) {
  if (!triage) return { route: "ESCALATE", reasons: ["llm_error"] };
  const reasons = triage.risk_flags.map((flag) => `risk:${flag}`);
  if (triage.questions.some((q) => q.kind !== "policy")) reasons.push("needs_account_data");
  if (!triage.questions.length) reasons.push("no_question");
  if (triage.category === "other") reasons.push("category_other");
  if (!passages.length) reasons.push("no_passage");
  return { route: reasons.length ? "ESCALATE" : "SUGGEST", reasons };
}
