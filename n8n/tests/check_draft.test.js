const test = require("node:test");
const assert = require("node:assert");
const checkDraft = require("./load")("check_draft.js", "checkDraft");

const passages = [
  { id: "KB-01", title: "Trả hàng", body: "Trả hàng trong 5 ngày, phí thu hồi 30.000đ. Miễn phí từ 1,5 triệu." },
  { id: "KB-02", title: "Khác", body: "Chờ 9 ngày." },
];
const check = (reply, extra = {}) => checkDraft({
  ticketText: "đơn DH123456 trả được không", urgency: "normal", passages,
  draft: { can_answer: true, reply, cited_ids: ["KB-01"] }, ...extra,
});
const draft = (extra) => ({ draft: { can_answer: true, reply: "Dạ được ạ", cited_ids: ["KB-01"], ...extra } });
const ok = { route: "SUGGEST", reasons: [], autoEligible: true };
const no = (...reasons) => ({ route: "ESCALATE", reasons, autoEligible: false });

test("grounded number", () => assert.deepStrictEqual(check("trong 5 ngày"), ok));
test("wrong number", () => assert.deepStrictEqual(check("trong 7 ngày"), no("ungrounded_number")));
test("number from a passage that is not cited", () => assert.deepStrictEqual(check("chờ 9 ngày"), no("ungrounded_number")));
for (const money of ["30,000 đồng", "30k", "30 nghìn", "30.000đ", "30000đ", "1.500.000đ", "1,5 triệu"]) {
  test(`money written as ${money}`, () => assert.deepStrictEqual(check(`phí ${money}`), ok));
}
test("30 is not 30.000", () => assert.deepStrictEqual(check("phí 30 đồng"), no("ungrounded_number")));
test("order code from the ticket", () => assert.deepStrictEqual(check("đơn DH123456 ạ"), ok));
test("list numbers and hotline are not facts", () =>
  assert.deepStrictEqual(check("1. Gói hàng\n2) Gọi 1800 2038\n  3. Chờ 5 ngày (KB-01)"), ok));
test("unknown citation", () => assert.deepStrictEqual(check("", draft({ cited_ids: ["KB-01", "KB-99"] })), no("bad_citation")));
test("no citation", () => assert.deepStrictEqual(check("", draft({ cited_ids: [] })), no("bad_citation")));
test("model cannot answer", () => assert.deepStrictEqual(check("", draft({ can_answer: false, cited_ids: [] })), no("cannot_answer")));
test("empty reply", () => assert.deepStrictEqual(check("  "), no("cannot_answer")));
test("LLM failed", () => assert.deepStrictEqual(check("", { draft: null }), no("llm_error")));
test("urgent is never auto", () =>
  assert.deepStrictEqual(check("trong 5 ngày", { urgency: "high" }), { ...ok, autoEligible: false }));
