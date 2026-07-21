import {
  ACTIVITIES,
  MEALS,
  PENS,
  SPECIES,
  offspringSpecies,
} from "./catalog.mjs";

const CARE_KEYS = ["assignments", "day", "pair", "type"];
const ASSIGNMENT_KEYS = ["activity", "dragon_id", "meal", "pen"];
const PAIR_KEYS = ["left", "right"];
const RESPONSE_KEYS = ["choice", "day", "target", "type"];
const RESPONSE_CHOICES = new Set([
  "observe",
  "medicine",
  "fumigate",
  "reinforce",
  "soothe",
  "guard",
]);
const STORE_KEYS = ["coal", "fish", "herbs", "meat", "medicine"];

function isObject(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

function requireKeys(value, keys, label) {
  if (!isObject(value)) throw new Error(`${label} must be an object`);
  const actual = Object.keys(value).sort();
  const expected = [...keys].sort();
  if (JSON.stringify(actual) !== JSON.stringify(expected)) {
    throw new Error(`${label} must have exactly ${expected.join(", ")}`);
  }
  return value;
}

function integer(value, label, minimum = 0) {
  if (!Number.isInteger(value) || value < minimum) {
    throw new Error(`${label} must be an integer at least ${minimum}`);
  }
  return value;
}

function clamp(value) {
  return Math.max(0, Math.min(100, value));
}

function deepFreeze(value) {
  if (value && typeof value === "object" && !Object.isFrozen(value)) {
    Object.freeze(value);
    for (const child of Object.values(value)) deepFreeze(child);
  }
  return value;
}

function publicDragon(dragon) {
  return {
    id: dragon.id,
    species: dragon.species,
    age: dragon.age,
    health: dragon.health,
    trust: dragon.trust,
    training: dragon.training,
    hunger: dragon.hunger,
    temper: dragon.temper,
    nest_cooldown: dragon.nest_cooldown,
  };
}

function publicState(state) {
  return {
    dragons: state.dragons.map(publicDragon),
    eggs: state.eggs.map((egg) => ({ ...egg })),
    stores: { ...state.stores },
    hatched: state.hatched,
  };
}

function validateCampaign(raw) {
  const campaign = requireKeys(
    structuredClone(raw),
    [
      "campaign_id",
      "days",
      "deliveries",
      "dragons",
      "events",
      "pen_capacity",
      "staff_per_day",
      "starting_stores",
      "target_hatchlings",
      "target_score",
      "weather",
    ],
    "campaign",
  );
  if (typeof campaign.campaign_id !== "string" || !campaign.campaign_id) {
    throw new Error("campaign_id must be a nonempty string");
  }
  integer(campaign.days, "days", 1);
  integer(campaign.staff_per_day, "staff_per_day", 1);
  integer(campaign.target_hatchlings, "target_hatchlings", 1);
  integer(campaign.target_score, "target_score", 0);
  if (
    !Array.isArray(campaign.weather) ||
    !Array.isArray(campaign.events) ||
    !Array.isArray(campaign.deliveries) ||
    campaign.weather.length !== campaign.days ||
    campaign.events.length !== campaign.days ||
    campaign.deliveries.length !== campaign.days
  ) {
    throw new Error("weather, events, and deliveries must contain one entry per day");
  }
  requireKeys(campaign.pen_capacity, PENS, "pen_capacity");
  requireKeys(campaign.starting_stores, STORE_KEYS, "starting_stores");
  for (const [name, value] of Object.entries(campaign.pen_capacity)) {
    integer(value, `pen_capacity.${name}`, 0);
  }
  for (const [name, value] of Object.entries(campaign.starting_stores)) {
    integer(value, `starting_stores.${name}`, 0);
  }
  const ids = new Set();
  campaign.dragons = campaign.dragons.map((rawDragon, index) => {
    const dragon = requireKeys(
      rawDragon,
      ["age", "health", "hunger", "id", "species", "temper", "training", "trust"],
      `dragons[${index}]`,
    );
    if (typeof dragon.id !== "string" || !dragon.id || ids.has(dragon.id)) {
      throw new Error(`dragons[${index}].id must be unique`);
    }
    ids.add(dragon.id);
    if (!SPECIES[dragon.species]) throw new Error(`unknown species ${dragon.species}`);
    integer(dragon.age, `dragons[${index}].age`, 0);
    for (const field of ["health", "hunger", "temper", "training", "trust"]) {
      integer(dragon[field], `dragons[${index}].${field}`, 0);
      if (dragon[field] > 100) throw new Error(`${field} cannot exceed 100`);
    }
    return { ...dragon, nest_cooldown: 0 };
  });
  return campaign;
}

function morningObservation(campaign, state, day) {
  return deepFreeze({
    type: "morning",
    campaign_id: campaign.campaign_id,
    day: day + 1,
    days_total: campaign.days,
    weather: campaign.weather[day],
    weather_forecast: [...campaign.weather],
    delivery_forecast: campaign.deliveries.map((entry) => ({ ...entry })),
    pen_capacity: { ...campaign.pen_capacity },
    staff_available: campaign.staff_per_day,
    target_hatchlings: campaign.target_hatchlings,
    target_score: campaign.target_score,
    ...publicState(state),
  });
}

function crisisObservation(campaign, state, day) {
  return deepFreeze({
    type: "crisis",
    campaign_id: campaign.campaign_id,
    day: day + 1,
    event: campaign.events[day],
    ...publicState(state),
  });
}

function applyDelivery(state, delivery, day) {
  requireKeys(delivery, STORE_KEYS, `deliveries[${day}]`);
  for (const [resource, amount] of Object.entries(delivery)) {
    state.stores[resource] += integer(amount, `deliveries[${day}].${resource}`, 0);
  }
}

function applyCare(campaign, state, day, rawAction) {
  const action = requireKeys(structuredClone(rawAction), CARE_KEYS, "care action");
  if (action.type !== "care" || action.day !== day + 1 || !Array.isArray(action.assignments)) {
    throw new Error("care action has the wrong type, day, or assignments");
  }
  const dragons = new Map(state.dragons.map((dragon) => [dragon.id, dragon]));
  if (action.assignments.length !== dragons.size) {
    throw new Error("care action must assign every living dragon exactly once");
  }
  const assigned = new Set();
  const penUse = Object.fromEntries(PENS.map((pen) => [pen, 0]));
  let staffUsed = 0;
  let broodCount = 0;

  for (const [index, rawAssignment] of action.assignments.entries()) {
    const assignment = requireKeys(rawAssignment, ASSIGNMENT_KEYS, `assignments[${index}]`);
    const dragon = dragons.get(assignment.dragon_id);
    if (!dragon || assigned.has(dragon.id)) throw new Error("dragon assignments must be unique and complete");
    if (!MEALS.includes(assignment.meal) || !PENS.includes(assignment.pen) || !ACTIVITIES.includes(assignment.activity)) {
      throw new Error(`assignments[${index}] contains an unknown choice`);
    }
    assigned.add(dragon.id);
    penUse[assignment.pen] += 1;
    if (assignment.meal !== "none") {
      if (state.stores[assignment.meal] < 1) throw new Error(`not enough ${assignment.meal}`);
      state.stores[assignment.meal] -= 1;
    }
    if (assignment.activity !== "rest") staffUsed += 1;
    if (assignment.activity === "brood") broodCount += 1;
  }
  for (const pen of PENS) {
    if (penUse[pen] > campaign.pen_capacity[pen]) throw new Error(`${pen} pen capacity exceeded`);
  }
  if (staffUsed > campaign.staff_per_day) throw new Error("daily staff allowance exceeded");

  let pair = null;
  if (action.pair !== null) {
    pair = requireKeys(action.pair, PAIR_KEYS, "pair");
    if (pair.left === pair.right || !dragons.has(pair.left) || !dragons.has(pair.right)) {
      throw new Error("pair must name two different living dragons");
    }
    const nested = action.assignments
      .filter((assignment) => assignment.activity === "nest")
      .map((assignment) => assignment.dragon_id)
      .sort();
    if (JSON.stringify(nested) !== JSON.stringify([pair.left, pair.right].sort())) {
      throw new Error("exactly the paired dragons must receive nest activity");
    }
  } else if (action.assignments.some((assignment) => assignment.activity === "nest")) {
    throw new Error("nest activity requires a pair");
  }

  const weather = campaign.weather[day];
  const warmAssigned = action.assignments.filter((assignment) => assignment.pen === "warm");
  let heatedSlots = 0;
  if (weather === "frost") {
    heatedSlots = Math.min(warmAssigned.length, state.stores.coal);
    state.stores.coal -= heatedSlots;
  }
  const heatedIds = new Set(warmAssigned.slice(0, heatedSlots).map((assignment) => assignment.dragon_id));

  for (const assignment of action.assignments) {
    const dragon = dragons.get(assignment.dragon_id);
    const preference = SPECIES[dragon.species];
    if (assignment.meal === preference.meal) {
      dragon.hunger = clamp(dragon.hunger - 45);
      dragon.health = clamp(dragon.health + 3);
      dragon.trust = clamp(dragon.trust + 2);
    } else if (assignment.meal !== "none") {
      dragon.hunger = clamp(dragon.hunger - 25);
      dragon.temper = clamp(dragon.temper + 3);
    }
    if (assignment.pen !== preference.pen) dragon.health = clamp(dragon.health - 2);
    if (weather === "frost") {
      const sheltered = assignment.pen === "warm" && heatedIds.has(dragon.id);
      if (!sheltered) dragon.health = clamp(dragon.health - 6);
    }
    if (weather === "heat" && assignment.pen !== "cool") {
      dragon.health = clamp(dragon.health - 5);
    }
    if (weather === "rain" && assignment.pen !== "grove") {
      dragon.temper = clamp(dragon.temper + 4);
    }
    if (assignment.activity === "rest") {
      dragon.health = clamp(dragon.health + 5);
      dragon.temper = clamp(dragon.temper - 6);
    } else if (assignment.activity === "bond") {
      dragon.trust = clamp(dragon.trust + 9);
      dragon.temper = clamp(dragon.temper - 4);
    } else if (assignment.activity === "train") {
      dragon.training = clamp(dragon.training + 11);
      dragon.health = clamp(dragon.health - 2);
      dragon.temper = clamp(dragon.temper + 2);
    } else if (assignment.activity === "brood") {
      dragon.temper = clamp(dragon.temper + 2);
    }
  }

  const eggsNeedingCare = state.eggs.length;
  const uncovered = Math.max(0, eggsNeedingCare - broodCount);
  for (let index = 0; index < uncovered; index += 1) {
    state.eggs[index].integrity -= 55;
  }
  state.eggs = state.eggs.filter((egg) => egg.integrity > 0);

  if (pair) {
    const left = dragons.get(pair.left);
    const right = dragons.get(pair.right);
    for (const dragon of [left, right]) {
      if (
        dragon.age < 3 ||
        dragon.health < 55 ||
        dragon.trust < 45 ||
        dragon.temper > 55 ||
        dragon.nest_cooldown > 0
      ) {
        throw new Error(`dragon ${dragon.id} is not ready to nest`);
      }
    }
    const species = offspringSpecies(left.species, right.species);
    state.eggs.push({
      id: `egg-${day + 1}-${state.eggs.length + state.hatched + 1}`,
      species,
      days_left: 3,
      integrity: 100,
    });
    left.nest_cooldown = 3;
    right.nest_cooldown = 3;
    left.trust = clamp(left.trust + 4);
    right.trust = clamp(right.trust + 4);
  }
}

function applyResponse(state, day, event, rawAction) {
  const action = requireKeys(structuredClone(rawAction), RESPONSE_KEYS, "response action");
  if (
    action.type !== "response" ||
    action.day !== day + 1 ||
    !RESPONSE_CHOICES.has(action.choice) ||
    (action.target !== null && typeof action.target !== "string")
  ) {
    throw new Error("response action has an invalid type, day, choice, or target");
  }
  const dragons = new Map(state.dragons.map((dragon) => [dragon.id, dragon]));
  const target = action.target === null ? null : dragons.get(action.target);
  if (action.target !== null && !target) throw new Error("response target is not a living dragon");

  if (event === "none") {
    if (action.choice !== "observe" || action.target !== null) {
      for (const dragon of state.dragons) dragon.temper = clamp(dragon.temper + 2);
    }
    return;
  }
  if (event === "fever") {
    if (action.choice === "medicine" && target && state.stores.medicine >= 1) {
      state.stores.medicine -= 1;
      target.health = clamp(target.health + 7);
    } else {
      for (const dragon of state.dragons) dragon.health = clamp(dragon.health - 10);
    }
    return;
  }
  if (event === "mites") {
    if (action.choice === "fumigate" && action.target === null && state.stores.herbs >= 2) {
      state.stores.herbs -= 2;
    } else {
      for (const dragon of state.dragons) {
        dragon.health = clamp(dragon.health - 5);
        dragon.trust = clamp(dragon.trust - 5);
      }
    }
    return;
  }
  if (event === "storm") {
    if (action.choice === "reinforce" && action.target === null && state.stores.coal >= 2) {
      state.stores.coal -= 2;
    } else {
      for (const egg of state.eggs) egg.integrity -= 50;
      for (const dragon of state.dragons) dragon.health = clamp(dragon.health - 7);
      state.eggs = state.eggs.filter((egg) => egg.integrity > 0);
    }
    return;
  }
  if (event === "panic") {
    if (action.choice === "soothe" && target) {
      target.temper = clamp(target.temper - 18);
      target.trust = clamp(target.trust + 4);
    } else {
      const worst = [...state.dragons].sort((a, b) => b.temper - a.temper)[0];
      worst.health = clamp(worst.health - 12);
    }
    return;
  }
  if (event === "poachers") {
    if (action.choice !== "guard" || action.target !== null) {
      const weakest = [...state.dragons].sort((a, b) => a.training - b.training)[0];
      weakest.health = clamp(weakest.health - 14);
      weakest.trust = clamp(weakest.trust - 10);
    }
    return;
  }
  throw new Error(`unknown event ${event}`);
}

function finishDay(state) {
  for (const dragon of state.dragons) {
    dragon.hunger = clamp(dragon.hunger + 30);
    if (dragon.hunger > 65) dragon.health = clamp(dragon.health - Math.ceil((dragon.hunger - 65) / 3));
    if (dragon.temper > 75) dragon.health = clamp(dragon.health - 6);
    dragon.nest_cooldown = Math.max(0, dragon.nest_cooldown - 1);
  }
  for (const egg of state.eggs) egg.days_left -= 1;
  const hatching = state.eggs.filter((egg) => egg.days_left <= 0 && egg.integrity > 0);
  state.eggs = state.eggs.filter((egg) => egg.days_left > 0 && egg.integrity > 0);
  for (const egg of hatching) {
    state.hatched += 1;
    state.dragons.push({
      id: `hatchling-${state.hatched}`,
      species: egg.species,
      age: 0,
      health: 70,
      trust: 28,
      training: 0,
      hunger: 25,
      temper: 28,
      nest_cooldown: 0,
    });
  }
}

function finalScore(state) {
  const dragonScore = state.dragons.reduce(
    (sum, dragon) =>
      sum + dragon.health + dragon.trust + dragon.training * 2 + (100 - dragon.temper),
    0,
  );
  const supplyScore = Object.values(state.stores).reduce((sum, value) => sum + value, 0);
  const eggScore = state.eggs.reduce((sum, egg) => sum + Math.max(0, egg.integrity), 0);
  return dragonScore + supplyScore + eggScore + state.hatched * 260;
}

export async function replayCampaign(rawCampaign, policy) {
  const campaign = validateCampaign(rawCampaign);
  if (typeof policy.chooseCare !== "function" || typeof policy.chooseResponse !== "function") {
    throw new Error("policy must export chooseCare and chooseResponse functions");
  }
  const state = {
    dragons: campaign.dragons,
    eggs: [],
    stores: { ...campaign.starting_stores },
    hatched: 0,
  };
  const trace = [];
  for (let day = 0; day < campaign.days; day += 1) {
    applyDelivery(state, campaign.deliveries[day], day);
    const care = await policy.chooseCare(morningObservation(campaign, state, day));
    applyCare(campaign, state, day, care);
    const response = await policy.chooseResponse(crisisObservation(campaign, state, day));
    applyResponse(state, day, campaign.events[day], response);
    finishDay(state);
    trace.push({ day: day + 1, care: structuredClone(care), response: structuredClone(response) });
    if (state.dragons.some((dragon) => dragon.health <= 0)) {
      return {
        campaign_id: campaign.campaign_id,
        end_reason: "dragon_lost",
        days_completed: day + 1,
        dragons_alive: state.dragons.filter((dragon) => dragon.health > 0).length,
        eggs_hatched: state.hatched,
        score: finalScore(state),
        trace,
      };
    }
  }
  const score = finalScore(state);
  return {
    campaign_id: campaign.campaign_id,
    end_reason:
      state.hatched >= campaign.target_hatchlings && score >= campaign.target_score
        ? "hatchery_triumphant"
        : "season_incomplete",
    days_completed: campaign.days,
    dragons_alive: state.dragons.length,
    eggs_hatched: state.hatched,
    score,
    trace,
  };
}
