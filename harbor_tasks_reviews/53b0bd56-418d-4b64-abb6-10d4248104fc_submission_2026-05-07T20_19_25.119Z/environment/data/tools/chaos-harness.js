#!/usr/bin/env node
'use strict';

// Chaos harness.
//
// Applies a remediation script under N randomized per-region interleavings
// and verifies invariants each time. Emits a summary with
// per-run violation counts.
//
// Usage: node tools/chaos-harness.js --script /app/remediation.jsonl \
//        --canonical /app/canonical_state.json --runs 12

const { execFileSync } = require('child_process');
const fs = require('fs');
const path = require('path');

function parseArgs(argv) {
  const out = {
    script: null,
    canonical: null,
    runs: 8,
    dataDir: '/app/data',
  };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--script') out.script = argv[++i];
    else if (a === '--canonical') out.canonical = argv[++i];
    else if (a === '--runs') out.runs = parseInt(argv[++i], 10);
    else if (a === '--data-dir') out.dataDir = argv[++i];
  }
  return out;
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  const toolsDir = path.join(args.dataDir, 'tools');
  const results = [];
  for (let r = 0; r < args.runs; r++) {
    const seed = 101 + r * 7;
    const stateOut = `/tmp/chaos-state-${seed}.json`;
    try {
      execFileSync('node', [
        path.join(toolsDir, 'remediation-cli.js'),
        '--script', args.script,
        '--data-dir', args.dataDir,
        '--state-out', stateOut,
        '--interleave-seed', String(seed),
      ], { stdio: 'pipe' });
    } catch (e) {
      results.push({ seed, remediation_error: String(e) });
      continue;
    }
    let verifyViolations = null;
    try {
      execFileSync('node', [
        path.join(toolsDir, 'verifier.js'),
        '--state', stateOut,
        '--canonical', args.canonical,
        '--data-dir', args.dataDir,
      ], { stdio: 'pipe' });
      verifyViolations = [];
    } catch (e) {
      const stdout = e.stdout ? e.stdout.toString() : '';
      try {
        const parsed = JSON.parse(stdout);
        verifyViolations = parsed.violations;
      } catch (_) {
        verifyViolations = [{ unparseable: stdout }];
      }
    }
    const appliedState = JSON.parse(fs.readFileSync(stateOut, 'utf8'));
    results.push({
      seed,
      remediation_violations: appliedState.violations.length,
      invariant_violations: verifyViolations ? verifyViolations.length : -1,
    });
  }
  const total = results.reduce((acc, r) => acc + (r.invariant_violations || 0) + (r.remediation_violations || 0), 0);
  console.log(JSON.stringify({ runs: args.runs, results, total_violations: total }, null, 2));
  process.exit(total === 0 ? 0 : 1);
}

main();
