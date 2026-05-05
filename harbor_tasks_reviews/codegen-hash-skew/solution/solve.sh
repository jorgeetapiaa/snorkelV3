#!/bin/bash
set -euo pipefail

cat > /app/environment/src/graph/resolver.js <<'EOF'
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
  const queue = [...changedFiles];
  while (queue.length > 0) {
    const cur = queue.shift();
    for (const consumer of reverse[cur] || []) {
      if (!impacted.has(consumer)) {
        impacted.add(consumer);
        queue.push(consumer);
      }
    }
  }
  return Array.from(impacted).sort();
}

module.exports = { impactedTargets };
EOF

cat > /app/environment/src/codegen/fingerprint.js <<'EOF'
const { sha256 } = require('../lib/hash');

function canonicalSchema(schema) {
  return JSON.stringify({
    name: schema.name,
    symbols: [...schema.symbols].sort(),
    imports: [...schema.imports].sort()
  });
}

function computeFingerprints(schemas) {
  const keys = Object.keys(schemas).sort();
  const cache = {};

  function digestFor(key, stack) {
    if (cache[key]) {
      return cache[key];
    }
    if (stack.has(key)) {
      return sha256('cycle:' + key).slice(0, 20);
    }
    stack.add(key);
    const schema = schemas[key];
    const imported = [...schema.imports].sort().map((dep) => digestFor(dep, stack));
    const local = canonicalSchema(schema) + '|' + imported.join(',');
    const out = sha256(local).slice(0, 20);
    stack.delete(key);
    cache[key] = out;
    return out;
  }

  const out = {};
  for (const key of keys) {
    out[key] = digestFor(key, new Set());
  }
  return out;
}

module.exports = { computeFingerprints };
EOF

# bundle/plan.js already keys packages from current artifact text; no change needed.

# Keep verifier-anchored task fixtures/tool entrypoints unchanged.

node /app/tools/emit-report.js /app/output/build-report.json >/dev/null
