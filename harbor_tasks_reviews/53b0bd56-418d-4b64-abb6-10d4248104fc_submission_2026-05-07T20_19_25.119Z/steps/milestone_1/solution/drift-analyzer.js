#!/usr/bin/env node
'use strict';

// Oracle drift analyzer.
// Compares per-region state against canonical + initial_balances target
// and emits /app/drifted_tenants.json with classification.

const fs = require('fs');
const path = require('path');
const { canonicalBalances } = require(path.join(__dirname, 'spec', 'arbitration_spec'));
const { isSharedPoolResource } = require(path.join(__dirname, 'spec', 'lib', 'resource-types'));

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

  const out = [];
  for (const tenantId of Object.keys(tenants)) {
    const tenant = tenants[tenantId];
    const owner = tenant.owner_region;
    const target = {};
    for (const r of regions) {
      if (r === owner) {
        target[r] = canonical[tenantId];
      } else {
        target[r] = {};
        for (const resource of Object.keys(canonical[tenantId])) {
          target[r][resource] = 0;
        }
      }
    }
    const affected = new Set();
    const resourcesDiverging = new Set();
    for (const r of regions) {
      for (const resource of Object.keys(target[r])) {
        const cur = (regionStates[r][tenantId] || {})[resource] || 0;
        const tgt = target[r][resource] || 0;
        if (cur !== tgt) {
          affected.add(r);
          resourcesDiverging.add(resource);
        }
      }
    }
    if (affected.size === 0) continue;

    let kind;
    const nonPoolDiverging = Array.from(resourcesDiverging).filter(r => !isSharedPoolResource(r));
    const poolDiverging = Array.from(resourcesDiverging).filter(r => isSharedPoolResource(r));
    const ownerDiverges = affected.has(owner);
    const nonOwnerDiverges = Array.from(affected).some(r => r !== owner);

    if (nonPoolDiverging.length > 0 && ownerDiverges && !nonOwnerDiverges) {
      kind = 'owner_stale';
    } else if (nonPoolDiverging.length > 0 && nonOwnerDiverges) {
      kind = 'shadow';
    } else if (poolDiverging.length > 0) {
      kind = 'pool_drift';
    } else {
      kind = 'owner_stale';
    }

    out.push({
      tenant_id: tenantId,
      divergence_kind: kind,
      affected_regions: Array.from(affected).sort(),
    });
  }
  out.sort((a, b) => a.tenant_id < b.tenant_id ? -1 : 1);
  fs.writeFileSync('/app/drifted_tenants.json', JSON.stringify(out, null, 2));
  console.log(`Wrote ${out.length} drifted tenants.`);
}

main();
