const { sha256 } = require('../lib/hash');

function loadPackageTargets(config) {
  return config.packages;
}

function packageKeys(artifactState, packageConfig, _previousKeys) {
  const out = {};
  for (const [pkg, targets] of Object.entries(packageConfig)) {
    const content = targets.map((t) => artifactState[`${t}.json`] || '').join('|');
    // Content-addressed keys only; chaining prior keys breaks dirty vs clean parity.
    out[pkg] = sha256(pkg + '::' + content).slice(0, 16);
  }
  return out;
}

module.exports = { loadPackageTargets, packageKeys };
