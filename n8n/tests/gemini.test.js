const test = require("node:test");
const assert = require("node:assert");
const parseGemini = require("./load")("gemini.js", "parseGemini");

const triage = { category: "order", urgency: "low", summary: "s", risk_flags: [], needs_account_data: false, search_query: "q" };
const reply = (data, text = JSON.stringify(data)) => ({
  statusCode: 200,
  body: { candidates: [{ content: { parts: [{ text }] } }], usageMetadata: { promptTokenCount: 10, candidatesTokenCount: 4, thoughtsTokenCount: 2 } },
});
const fail = (item) => { const r = parseGemini(item); assert.strictEqual(r.ok, false); assert.strictEqual(r.data, null); return r.errorCode; };

test("triage answer", () => assert.deepStrictEqual(parseGemini(reply(triage)),
  { ok: true, data: triage, tokensIn: 10, tokensOut: 6, errorCode: null }));
test("draft answer", () => assert.ok(parseGemini(reply({ can_answer: true, reply: "x", cited_ids: ["KB-01"] })).ok));
test("HTTP 429", () => assert.strictEqual(fail({ statusCode: 429, body: { error: {} } }), "429"));
test("network error", () => assert.strictEqual(fail({ error: "timeout of 30000ms exceeded" }), "network"));
test("missing item", () => assert.strictEqual(fail(undefined), "network"));
test("blocked, no candidates", () => assert.strictEqual(fail({ statusCode: 200, body: { promptFeedback: {} } }), "empty"));
test("truncated JSON", () => assert.strictEqual(fail(reply(null, '{"category": "ord')), "bad_json"));
for (const [name, bad] of [
  ["category", { ...triage, category: "refund" }], ["urgency", { ...triage, urgency: "now" }],
  ["flag", { ...triage, risk_flags: ["scary"] }], ["flags not a list", { ...triage, risk_flags: null }],
  ["needs_account_data", { ...triage, needs_account_data: "no" }], ["search_query", { ...triage, search_query: null }],
  ["null", null], ["a number", 5], ["text", "abc"], ["true", true], ["draft reply", { can_answer: true, reply: null, cited_ids: [] }], ["draft ids", { can_answer: true, reply: "x", cited_ids: "KB-01" }],
]) {
  test(`bad schema: ${name}`, () => assert.strictEqual(fail(reply(bad)), "bad_schema"));
}
