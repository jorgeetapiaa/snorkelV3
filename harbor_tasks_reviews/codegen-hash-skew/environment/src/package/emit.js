const { sha256 } = require('../lib/hash');

function packageDigest(artifacts, packageConfig, packageKeysMap) {
  const rows = [];
  for (const pkg of Object.keys(packageConfig).sort()) {
    const targets = packageConfig[pkg];
    const body = targets.map((t) => artifacts[`${t}.json`] || '').join('||');
    rows.push(`${pkg}:${packageKeysMap[pkg]}:${sha256(body).slice(0, 16)}`);
  }
  return sha256(rows.join('\n'));
}

module.exports = { packageDigest };
