const localLayout = import.meta.url.includes("/solution/");
const engineUrl = new URL(
  localLayout ? "../environment/colony/engine.mjs" : "./colony/engine.mjs",
  import.meta.url,
);
const catalogUrl = new URL(
  localLayout ? "../environment/colony/catalog.mjs" : "./colony/catalog.mjs",
  import.meta.url,
);

const { applyTurn, newCampaign } = await import(engineUrl);
const { CHAMBERS, GALLERIES, GALLERY_DEPTH, canDig } = await import(catalogUrl);

const POLICY_RATIOS = [
  { soldier: 0.5, forager: 0.3, major: 0.2 },
  { soldier: 0.65, forager: 0.2, major: 0.15 },
  { soldier: 0.4, forager: 0.4, major: 0.2 },
  { soldier: 0.45, forager: 0.25, major: 0.3 },
];

const plans = new Map();
const queues = new Map();

function broodTurns(food, ratio) {
  const majors = Math.floor(Math.floor(food * ratio.major) / 3);
  const remaining = food - majors * 3;
  const soldierShare = ratio.soldier / (ratio.soldier + ratio.forager);
  const soldiers = Math.floor(remaining * soldierShare);
  const foragers = remaining - soldiers;
  const turns = [];
  if (majors > 0) turns.push({ type: "brood", caste: "major", count: majors });
  if (soldiers > 0) turns.push({ type: "brood", caste: "soldier", count: soldiers });
  if (foragers > 0) turns.push({ type: "brood", caste: "forager", count: foragers });
  return turns;
}

function digTurns(chambers, forage, specialization) {
  const projected = { ...chambers };
  const turns = [];
  let remaining = forage;
  const shallowOthers = GALLERIES.filter((gallery) => gallery !== specialization).map(
    (gallery) => GALLERY_DEPTH[gallery][1],
  );
  const desired = [
    GALLERY_DEPTH[specialization][1],
    GALLERY_DEPTH[specialization][2],
    GALLERY_DEPTH[specialization][3],
    ...shallowOthers,
  ];

  for (let decision = 0; decision < 500; decision += 1) {
    const candidates = desired.filter((id) => {
      const level = projected[id] || 0;
      const cap = CHAMBERS[id].gallery === specialization ? 20 : 3;
      return level < cap && canDig(projected, id).ok && level + 1 <= remaining;
    });
    if (candidates.length === 0) break;
    candidates.sort((left, right) => {
      const leftLevel = (projected[left] || 0) + 1;
      const rightLevel = (projected[right] || 0) + 1;
      if (leftLevel !== rightLevel) return leftLevel - rightLevel;
      const leftPreferred = CHAMBERS[left].gallery === specialization;
      const rightPreferred = CHAMBERS[right].gallery === specialization;
      if (leftPreferred !== rightPreferred) return leftPreferred ? -1 : 1;
      return CHAMBERS[left].depth - CHAMBERS[right].depth;
    });
    const chamber = candidates[0];
    projected[chamber] = (projected[chamber] || 0) + 1;
    remaining -= projected[chamber];
    turns.push({ type: "dig", chamber, levels: 1 });
  }
  return turns;
}

function turnBatch(state, specialization, ratio) {
  return [
    ...broodTurns(state.food, ratio),
    ...digTurns(state.colony.chambers, state.forage, specialization),
    { type: "advance" },
  ];
}

function simulate(tier, seed, specialization, ratio) {
  const run = newCampaign(tier, seed);
  let decisions = 0;
  while (run.status === "active" && decisions < 600) {
    for (const turn of turnBatch(run, specialization, ratio)) {
      applyTurn(run, turn);
      decisions += 1;
      if (run.status !== "active") break;
    }
  }
  return run;
}

function choosePlan(tier, seed) {
  let best = null;
  for (const specialization of GALLERIES) {
    for (const ratio of POLICY_RATIOS) {
      const result = simulate(tier, seed, specialization, ratio);
      const survived = result.end_reason === "colony_triumphant";
      if (
        best === null ||
        (survived && !best.survived) ||
        (survived === best.survived && result.score > best.score)
      ) {
        best = { specialization, ratio, survived, score: result.score };
      }
    }
  }
  return best;
}

export function selectTurn(observation) {
  const campaignKey = `${observation.tier}:${observation.seed}`;
  if (!plans.has(campaignKey)) {
    plans.set(campaignKey, choosePlan(observation.tier, observation.seed));
  }
  const queueKey = `${campaignKey}:${observation.raid}`;
  if (!queues.has(queueKey)) {
    const plan = plans.get(campaignKey);
    queues.set(
      queueKey,
      turnBatch(observation, plan.specialization, plan.ratio),
    );
  }
  return queues.get(queueKey).shift();
}
