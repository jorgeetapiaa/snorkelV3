#!/usr/bin/env node
'use strict';

// Oracle canonical computer.
// Delegates to the shipped arbitration CLI and writes /app/canonical_state.json.

const fs = require('fs');
const path = require('path');
const { canonicalBalances } = require(path.join(__dirname, 'spec', 'arbitration_spec'));

function main() {
  const dataDir = '/app/data';
  const tenants = JSON.parse(fs.readFileSync(path.join(dataDir, 'tenants.json'), 'utf8'));
  const pools = JSON.parse(fs.readFileSync(path.join(dataDir, 'shared_pools.json'), 'utf8'));
  const regions = fs.readdirSync(path.join(dataDir, 'regions')).sort();
  const canonical = canonicalBalances(dataDir, regions, tenants, pools);
  fs.writeFileSync('/app/canonical_state.json', JSON.stringify(canonical, null, 2));
  console.log(`Wrote canonical balances for ${Object.keys(canonical).length} tenants.`);
}

main();
