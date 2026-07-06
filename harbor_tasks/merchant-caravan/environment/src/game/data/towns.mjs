// Town catalogue. Each town produces a couple of goods and demands a couple of
// others. A town's own produce is cheap there (its price is multiplied by the
// produce factor, below one), and a good a town demands is dear there (multiplied
// by the demand factor, above one); everything else trades near its base value.
// Because every good is produced in some towns and demanded in others, the map
// defines a set of trade lanes: buy a good where it is produced and sell it where
// it is demanded, several stops later.
export const TOWNS = {
  rivergate: { name: "rivergate", produces: ["grain", "salt"], demands: ["silk", "gems"] },
  highfen: { name: "highfen", produces: ["cloth", "iron"], demands: ["spice", "tea"] },
  sunmarket: { name: "sunmarket", produces: ["spice", "tea"], demands: ["iron", "grain"] },
  coldharbor: { name: "coldharbor", produces: ["cloth", "salt"], demands: ["gems", "silk"] },
  ashford: { name: "ashford", produces: ["iron", "grain"], demands: ["cloth", "tea"] },
  kingsreach: { name: "kingsreach", produces: ["silk", "gems"], demands: ["grain", "salt", "iron"] },
};

export const TOWN_IDS = Object.keys(TOWNS);
export const TOWN_INDEX = Object.fromEntries(TOWN_IDS.map((id, i) => [id, i]));

// Multipliers applied to a good's base price at a town, by supply and demand.
export const PRODUCE_FACTOR = 0.7;
export const DEMAND_FACTOR = 1.35;

export function townData(id) {
  const entry = TOWNS[id];
  if (!entry) throw new Error(`unknown town ${id}`);
  return entry;
}
