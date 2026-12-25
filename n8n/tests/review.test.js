const test = require("node:test");
const assert = require("node:assert");
const load = require("./load");
const reviewHtml = load(["html.js", "review.js"], "reviewHtml");
const readDecision = load(["html.js", "review.js"], "readDecision");

const passages = [{ id: "KB-01", title: "Trả hàng", body: "Trong 7 ngày", source_url: "https://example.com/a?x=1&y=2", article_date: "2026-05-10" }];
const run = { route: "ESCALATE", reasons: ["risk:adverse_reaction", "needs_account_data"], summary: "Tóm tắt", urgency: "high", category: "order", cited_ids: [], error_code: null };
const html = (extra = {}) => reviewHtml({ run, ticketText: "xin chào", passages, ...extra });

test("shows route, reasons, summary, urgency, ticket and passages in that order", () => {
  const parts = ["Cần người xử lý", "phản ứng sau khi dùng thuốc", "đơn hàng hoặc tài khoản", "Tóm tắt", "Gấp", "xin chào", "KB-01", "Trong 7 ngày"];
  const at = parts.map((p) => html().indexOf(p));
  assert.ok(at.every((i) => i >= 0), String(at));
  assert.deepStrictEqual(at, [...at].sort((a, b) => a - b));
  assert.ok(html().includes('href="https://example.com/a?x=1&amp;y=2"'));
});
test("every value is escaped", () => {
  const bad = "<img src=x onerror=alert(1)>";
  const out = html({ ticketText: bad, run: { ...run, summary: bad }, passages: [{ ...passages[0], title: bad, body: bad, source_url: `"${bad}` }] });
  assert.ok(!out.includes("<img"));
});
test("line breaks in the ticket are kept", () => assert.ok(html({ ticketText: "a\nb" }).includes("a<br>b")));
test("failed triage still renders", () => {
  const out = html({ passages: [], run: { ...run, reasons: ["llm_error"], summary: null, urgency: null, category: null, error_code: "503" } });
  assert.ok(out.includes("AI không trả lời được") && out.includes("503") && !out.includes("null"));
});
test("a suggested reply names its sources", () =>
  assert.ok(html({ run: { ...run, route: "SUGGEST", reasons: [], cited_ids: ["KB-01"] } }).includes("KB-01 (đã trích)")));

const decide = (choice, finalReply, draft = "nháp", note = "") => readDecision({ choice, finalReply, note, draft });
for (const [name, got, want] of [
  ["approve unchanged", decide("Duyệt", "nháp"), { decision: "approve", finalReply: "nháp", note: null }],
  ["approve, only line endings differ", decide("Duyệt", "a\r\nb ", "a\nb"), { decision: "approve", finalReply: "a\nb", note: null }],
  ["approve with changed text is an edit", decide("Duyệt", "khác"), { decision: "edit", finalReply: "khác", note: null }],
  ["approve a reply written from scratch is an edit", decide("Duyệt", "tự viết", null), { decision: "edit", finalReply: "tự viết", note: null }],
  ["edit", decide("Sửa", "khác", "nháp", " vì sao "), { decision: "edit", finalReply: "khác", note: "vì sao" }],
  ["reject drops the reply", decide("Từ chối", "nháp"), { decision: "reject", finalReply: null, note: null }],
]) {
  test(name, () => assert.deepStrictEqual(got, want));
}
test("an empty reply cannot be approved or edited", () => {
  for (const choice of ["Duyệt", "Sửa"]) {
    const got = decide(choice, "  ", null, "gọi khách");
    assert.strictEqual(got.decision, "reject");
    assert.strictEqual(got.finalReply, null);
    assert.match(got.note, /^gọi khách.*trống/);
  }
});
