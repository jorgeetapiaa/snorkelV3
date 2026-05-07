#!/usr/bin/env node
'use strict';

// Audit decoder. Prints one region's audit stream with derived fields
// (status counts, op_id retry groups). Useful for exploration.
//
// Usage: node tools/audit-decoder.js --region us-east [--data-dir /app/data]

const fs = require('fs');
const path = require('path');
const { readAudit } = require('../lib/audit-normalize');

function parseArgs(argv) {
  const out = { region: null, dataDir: '/app/data' };
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === '--region') out.region = argv[++i];
    else if (argv[i] === '--data-dir') out.dataDir = argv[++i];
  }
  return out;
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  if (!args.region) { console.error('--region required'); process.exit(2); }
  const raw = readAudit(args.region, args.dataDir);
  const opIdCounts = {};
  const statusCounts = {};
  for (const e of raw) {
    opIdCounts[e.op_id] = (opIdCounts[e.op_id] || 0) + 1;
    statusCounts[e.status] = (statusCounts[e.status] || 0) + 1;
  }
  let retryEntries = 0;
  for (const c of Object.values(opIdCounts)) if (c > 1) retryEntries += c - 1;
  const summary = {
    region: args.region,
    raw_entries: raw.length,
    distinct_op_ids: Object.keys(opIdCounts).length,
    retry_entries: retryEntries,
    status_counts: statusCounts,
  };
  console.log(JSON.stringify(summary, null, 2));
}

main();
