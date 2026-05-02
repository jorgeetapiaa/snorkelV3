import { SUPPLIER_PROFILES } from "../scents/archetypes.mjs";

export function pickSupplier(rng) {
  return rng.pick(SUPPLIER_PROFILES);
}
