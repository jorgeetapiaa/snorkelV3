#!/usr/bin/env node
const fs = require('fs');
const path = require('path');
const { scenarioSpec } = require('/app/environment/src/scenarios/library');
const { runBuild } = require('/app/environment/src/runtime/runner');

const root = '/app';
const outPath = process.argv[2] || '/app/output/build-report.json';

const diskBaseline = runBuild({ root, mode: 'clean', edits: [], previousState: undefined });
const cleanRepeat = runBuild({ root, mode: 'clean', edits: [], previousState: undefined });

const directSpec = scenarioSpec(root, 'direct_edit');
const directGolden = runBuild({ root, mode: 'clean', edits: directSpec.edits, previousState: undefined });
const directDirty = runBuild({ root, mode: 'dirty', edits: directSpec.edits, previousState: diskBaseline });

const transSpec = scenarioSpec(root, 'transitive_edit');
const transGolden = runBuild({ root, mode: 'clean', edits: transSpec.edits, previousState: undefined });
const transDirty = runBuild({ root, mode: 'dirty', edits: transSpec.edits, previousState: diskBaseline });

const matrixASpec = scenarioSpec(root, 'matrix_a');
const matrixBSpec = scenarioSpec(root, 'matrix_b');
const matrixADirty = runBuild({ root, mode: 'dirty', edits: matrixASpec.edits, previousState: diskBaseline });
const matrixBDirty = runBuild({ root, mode: 'dirty', edits: matrixBSpec.edits, previousState: diskBaseline });

const report = {
  baseline_digest: diskBaseline.digest,
  clean_repeat_digest: cleanRepeat.digest,
  scenarios: {
    direct_edit: {
      digest: directDirty.digest,
      rebuilt: directDirty.rebuilt,
      matches_baseline: directGolden.digest === directDirty.digest
    },
    transitive_edit: {
      digest: transDirty.digest,
      rebuilt: transDirty.rebuilt,
      matches_baseline: transGolden.digest === transDirty.digest
    },
    edit_matrix: {
      digest: matrixADirty.digest,
      rebuilt: matrixADirty.rebuilt,
      matches_baseline: matrixADirty.digest === matrixBDirty.digest
    }
  },
  package_keys: directDirty.packageKeys
};

fs.mkdirSync(path.dirname(outPath), { recursive: true });
fs.writeFileSync(outPath, JSON.stringify(report, null, 2));
process.stdout.write(JSON.stringify(report));
