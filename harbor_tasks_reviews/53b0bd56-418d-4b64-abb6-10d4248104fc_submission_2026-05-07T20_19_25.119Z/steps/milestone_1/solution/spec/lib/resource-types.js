'use strict';

// Resource types that tenants consume.
// Each type has a base unit and whether it belongs to a shared pool.
const RESOURCES = Object.freeze({
  cpu_seconds: {
    unit: 'seconds',
    shared_pool_eligible: false,
  },
  storage_bytes: {
    unit: 'bytes',
    shared_pool_eligible: true,
  },
});

function isValidResource(name) {
  return Object.prototype.hasOwnProperty.call(RESOURCES, name);
}

function isSharedPoolResource(name) {
  return RESOURCES[name] && RESOURCES[name].shared_pool_eligible;
}

module.exports = { RESOURCES, isValidResource, isSharedPoolResource };
