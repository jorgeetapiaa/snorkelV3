import { makeId } from "../util/ids.mjs";
import { TARGET_SCENTS } from "../scents/archetypes.mjs";

export function createCandleCatalog() {
  return TARGET_SCENTS.map((item, index) => ({
    candleId: makeId("candle", index + 1),
    ...item,
  }));
}
