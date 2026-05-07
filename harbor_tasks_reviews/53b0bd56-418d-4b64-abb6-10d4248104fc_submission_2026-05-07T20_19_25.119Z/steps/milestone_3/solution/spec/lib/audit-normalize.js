'use strict';

const fs = require('fs');
const path = require('path');

// Parse a JSONL audit stream file into an array of entries.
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

// Deduplicate audit entries within a single region by op_id.
// Retries produce multiple entries with the same op_id. The canonical
// status for an op_id is the status of the LAST entry (by lamport_ts)
// that carries that op_id in the region's own stream. Earlier entries
// represent attempts that may have been superseded.
function dedupeWithinRegion(entries) {
  const byOp = new Map();
  for (const e of entries) {
    const prev = byOp.get(e.op_id);
    if (!prev || e.lamport_ts > prev.lamport_ts) {
      byOp.set(e.op_id, e);
    }
  }
  return Array.from(byOp.values());
}

module.exports = { readAudit, dedupeWithinRegion };
