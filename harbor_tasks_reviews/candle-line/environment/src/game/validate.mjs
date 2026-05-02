import { HttpError } from "../http/errors.mjs";
import { MAX_PRODUCTIONS, MAX_PURCHASES, MAX_SAMPLERS } from "./constants.mjs";
import { batchSpecs } from "../production/batching.mjs";

function expectArray(value, field) {
  if (value == null) return [];
  if (!Array.isArray(value)) throw new HttpError(400, `${field} must be an array`);
  return value;
}

export function validateActionPayload(payload, game) {
  if (payload == null || typeof payload !== "object" || Array.isArray(payload)) {
    throw new HttpError(400, "payload must be an object");
  }

  const samplers = expectArray(payload.samplers, "samplers");
  const purchases = expectArray(payload.purchases, "purchases");
  const productions = expectArray(payload.productions, "productions");
  if (samplers.length > MAX_SAMPLERS) throw new HttpError(400, "too many samplers");
  if (purchases.length > MAX_PURCHASES) throw new HttpError(400, "too many purchases");
  if (productions.length > MAX_PRODUCTIONS) throw new HttpError(400, "too many productions");

  const marketIds = new Set(game.marketOffers.map((offer) => offer.lotId));
  const inventoryIds = new Set(game.inventory.map((lot) => lot.inventoryLotId));
  const candleIds = new Set(game.catalog.map((item) => item.candleId));

  for (const lotId of samplers) {
    if (typeof lotId !== "string" || !marketIds.has(lotId)) throw new HttpError(400, "invalid sampler lot_id");
  }

  for (const purchase of purchases) {
    if (!purchase || typeof purchase !== "object") throw new HttpError(400, "invalid purchase");
    if (!marketIds.has(purchase.lot_id)) throw new HttpError(400, "invalid purchase lot_id");
    if (!Number.isInteger(purchase.units) || purchase.units <= 0) throw new HttpError(400, "purchase units must be positive integers");
    const offer = game.marketOffers.find((item) => item.lotId === purchase.lot_id);
    if (purchase.units > offer.quantity) throw new HttpError(400, "purchase units exceed lot quantity");
  }

  for (const production of productions) {
    if (!production || typeof production !== "object") throw new HttpError(400, "invalid production");
    if (!candleIds.has(production.candle_id)) throw new HttpError(400, "invalid candle_id");
    if (!batchSpecs(production.size)) throw new HttpError(400, "invalid batch size");
    if (!inventoryIds.has(production.wax_lot_id)) throw new HttpError(400, "invalid wax_lot_id");
    const waxLot = game.inventory.find((lot) => lot.inventoryLotId === production.wax_lot_id);
    if (waxLot.kind !== "wax") throw new HttpError(400, "wax_lot_id must reference a wax lot");
    const fragrance = expectArray(production.fragrance, "fragrance");
    if (fragrance.length < 1 || fragrance.length > 3) throw new HttpError(400, "fragrance must have 1 to 3 lots");
    const spec = batchSpecs(production.size);
    let totalUnits = 0;
    if (waxLot.quantity < spec.waxNeed) throw new HttpError(400, "insufficient wax inventory");
    for (const entry of fragrance) {
      if (!entry || typeof entry !== "object") throw new HttpError(400, "invalid fragrance entry");
      if (!inventoryIds.has(entry.lot_id)) throw new HttpError(400, "invalid fragrance lot_id");
      if (!Number.isInteger(entry.units) || entry.units <= 0) throw new HttpError(400, "fragrance units must be positive integers");
      const lot = game.inventory.find((item) => item.inventoryLotId === entry.lot_id);
      if (lot.kind !== "scent") throw new HttpError(400, "fragrance lot must reference scent inventory");
      if (lot.quantity < entry.units) throw new HttpError(400, "insufficient scent inventory");
      totalUnits += entry.units;
    }
    const target = game.catalog.find((item) => item.candleId === production.candle_id);
    if (totalUnits !== target.fragranceNeed) {
      throw new HttpError(400, `fragrance units must total ${target.fragranceNeed}`);
    }
  }
}
