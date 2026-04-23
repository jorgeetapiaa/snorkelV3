const { sha256 } = require('../lib/hash');

function canonicalSchema(schema) {
  return JSON.stringify({
    name: schema.name,
    symbols: [...schema.symbols].sort(),
    imports: [...schema.imports].sort()
  });
}

function computeFingerprints(schemas) {
  const out = {};
  const keys = Object.keys(schemas).sort();
  for (const key of keys) {
    const local = canonicalSchema(schemas[key]);
    out[key] = sha256(local).slice(0, 20);
  }
  return out;
}

module.exports = { computeFingerprints };
