import { makeId } from "../util/ids.mjs";
import { round } from "../util/math.mjs";
import { pickSupplier } from "./suppliers.mjs";
import { SCENT_COMPONENTS, WAX_BASES } from "../scents/archetypes.mjs";
import { jitterProfile, profileLabel } from "../scents/profiles.mjs";

function waxOffer(index, rng, counters) {
  const template = rng.pick(WAX_BASES);
  const supplier = pickSupplier(rng);
  const uncertainty = round(rng.float(0.05, 0.12), 3);
  return {
    lotId: makeId("lot", counters.nextLotId++),
    displayName: `${template.waxType} wax`,
    kind: "wax",
    waxType: template.waxType,
    family: template.familyBias,
    role: "base",
    supplier: supplier.name,
    reliability: supplier.reliability,
    quantity: rng.int(36, 96),
    costPerUnit: round(template.costPerUnit * supplier.priceBias * rng.float(0.92, 1.12), 2),
    arrivalWeeks: rng.chance(0.28) ? 1 : 0,
    sampleCost: 24,
    storageRisk: round(rng.float(0.01, 0.04), 3),
    contaminationIndex: round(rng.float(0.08, 0.22), 3),
    uncertainty,
    observedProfile: profileLabel(jitterProfile(template.profile, rng, uncertainty)),
    trueProfile: jitterProfile(template.profile, rng, supplier.drift),
    sequence: index,
  };
}

function scentOffer(index, rng, counters) {
  const template = rng.pick(SCENT_COMPONENTS);
  const supplier = pickSupplier(rng);
  const uncertainty = round(rng.float(0.08, 0.2), 3);
  const supplierDrift = supplier.drift + rng.float(0, 0.03);
  return {
    lotId: makeId("lot", counters.nextLotId++),
    displayName: template.name,
    kind: "scent",
    family: template.family,
    role: template.role,
    supplier: supplier.name,
    reliability: supplier.reliability,
    quantity: rng.int(10, 34),
    costPerUnit: round((4.8 + template.profile[3] * 2.2 + template.profile[2] * 1.8 + template.profile[5] * 1.3) * supplier.priceBias * rng.float(0.85, 1.14), 2),
    arrivalWeeks: rng.chance(0.36) ? (rng.chance(0.2) ? 2 : 1) : 0,
    sampleCost: 32,
    storageRisk: round(rng.float(0.02, 0.08), 3),
    contaminationIndex: round(rng.float(0.06, 0.28), 3),
    uncertainty,
    observedProfile: profileLabel(jitterProfile(template.profile, rng, uncertainty)),
    trueProfile: jitterProfile(template.profile, rng, supplierDrift),
    sequence: index,
  };
}

export function createMarketOffers(rng, counters) {
  const offers = [];
  for (let index = 0; index < 2; index += 1) offers.push(waxOffer(index, rng, counters));
  for (let index = 0; index < 7; index += 1) offers.push(scentOffer(index, rng, counters));
  return rng.shuffle(offers);
}
