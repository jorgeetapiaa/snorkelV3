#!/usr/bin/env node
'use strict';

// Remediation CLI.
//
// Reads a remediation JSONL (path provided via --script), applies entries
// sequentially to per-region state files, and writes the resulting states
// back. Each entry has the shape:
//
//   {"region": "us-east", "tenant_id": "t-00023", "resource": "cpu_seconds", "delta": 1200}
//
// Delta may be positive (grant) or negative (claw back). Entries are
// applied in the order they appear in the script. If --interleave is set
// to a seeded shuffle, the CLI randomly permutes per-region groups before
// applying. This is how the chaos harness tests robustness of the schedule.
//
// Usage:
//   node tools/remediation-cli.js --script /app/remediation.jsonl \
//        --data-dir /app/data --state-out /app/applied_state.json
//   node tools/remediation-cli.js --script ... --interleave-seed 17
//
// After application, writes /app/applied_state.json mapping
// region -> tenant_id -> resource -> balance.

const fs = require('fs');
const path = require('path');
const { isSharedPoolResource } = require('../lib/resource-types');

function parseArgs(argv) {
  const out = {
    script: null,
    dataDir: '/app/data',
    stateOut: '/app/applied_state.json',
    interleaveSeed: null,
  };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--script') out.script = argv[++i];
    else if (a === '--data-dir') out.dataDir = argv[++i];
    else if (a === '--state-out') out.stateOut = argv[++i];
    else if (a === '--interleave-seed') out.interleaveSeed = parseInt(argv[++i], 10);
  }
  return out;
}

function mulberry32(seed) {
  let s = seed;
  return function () {
    s = (s + 0x6D2B79F5) | 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function shuffleWithinRegion(entries, seed) {
  const rng = mulberry32(seed);
  const byRegion = {};
  for (const e of entries) {
    if (!byRegion[e.region]) byRegion[e.region] = [];
    byRegion[e.region].push(e);
  }
  for (const r of Object.keys(byRegion)) {
    const arr = byRegion[r];
    for (let i = arr.length - 1; i > 0; i--) {
      const j = Math.floor(rng() * (i + 1));
      [arr[i], arr[j]] = [arr[j], arr[i]];
    }
  }
  // Stable round-robin reassembly so all regions get applied.
  const out = [];
  const keys = Object.keys(byRegion).sort();
  const idx = Object.fromEntries(keys.map(k => [k, 0]));
  while (out.length < entries.length) {
    for (const k of keys) {
      if (idx[k] < byRegion[k].length) {
        out.push(byRegion[k][idx[k]++]);
      }
    }
  }
  return out;
}

function loadState(region, dataDir) {
  const p = path.join(dataDir, 'regions', region, 'state.json');
  return JSON.parse(fs.readFileSync(p, 'utf8'));
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  if (!args.script) { console.error('--script required'); process.exit(2); }
  if (!fs.existsSync(args.script)) { console.error('script not found: ' + args.script); process.exit(2); }
  const pools = JSON.parse(fs.readFileSync(path.join(args.dataDir, 'shared_pools.json'), 'utf8'));
  const regions = fs.readdirSync(path.join(args.dataDir, 'regions')).sort();
  const states = {};
  for (const r of regions) states[r] = loadState(r, args.dataDir);

  let entries = [];
  for (const line of fs.readFileSync(args.script, 'utf8').split('\n')) {
    const t = line.trim();
    if (!t) continue;
    entries.push(JSON.parse(t));
  }
  if (args.interleaveSeed !== null) {
    entries = shuffleWithinRegion(entries, args.interleaveSeed);
  }

  const violations = [];
  for (const e of entries) {
    const s = states[e.region];
    if (!s) { violations.push({ reason: 'unknown_region', entry: e }); continue; }
    if (!s[e.tenant_id]) s[e.tenant_id] = {};
    const prev = s[e.tenant_id][e.resource] || 0;
    const next = prev + e.delta;
    if (next < 0) {
      violations.push({ reason: 'negative_balance', entry: e, prev, next });
      continue;
    }
    s[e.tenant_id][e.resource] = next;
  }

  fs.writeFileSync(args.stateOut, JSON.stringify({
    final_state: states,
    violations,
    entries_applied: entries.length,
  }, null, 2));
}

main();
