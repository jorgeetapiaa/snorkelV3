#!/usr/bin/env node
'use strict';

// Invariant verifier.
//
// Checks a candidate final-state object against invariants:
//   I1: Per-tenant non-negative balances.
//   I2: Pool capacity respect (sum across all regions' pool-eligible
//       balances for a given pool does not exceed pool.capacity).
//   I3: Owner-region presence and non-owner zero: for each non-pool
//       resource, the owner region must hold the tenant's canonical value
//       and every non-owner region must hold zero.
//
// Usage: node tools/verifier.js --state /app/applied_state.json \
//            --canonical /app/canonical_state.json [--data-dir /app/data]

const fs = require('fs');
const path = require('path');
const { isSharedPoolResource } = require('../lib/resource-types');

function parseArgs(argv) {
  const out = { state: null, canonical: null, dataDir: '/app/data' };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--state') out.state = argv[++i];
    else if (a === '--canonical') out.canonical = argv[++i];
    else if (a === '--data-dir') out.dataDir = argv[++i];
  }
  return out;
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  const state = JSON.parse(fs.readFileSync(args.state, 'utf8')).final_state;
  const canonical = JSON.parse(fs.readFileSync(args.canonical, 'utf8'));
  const tenants = JSON.parse(fs.readFileSync(path.join(args.dataDir, 'tenants.json'), 'utf8'));
  const pools = JSON.parse(fs.readFileSync(path.join(args.dataDir, 'shared_pools.json'), 'utf8'));

  const violations = [];

  for (const region of Object.keys(state)) {
    for (const tenantId of Object.keys(state[region])) {
      for (const resource of Object.keys(state[region][tenantId])) {
        const v = state[region][tenantId][resource];
        if (v < 0) violations.push({ invariant: 'I1', region, tenantId, resource, value: v });
      }
    }
  }

  const poolTotals = {};
  for (const p of Object.keys(pools)) poolTotals[p] = 0;
  for (const region of Object.keys(state)) {
    for (const tenantId of Object.keys(state[region])) {
      for (const [poolId, pool] of Object.entries(pools)) {
        if (!pool.members.includes(tenantId)) continue;
        for (const resource of Object.keys(state[region][tenantId])) {
          if (!isSharedPoolResource(resource)) continue;
          poolTotals[poolId] += state[region][tenantId][resource];
        }
      }
    }
  }
  for (const [poolId, pool] of Object.entries(pools)) {
    if (poolTotals[poolId] > pool.capacity) {
      violations.push({ invariant: 'I2', poolId, usage: poolTotals[poolId], capacity: pool.capacity });
    }
  }

  for (const tenantId of Object.keys(tenants)) {
    const owner = tenants[tenantId].owner_region;
    for (const resource of Object.keys(canonical[tenantId] || {})) {
      if (isSharedPoolResource(resource)) continue;
      const ownerVal = (state[owner] && state[owner][tenantId] || {})[resource] || 0;
      const canonVal = canonical[tenantId][resource] || 0;
      if (ownerVal !== canonVal) {
        violations.push({ invariant: 'I3', tenantId, resource, owner, ownerVal, canonVal });
      }
      for (const r of Object.keys(state)) {
        if (r === owner) continue;
        const nonOwnerVal = ((state[r] || {})[tenantId] || {})[resource] || 0;
        if (nonOwnerVal !== 0) {
          violations.push({ invariant: 'I3', tenantId, resource, nonOwnerRegion: r, nonOwnerVal });
        }
      }
    }
  }

  console.log(JSON.stringify({ violations, ok: violations.length === 0 }, null, 2));
  process.exit(violations.length === 0 ? 0 : 1);
}

main();
