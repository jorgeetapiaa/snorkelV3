import { createMarketOffers } from "./catalog.mjs";
import { makeId } from "../util/ids.mjs";

export function createSeedInventory(rng, counters) {
  const offers = createMarketOffers(rng, counters);
  const immediate = offers.filter((offer) => offer.arrivalWeeks === 0);
  const wax = immediate.filter((offer) => offer.kind === "wax").slice(0, 2);
  const scents = immediate.filter((offer) => offer.kind === "scent").slice(0, 4);
  const chosen = [...wax, ...scents];
  return chosen.map((offer) => ({
    inventoryLotId: makeId("inv", counters.nextInventoryId++),
    sourceLotId: offer.lotId,
    displayName: offer.displayName,
    kind: offer.kind,
    waxType: offer.waxType || null,
    family: offer.family,
    role: offer.role,
    supplier: offer.supplier,
    reliability: offer.reliability,
    quantity: offer.kind === "wax" ? Math.max(18, Math.round(offer.quantity * 0.75)) : Math.max(8, Math.round(offer.quantity * 0.7)),
    observedProfile: offer.observedProfile,
    trueProfile: offer.trueProfile,
    uncertainty: offer.uncertainty,
    storageRisk: offer.storageRisk,
    contaminationIndex: offer.contaminationIndex,
    costBasis: offer.costPerUnit,
    ageWeeks: 0,
  }));
}
