const test = require("node:test");
const assert = require("node:assert");
const routeTicket = require("./load")("route.js", "routeTicket");

const triage = (extra) => ({ risk_flags: [], needs_account_data: false, ...extra });
const kb = [{ id: "KB-01", needs_human: false }, { id: "KB-02", needs_human: true }];

for (const [name, input, route, reasons] of [
  ["LLM failed", { triage: null, passages: kb }, "ESCALATE", ["llm_error"]],
  ["one risk flag", { triage: triage({ risk_flags: ["adverse_reaction"] }), passages: kb }, "ESCALATE", ["risk:adverse_reaction"]],
  ["two flags and account data", { triage: triage({ risk_flags: ["legal_threat", "money_dispute"], needs_account_data: true }), passages: kb },
    "ESCALATE", ["risk:legal_threat", "risk:money_dispute", "needs_account_data"]],
  ["nothing found", { triage: triage(), passages: [] }, "ESCALATE", ["no_passage"]],
  ["top passage needs a human", { triage: triage(), passages: [kb[1], kb[0]] }, "ESCALATE", ["kb_needs_human"]],
  ["clean", { triage: triage(), passages: kb }, "SUGGEST", []],
]) {
  test(name, () => assert.deepStrictEqual(routeTicket(input), { route, reasons }));
}
