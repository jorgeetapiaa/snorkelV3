export const SPECIES = Object.freeze({
  emberwing: Object.freeze({ meal: "meat", pen: "warm" }),
  tidefin: Object.freeze({ meal: "fish", pen: "cool" }),
  mossback: Object.freeze({ meal: "herbs", pen: "grove" }),
  stormcrest: Object.freeze({ meal: "fish", pen: "warm" }),
});

export const MEALS = Object.freeze(["meat", "fish", "herbs", "none"]);
export const PENS = Object.freeze(["warm", "cool", "grove"]);
export const ACTIVITIES = Object.freeze(["rest", "bond", "train", "nest", "brood"]);

const OFFSPRING = Object.freeze({
  "emberwing:emberwing": "emberwing",
  "emberwing:mossback": "stormcrest",
  "emberwing:stormcrest": "emberwing",
  "emberwing:tidefin": "stormcrest",
  "mossback:mossback": "mossback",
  "mossback:stormcrest": "mossback",
  "mossback:tidefin": "tidefin",
  "stormcrest:stormcrest": "stormcrest",
  "stormcrest:tidefin": "stormcrest",
  "tidefin:tidefin": "tidefin",
});

export function offspringSpecies(left, right) {
  return OFFSPRING[[left, right].sort().join(":")];
}
