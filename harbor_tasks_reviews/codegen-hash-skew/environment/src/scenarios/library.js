const { readJson } = require('../lib/io');
const path = require('path');

function loadEdits(root, name) {
  return readJson(path.join(root, `environment/fixtures/edits/${name}.json`));
}

function scenarioSpec(root, name) {
  if (name === 'direct_edit') {
    return { name, edits: [loadEdits(root, 'direct_api_add_symbol')] };
  }
  if (name === 'transitive_edit') {
    return { name, edits: [loadEdits(root, 'transitive_base_add_symbol')] };
  }
  if (name === 'matrix_a') {
    return { name, edits: loadEdits(root, 'matrix_a') };
  }
  if (name === 'matrix_b') {
    return { name, edits: loadEdits(root, 'matrix_b') };
  }
  throw new Error(`unknown scenario ${name}`);
}

module.exports = { scenarioSpec };
