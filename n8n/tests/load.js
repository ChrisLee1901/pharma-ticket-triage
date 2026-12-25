// n8n Code nodes cannot require(), so the rules are plain scripts. Run them the same way here.
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

module.exports = (file, name) => {
  const code = fs.readFileSync(path.join(__dirname, "../code", file), "utf8");
  const fn = vm.runInNewContext(`${code}\n${name}`);
  // JSON round trip: objects from another realm fail deepStrictEqual
  return (arg) => JSON.parse(JSON.stringify(fn(arg)));
};
