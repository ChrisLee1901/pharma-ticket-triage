// n8n Code nodes cannot require(), so the rules are plain scripts. Run them the same way here.
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

module.exports = (files, name) => {
  const code = [].concat(files).map((f) => fs.readFileSync(path.join(__dirname, "../code", f), "utf8")).join("\n");
  const fn = vm.runInNewContext(`${code}\n${name}`);
  // JSON round trip: objects from another realm fail deepStrictEqual
  return (arg) => JSON.parse(JSON.stringify(fn(arg)));
};
