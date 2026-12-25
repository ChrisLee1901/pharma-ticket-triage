const test = require("node:test");
const assert = require("node:assert");
const escapeHtml = require("./load")("html.js", "escapeHtml");

test("tags become text", () => assert.strictEqual(escapeHtml("<img onerror=x>"), "&lt;img onerror=x&gt;"));
test("quotes and ampersand", () => assert.strictEqual(escapeHtml(`a&b "c" 'd'`), "a&amp;b &quot;c&quot; &#39;d&#39;"));
test("null is empty", () => assert.strictEqual(escapeHtml(null), ""));
test("n8n expressions stay plain text", () => assert.ok(!/[{}]/.test(escapeHtml("{{ 7*7 }}"))));
