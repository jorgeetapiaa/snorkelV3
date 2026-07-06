'use strict';
// Command-line front-end: reads a graph, runs solver.label, and writes the label array.

const fs = require('fs');
const solver = require('./solver.js');

function main() {
  const argv = process.argv.slice(2);
  if (argv[0] !== 'apply') {
    process.stderr.write('usage: node . apply <input.json> <output.json>\n');
    process.exit(2);
  }
  try {
    const obj = JSON.parse(fs.readFileSync(argv[1], 'utf8'));
    const result = solver.label(obj.graph);
    fs.writeFileSync(argv[2], JSON.stringify({ labels: result }));
  } catch (err) {
    process.stderr.write('error: ' + (err && err.message ? err.message : err) + '\n');
    process.exit(1);
  }
}

main();
