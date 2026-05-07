#!/usr/bin/env node
'use strict';

// Oracle remediation planner.
// Emits /app/remediation.jsonl. For each (region, tenant, resource), computes
// delta = target - current, where target is:
//   target[owner][tenant] = canonical[tenant]
//   target[non-owner][tenant] = zero (all resources drain from non-owner regions)
// Orders entries so that invariants hold at every step:
//   - all NEGATIVE deltas first (releases free pool capacity)
//   - then POSITIVE deltas (grants consume capacity)
// Within each group, sorts by region, tenant_id, resource for determinism.

const fs = require('fs');
const path = require('path');
const { canonicalBalances } = require(path.join(__dirname, 'spec', 'arbitration_spec'));

function main() {
  const dataDir = '/app/data';
  const tenants = JSON.parse(fs.readFileSync(path.join(dataDir, 'tenants.json'), 'utf8'));
  const pools = JSON.parse(fs.readFileSync(path.join(dataDir, 'shared_pools.json'), 'utf8'));
  const regions = fs.readdirSync(path.join(dataDir, 'regions')).sort();
  const canonical = canonicalBalances(dataDir, regions, tenants, pools);

  const regionStates = {};
  for (const r of regions) {
    regionStates[r] = JSON.parse(fs.readFileSync(path.join(dataDir, 'regions', r, 'state.json'), 'utf8'));
  }

  const entries = [];
  for (const tenantId of Object.keys(tenants)) {
    const tenant = tenants[tenantId];
    const owner = tenant.owner_region;
    for (const r of regions) {
      let target;
      if (r === owner) {
        target = canonical[tenantId];
      } else {
        target = {};
        for (const resource of Object.keys(canonical[tenantId])) target[resource] = 0;
      }
      const cur = regionStates[r][tenantId] || {};
      for (const resource of Object.keys(target)) {
        const delta = (target[resource] || 0) - (cur[resource] || 0);
        if (delta === 0) continue;
        entries.push({ region: r, tenant_id: tenantId, resource, delta });
      }
    }
  }

  const negatives = entries.filter(e => e.delta < 0);
  const positives = entries.filter(e => e.delta > 0);
  const cmp = (a, b) => {
    if (a.region !== b.region) return a.region < b.region ? -1 : 1;
    if (a.tenant_id !== b.tenant_id) return a.tenant_id < b.tenant_id ? -1 : 1;
    return a.resource < b.resource ? -1 : 1;
  };
  negatives.sort(cmp);
  positives.sort(cmp);

  const ordered = [...negatives, ...positives];
  const lines = ordered.map(e => JSON.stringify(e)).join('\n') + '\n';
  fs.writeFileSync('/app/remediation.jsonl', lines);
  console.log(`Wrote ${ordered.length} remediation entries (${negatives.length} releases, ${positives.length} grants).`);
}

main();
