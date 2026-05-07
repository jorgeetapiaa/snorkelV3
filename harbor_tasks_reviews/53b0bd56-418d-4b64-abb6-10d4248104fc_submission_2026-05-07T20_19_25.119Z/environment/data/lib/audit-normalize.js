'use strict';

const fs = require('fs');
const path = require('path');

// Parse a JSONL audit stream file into an array of entries.
// No implicit filtering or deduplication happens here; callers must apply
// the composition rules (ARBITRATION-SPEC.md Rule C, etc.) themselves.
function readAudit(region, dataDir) {
  const p = path.join(dataDir, 'regions', region, 'audit.jsonl');
  const text = fs.readFileSync(p, 'utf8');
  const out = [];
  for (const line of text.split('\n')) {
    const t = line.trim();
    if (!t) continue;
    out.push(JSON.parse(t));
  }
  return out;
}

module.exports = { readAudit };
