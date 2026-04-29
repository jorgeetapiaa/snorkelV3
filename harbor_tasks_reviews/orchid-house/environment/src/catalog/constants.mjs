export const ORCHID_FAMILIES = [
  "cattleya",
  "phalaenopsis",
  "dendrobium",
  "oncidium",
  "paphiopedilum",
  "vanda",
  "miltonia",
  "masdevallia",
  "brassia",
  "cymbidium",
];

export const BLOOM_PROFILES = [
  "star",
  "spray",
  "frilled",
  "spider",
  "wax",
  "ruffle",
  "cascade",
  "compact",
];

export const TAG_POOL = [
  "cool",
  "warm",
  "misty",
  "bright",
  "shade",
  "compact",
  "showy",
  "rare",
  "gift",
  "collector",
  "fragrant",
  "durable",
];

export const MARKET_PHASES = [
  { name: "collector", tag_weights: { rare: 0.22, collector: 0.18, showy: 0.08 } },
  { name: "gift", tag_weights: { gift: 0.24, compact: 0.12, fragrant: 0.1 } },
  { name: "showcase", tag_weights: { showy: 0.22, bright: 0.1, spray: 0.08 } },
  { name: "steady", tag_weights: { durable: 0.16, compact: 0.08, misty: 0.05 } },
];
