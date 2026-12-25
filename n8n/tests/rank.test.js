const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const rankPassages = require("./load")("rank.js", "rankPassages");

const kb = fs.readFileSync(path.join(__dirname, "../../kb/passages.jsonl"), "utf8").trim().split("\n").map((l) => JSON.parse(l));
const searchPassages = require("./load")("rank.js", "searchPassages");
const ids = (query) => rankPassages({ passages: kb, query }).map((p) => p.id);

test("diacritics do not matter", () => assert.deepStrictEqual(ids("trả hàng trong bao lâu"), ids("tra hang trong bao lau")));
test("a question with two issues finds both passages", () => {
  const found = ids("giá trị đơn hàng tối thiểu và phí giao hàng");
  assert.ok(found.includes("KB-08") && found.includes("KB-28"), String(found));
});
test("each question keeps its best passage, 6 at most", () => {
  const found = searchPassages({ passages: kb, queries: ["đơn tối thiểu", "phí giao hàng"], ticketText: "ký gửi" });
  assert.strictEqual(found.length, 6);
  assert.deepStrictEqual(found.slice(0, 2).map((p) => p.id), ["KB-08", "KB-28"]);
  assert.strictEqual(new Set(found.map((p) => p.id)).size, 6);
});
test("no question and no match", () => assert.deepStrictEqual(searchPassages({ passages: kb, queries: [], ticketText: "🙂" }), []));
test("no words in common, no passages", () => {
  for (const q of ["", "🙂", "xyzzy", "& | ! '; --"]) assert.deepStrictEqual(ids(q), []);
});
test("empty knowledge base", () => assert.strictEqual(rankPassages({ passages: [], query: "đơn" }).length, 0));
