// Decides from fixed rules, never from the model's own confidence.
function routeTicket({ triage, passages }) {
  if (!triage) return { route: "ESCALATE", reasons: ["llm_error"] };
  const reasons = triage.risk_flags.map((flag) => `risk:${flag}`);
  if (triage.needs_account_data) reasons.push("needs_account_data");
  if (!passages.length) reasons.push("no_passage");
  else if (passages[0].needs_human) reasons.push("kb_needs_human");
  return { route: reasons.length ? "ESCALATE" : "SUGGEST", reasons };
}
