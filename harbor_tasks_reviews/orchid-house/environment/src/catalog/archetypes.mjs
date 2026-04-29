export const FAMILY_ARCHETYPES = {
  cattleya: {
    care: { water: 2, fertilizer: 3, light: 4 },
    growth: { bud: 24, bloom: 20, duration: 10 },
    value: 280,
    tags: ["bright", "showy", "collector"],
  },
  phalaenopsis: {
    care: { water: 3, fertilizer: 2, light: 2 },
    growth: { bud: 20, bloom: 18, duration: 12 },
    value: 190,
    tags: ["gift", "compact", "durable"],
  },
  dendrobium: {
    care: { water: 2, fertilizer: 3, light: 3 },
    growth: { bud: 18, bloom: 17, duration: 11 },
    value: 210,
    tags: ["bright", "durable", "showy"],
  },
  oncidium: {
    care: { water: 3, fertilizer: 3, light: 3 },
    growth: { bud: 19, bloom: 19, duration: 13 },
    value: 205,
    tags: ["spray", "gift", "fragrant"],
  },
  paphiopedilum: {
    care: { water: 4, fertilizer: 2, light: 1 },
    growth: { bud: 25, bloom: 20, duration: 9 },
    value: 230,
    tags: ["shade", "collector", "rare"],
  },
  vanda: {
    care: { water: 2, fertilizer: 4, light: 5 },
    growth: { bud: 27, bloom: 21, duration: 8 },
    value: 320,
    tags: ["bright", "rare", "showy"],
  },
  miltonia: {
    care: { water: 4, fertilizer: 3, light: 2 },
    growth: { bud: 21, bloom: 18, duration: 10 },
    value: 215,
    tags: ["misty", "fragrant", "gift"],
  },
  masdevallia: {
    care: { water: 5, fertilizer: 2, light: 1 },
    growth: { bud: 20, bloom: 17, duration: 9 },
    value: 235,
    tags: ["cool", "misty", "rare"],
  },
  brassia: {
    care: { water: 3, fertilizer: 3, light: 4 },
    growth: { bud: 23, bloom: 20, duration: 11 },
    value: 250,
    tags: ["spider", "collector", "showy"],
  },
  cymbidium: {
    care: { water: 3, fertilizer: 3, light: 3 },
    growth: { bud: 22, bloom: 19, duration: 12 },
    value: 225,
    tags: ["cool", "durable", "gift"],
  },
};

export const PROFILE_MODIFIERS = {
  star: {
    care: { water: 0, fertilizer: 0, light: 1 },
    growth: { bud: 0, bloom: 1, duration: 0 },
    value: 20,
    tags: ["bright", "showy"],
  },
  spray: {
    care: { water: 1, fertilizer: 0, light: 0 },
    growth: { bud: -1, bloom: 0, duration: 1 },
    value: 15,
    tags: ["gift", "fragrant"],
  },
  frilled: {
    care: { water: 0, fertilizer: 1, light: 0 },
    growth: { bud: 1, bloom: 1, duration: 0 },
    value: 28,
    tags: ["showy", "collector"],
  },
  spider: {
    care: { water: 0, fertilizer: 0, light: 1 },
    growth: { bud: 2, bloom: 1, duration: 0 },
    value: 25,
    tags: ["rare", "collector"],
  },
  wax: {
    care: { water: -1, fertilizer: 1, light: 0 },
    growth: { bud: 0, bloom: -1, duration: 2 },
    value: 18,
    tags: ["durable", "gift"],
  },
  ruffle: {
    care: { water: 0, fertilizer: 1, light: 1 },
    growth: { bud: 1, bloom: 1, duration: -1 },
    value: 32,
    tags: ["showy", "rare"],
  },
  cascade: {
    care: { water: 1, fertilizer: 0, light: -1 },
    growth: { bud: 0, bloom: 0, duration: 2 },
    value: 22,
    tags: ["gift", "misty"],
  },
  compact: {
    care: { water: 0, fertilizer: 0, light: 0 },
    growth: { bud: -1, bloom: -1, duration: 1 },
    value: 14,
    tags: ["compact", "gift"],
  },
};
