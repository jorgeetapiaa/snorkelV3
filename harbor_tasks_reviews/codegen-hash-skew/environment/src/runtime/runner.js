const path = require('path');
const { readJson } = require('../lib/io');
const { loadSchemas, applyEdit } = require('../schema/load');
const { impactedTargets } = require('../graph/resolver');
const { runCodegen } = require('../codegen/engine');
const { loadPackageTargets, packageKeys } = require('../bundle/plan');
const { packageDigest } = require('../package/emit');
const { emptyState } = require('./state');

function runBuild({ root, mode, edits, previousState }) {
  const schemasDir = path.join(root, 'environment/fixtures/schemas');
  const schemas = loadSchemas(schemasDir);
  const editedSchemas = edits.reduce((acc, e) => applyEdit(acc, e), schemas);

  const state = previousState || emptyState();
  const packageCfg = loadPackageTargets(readJson(path.join(root, 'environment/src/config/packages.json')));

  const rebuildTargets = mode === 'clean'
    ? Object.keys(editedSchemas)
    : impactedTargets(editedSchemas, edits.map((e) => e.file));

  const codegen = runCodegen(editedSchemas, rebuildTargets, state);
  const nextPackageKeys = packageKeys(codegen.artifacts, packageCfg, state.packageKeys);
  const digest = packageDigest(codegen.artifacts, packageCfg, nextPackageKeys);

  return {
    artifacts: codegen.artifacts,
    packageKeys: nextPackageKeys,
    fingerprints: codegen.fingerprints,
    rebuilt: codegen.rebuilt,
    digest
  };
}

module.exports = { runBuild };
