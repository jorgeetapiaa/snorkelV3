#!/bin/bash
# Reference solution: install the inferred directed-graph labeling rule and confirm it
# reproduces every shipped example before finishing.
set -euo pipefail

cd /app

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

cp "$DIR/solver.js" /app/coil/solver.js

node -e '
const fs = require("fs");
const { label } = require("/app/coil/solver.js");
const dir = "/app/examples";
const files = fs.readdirSync(dir).filter(f => f.endsWith(".json")).sort();
let ok = 0;
for (const f of files) {
  const ex = JSON.parse(fs.readFileSync(dir + "/" + f, "utf8"));
  if (JSON.stringify(label(ex.input)) === JSON.stringify(ex.output)) ok++;
  else { console.error("MISMATCH on " + f); process.exit(1); }
}
console.log("solver reproduces " + ok + "/" + files.length + " examples");
'

node -e 'const ex=require("/app/examples/example_001.json");require("fs").writeFileSync("/tmp/coil_in.json",JSON.stringify({graph:ex.input}))'
node . apply /tmp/coil_in.json /tmp/coil_out.json
echo "CLI wrote: $(cat /tmp/coil_out.json)"
echo "coil reference solver installed at /app/coil/solver.js"
