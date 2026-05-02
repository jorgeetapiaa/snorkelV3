const SWITCH_COSTS = {
  neutral: { bright: 0, fruit: 0, green: 0, wood: 0, resin: 0, gourmand: 0, spice: 0 },
  bright: { bright: 0, fruit: 1, green: 1, wood: 4, resin: 5, gourmand: 4, spice: 3 },
  fruit: { bright: 1, fruit: 0, green: 2, wood: 4, resin: 4, gourmand: 3, spice: 3 },
  green: { bright: 1, fruit: 2, green: 0, wood: 3, resin: 4, gourmand: 5, spice: 3 },
  wood: { bright: 4, fruit: 4, green: 3, wood: 0, resin: 2, gourmand: 3, spice: 2 },
  resin: { bright: 5, fruit: 4, green: 4, wood: 2, resin: 0, gourmand: 2, spice: 1 },
  gourmand: { bright: 4, fruit: 3, green: 5, wood: 3, resin: 2, gourmand: 0, spice: 2 },
  spice: { bright: 3, fruit: 3, green: 3, wood: 2, resin: 1, gourmand: 2, spice: 0 },
};

export function familySwitchCost(fromFamily, toFamily) {
  return SWITCH_COSTS[fromFamily]?.[toFamily] ?? 3;
}
