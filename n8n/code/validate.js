function validateTicket(body) {
  const { ticket_id, text, mode, prompt_version, run_tag } = body ?? {};
  const short = (v) => typeof v === "string" && v.trim() !== "" && v.length <= 100;
  if (!short(ticket_id)) return { error: "ticket_id must be text, 1-100 characters" };
  if (typeof text !== "string" || !text.trim() || text.length > 4000) return { error: "text must be 1-4000 characters" };
  if (mode !== "live" && mode !== "eval") return { error: "mode must be live or eval" };

  const ticket = { ticket_id, text: text.trim(), mode, received_at: Date.now() };
  if (mode === "live") return { ...ticket, prompt_version: null, run_tag: "live" };
  if (!short(run_tag) || run_tag === "live") return { error: "eval needs a run_tag other than live" };
  if (prompt_version != null && !/^v\d+$/.test(prompt_version)) return { error: "prompt_version must look like v1" };
  return { ...ticket, prompt_version: prompt_version ?? null, run_tag };
}
