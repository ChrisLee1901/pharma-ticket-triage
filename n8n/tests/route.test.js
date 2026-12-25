const test = require("node:test");
const assert = require("node:assert");
const routeTicket = require("./load")("route.js", "routeTicket");

const triage = (extra) => ({ category: "order", risk_flags: [], questions: [{ kind: "policy" }], ...extra });
const lookup = [{ kind: "policy" }, { kind: "status" }];
const kb = [{ id: "KB-01", needs_human: false }, { id: "KB-02", needs_human: true }];

for (const [name, input, route, reasons] of [
  ["LLM failed", { triage: null, passages: kb }, "ESCALATE", ["llm_error"]],
  ["one risk flag", { triage: triage({ risk_flags: ["adverse_reaction"] }), passages: kb }, "ESCALATE", ["risk:adverse_reaction"]],
  ["two flags and account data", { triage: triage({ risk_flags: ["legal_threat", "money_dispute"], questions: lookup }), passages: kb },
    "ESCALATE", ["risk:legal_threat", "risk:money_dispute", "needs_account_data"]],
  ["nothing found", { triage: triage(), passages: [] }, "ESCALATE", ["no_passage"]],
  ["no question found", { triage: triage({ questions: [] }), passages: kb }, "ESCALATE", ["no_question"]],
  ["outside the known topics", { triage: triage({ category: "other" }), passages: kb }, "ESCALATE", ["category_other"]],
  ["clean", { triage: triage(), passages: kb }, "SUGGEST", []],
]) {
  test(name, () => assert.deepStrictEqual(routeTicket(input), { route, reasons }));
}
