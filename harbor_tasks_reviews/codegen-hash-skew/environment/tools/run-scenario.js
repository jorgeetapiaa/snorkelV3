#!/usr/bin/env node
const { scenarioSpec } = require('/app/environment/src/scenarios/library');
const { runBuild } = require('/app/environment/src/runtime/runner');

const root = '/app';
const name = process.argv[2] || 'direct_edit';

const diskBaseline = runBuild({ root, mode: 'clean', edits: [], previousState: undefined });
const scenario = scenarioSpec(root, name);
const golden = runBuild({ root, mode: 'clean', edits: scenario.edits, previousState: undefined });
const dirty = runBuild({ root, mode: 'dirty', edits: scenario.edits, previousState: diskBaseline });

process.stdout.write(JSON.stringify({
  scenario: name,
  baseline_digest: golden.digest,
  dirty_digest: dirty.digest,
  rebuilt: dirty.rebuilt,
  package_keys: dirty.packageKeys,
  matches_baseline: golden.digest === dirty.digest
}, null, 2));
