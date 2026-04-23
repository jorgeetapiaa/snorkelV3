const fs = require('fs');
const path = require('path');
const { readJson } = require('../lib/io');

function loadSchemas(rootDir) {
  const entries = [];
  function walk(cur) {
    for (const name of fs.readdirSync(cur)) {
      const full = path.join(cur, name);
      const st = fs.statSync(full);
      if (st.isDirectory()) {
        walk(full);
      } else if (name.endsWith('.json')) {
        const rel = path.relative(rootDir, full).replaceAll('\\', '/');
        entries.push([rel, readJson(full)]);
      }
    }
  }
  walk(rootDir);
  entries.sort((a, b) => a[0].localeCompare(b[0]));
  return Object.fromEntries(entries);
}

function applyEdit(schemas, editSpec) {
  const out = JSON.parse(JSON.stringify(schemas));
  const tgt = out[editSpec.file];
  if (!tgt) {
    throw new Error(`Unknown schema ${editSpec.file}`);
  }
  if (editSpec.op === 'add_symbol') {
    if (!tgt.symbols.includes(editSpec.value)) {
      tgt.symbols.push(editSpec.value);
    }
  }
  return out;
}

module.exports = { loadSchemas, applyEdit };
