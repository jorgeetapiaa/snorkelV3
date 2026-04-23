const { computeFingerprints } = require('./fingerprint');
const { renderArtifact } = require('./render');

function runCodegen(schemas, rebuildTargets, previousState) {
  const fingerprints = computeFingerprints(schemas);
  const nextArtifacts = { ...(previousState.artifacts || {}) };
  const rebuilt = [];

  const targetSet = new Set(rebuildTargets);
  for (const [file, schema] of Object.entries(schemas)) {
    if (targetSet.has(file)) {
      nextArtifacts[file] = renderArtifact(file, schema, fingerprints);
      rebuilt.push(file);
    }
  }

  return {
    artifacts: nextArtifacts,
    fingerprints,
    rebuilt: rebuilt.sort()
  };
}

module.exports = { runCodegen };
