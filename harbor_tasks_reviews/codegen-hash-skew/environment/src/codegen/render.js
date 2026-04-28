function renderArtifact(file, schema, fingerprints) {
  const importFingerprints = schema.imports.map((dep) => fingerprints[dep] || 'missing').sort();
  const lines = [
    `target=${file}`,
    `name=${schema.name}`,
    `symbols=${[...schema.symbols].sort().join(',')}`,
    `deps=${[...schema.imports].sort().join(',')}`,
    `dep_fp=${importFingerprints.join(',')}`
  ];
  return lines.join('\n');
}

module.exports = { renderArtifact };
