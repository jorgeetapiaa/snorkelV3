function buildReverseGraph(schemas) {
  const reverse = {};
  for (const key of Object.keys(schemas)) {
    reverse[key] = [];
  }
  for (const [file, schema] of Object.entries(schemas)) {
    for (const dep of schema.imports) {
      if (reverse[dep]) {
        reverse[dep].push(file);
      }
    }
  }
  return reverse;
}

function impactedTargets(schemas, changedFiles) {
  const reverse = buildReverseGraph(schemas);
  const impacted = new Set(changedFiles);
  for (const changed of changedFiles) {
    for (const consumer of reverse[changed] || []) {
      impacted.add(consumer);
    }
  }
  return Array.from(impacted).sort();
}

module.exports = { impactedTargets };
