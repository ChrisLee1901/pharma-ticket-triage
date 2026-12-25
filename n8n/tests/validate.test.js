const test = require("node:test");
const assert = require("node:assert");
const validateTicket = require("./load")("validate.js", "validateTicket");

const good = { ticket_id: "T1", text: " xin chào ", mode: "eval", prompt_version: "v2", run_tag: "dev-v2" };

test("eval ticket keeps its prompt and tag", () => {
  const { received_at, ...t } = validateTicket(good);
  assert.ok(received_at > 0);
  assert.deepStrictEqual(t, { ...good, text: "xin chào" });
});
test("live ticket always uses the active prompt and the live tag", () => {
  const t = validateTicket({ ...good, mode: "live" });
  assert.deepStrictEqual([t.prompt_version, t.run_tag], [null, "live"]);
});
for (const [name, bad] of [
  ["no body", undefined], ["empty body", {}], ["no ticket_id", { ...good, ticket_id: "" }], ["ticket_id not text", { ...good, ticket_id: 5 }],
  ["blank text", { ...good, text: "  " }], ["text too long", { ...good, text: "a".repeat(4001) }], ["text not text", { ...good, text: ["a"] }],
  ["unknown mode", { ...good, mode: "prod" }], ["odd prompt_version", { ...good, prompt_version: "v1'--" }],
  ["eval without run_tag", { ...good, run_tag: undefined }], ["eval posing as live", { ...good, run_tag: "live" }],
]) {
  test(`rejects ${name}`, () => assert.ok(validateTicket(bad).error));
}
test("accepts exactly 4000 characters", () => assert.ok(!validateTicket({ ...good, text: "a".repeat(4000) }).error));
