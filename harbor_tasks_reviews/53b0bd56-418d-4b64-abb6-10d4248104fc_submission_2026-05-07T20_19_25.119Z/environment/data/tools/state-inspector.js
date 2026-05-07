#!/usr/bin/env node
'use strict';

// State inspector. Prints a compact summary of per-region state.
// Usage: node tools/state-inspector.js [--data-dir /app/data]

const fs = require('fs');
const path = require('path');

function parseArgs(argv) {
  const out = { dataDir: '/app/data' };
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === '--data-dir') out.dataDir = argv[++i];
  }
  return out;
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  const regions = fs.readdirSync(path.join(args.dataDir, 'regions')).sort();
  const summary = {};
  for (const r of regions) {
    const s = JSON.parse(fs.readFileSync(path.join(args.dataDir, 'regions', r, 'state.json'), 'utf8'));
    summary[r] = { tenant_count: Object.keys(s).length };
    const resources = {};
    for (const tenantId of Object.keys(s)) {
      for (const resource of Object.keys(s[tenantId])) {
        resources[resource] = (resources[resource] || 0) + s[tenantId][resource];
      }
    }
    summary[r].resource_totals = resources;
  }
  console.log(JSON.stringify(summary, null, 2));
}

main();
