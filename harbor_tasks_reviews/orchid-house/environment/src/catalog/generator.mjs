import { BLOOM_PROFILES, MARKET_PHASES, ORCHID_FAMILIES } from "./constants.mjs";
import { FAMILY_ARCHETYPES, PROFILE_MODIFIERS } from "./archetypes.mjs";
import { clamp, roundToStep } from "../util/math.mjs";
import { createIdFactory } from "../util/ids.mjs";

function itemNoise(rng, span) {
  return rng.int(-span, span);
}

function buildVisibleTags(familyTags, profileTags, hardiness, prestige, rng) {
  const tags = new Set([...familyTags, ...profileTags]);
  if (hardiness >= 4) tags.add("durable");
  if (prestige >= 4) tags.add("collector");
  if (rng.next() < 0.35) tags.add(rng.pick(["gift", "showy", "bright", "misty"]));
  return [...tags].slice(0, 4);
}

function phasePlan(level) {
  const phaseLength = { 1: 12, 2: 15, 3: 18 }[level] || 15;
  return { phaseLength, phases: MARKET_PHASES };
}

export function generateCatalog(levelSpec, rng) {
  const nextId = createIdFactory("orch");
  const families = rng.shuffle(ORCHID_FAMILIES).slice(0, levelSpec.familyCount);
  const profiles = BLOOM_PROFILES;
  const catalog = [];

  for (let index = 0; index < levelSpec.catalogSize; index += 1) {
    const family = families[index % families.length];
    const profile = rng.pick(profiles);
    const familyBase = FAMILY_ARCHETYPES[family];
    const profileBase = PROFILE_MODIFIERS[profile];
    const prestige = rng.int(1, 5);
    const size = rng.weighted([
      { value: 1, weight: 4 },
      { value: 2, weight: 5 },
      { value: 3, weight: 2 },
    ]);
    const roughHardiness = clamp(
      Math.round((6 - familyBase.care.water + rng.int(0, 3)) / 2),
      1,
      5,
    );
    const tags = buildVisibleTags(familyBase.tags, profileBase.tags, roughHardiness, prestige, rng);
    const hiddenCare = {
      water: clamp(familyBase.care.water + profileBase.care.water + itemNoise(rng, 1), 1, 5),
      fertilizer: clamp(familyBase.care.fertilizer + profileBase.care.fertilizer + itemNoise(rng, 1), 1, 5),
      light: clamp(familyBase.care.light + profileBase.care.light + itemNoise(rng, 1), 1, 5),
    };
    const budThreshold = clamp(
      familyBase.growth.bud + profileBase.growth.bud + size * 4 + (5 - roughHardiness) + itemNoise(rng, 2),
      18,
      42,
    );
    const bloomThreshold = budThreshold + clamp(
      familyBase.growth.bloom + profileBase.growth.bloom + prestige + itemNoise(rng, 2),
      14,
      34,
    );
    const bloomDuration = clamp(
      familyBase.growth.duration + profileBase.growth.duration + itemNoise(rng, 1),
      6,
      16,
    );
    const baseValue = roundToStep(
      (familyBase.value + profileBase.value + prestige * 25 + size * 12 + itemNoise(rng, 18))
        * levelSpec.valueScale,
      5,
    );
    const buyCost = roundToStep(baseValue * (0.27 + size * 0.06 + (6 - roughHardiness) * 0.015), 5);
    const referencePrice = roundToStep(baseValue * (0.95 + prestige * 0.03), 5);
    const demandSignature = {
      rare: tags.includes("rare") ? 1 : 0,
      collector: tags.includes("collector") ? 1 : 0,
      gift: tags.includes("gift") ? 1 : 0,
      showy: tags.includes("showy") ? 1 : 0,
      bright: tags.includes("bright") ? 1 : 0,
      misty: tags.includes("misty") ? 1 : 0,
      compact: size === 1 ? 1 : 0,
      durable: roughHardiness >= 4 ? 1 : 0,
      spray: profile === "spray" ? 1 : 0,
    };

    catalog.push({
      orchid_id: nextId(),
      family,
      profile,
      prestige,
      size,
      rough_hardiness: roughHardiness,
      tags,
      buy_cost: buyCost,
      reference_price: referencePrice,
      price_bounds: {
        min: roundToStep(referencePrice * 0.7, 5),
        max: roundToStep(referencePrice * 1.45, 5),
      },
      hidden: {
        ideal: hiddenCare,
        bud_threshold: budThreshold,
        bloom_threshold: bloomThreshold,
        bloom_duration: bloomDuration,
        base_value: baseValue,
        demand_signature: demandSignature,
      },
    });
  }

  return {
    catalog,
    marketPlan: phasePlan(levelSpec.level),
  };
}
