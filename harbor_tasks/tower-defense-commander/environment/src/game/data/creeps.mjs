// Creep catalogue. Each entry lists base hit points, speed in tiles per tick
// (faster creeps spend less time inside tower ranges), an armor type for the
// damage triangle, the bounty gold paid when it is killed, the lives it costs if
// it leaks past the end of the lane, and a tier used by wave generation. Wave
// hit points scale up as the run goes on; these are the per-creep base values.
// The three boss archetypes (juggernaut, leviathan, harrier) each carry a
// different armor type so no single damage type answers every boss wave.
export const CREEPS = {
  runner: { name: "runner", hp: 120, speed: 0.2, armor: "light", bounty: 6, leak: 1, tier: 1 },
  swarm: { name: "swarm", hp: 70, speed: 0.16, armor: "light", bounty: 4, leak: 1, tier: 1 },
  grunt: { name: "grunt", hp: 220, speed: 0.12, armor: "heavy", bounty: 9, leak: 1, tier: 2 },
  wisp: { name: "wisp", hp: 160, speed: 0.18, armor: "shielded", bounty: 8, leak: 1, tier: 2 },
  brute: { name: "brute", hp: 420, speed: 0.09, armor: "heavy", bounty: 16, leak: 2, tier: 3 },
  phantom: { name: "phantom", hp: 320, speed: 0.16, armor: "shielded", bounty: 14, leak: 2, tier: 3 },
  juggernaut: { name: "juggernaut", hp: 1600, speed: 0.06, armor: "heavy", bounty: 60, leak: 6, tier: 5 },
  leviathan: { name: "leviathan", hp: 1500, speed: 0.07, armor: "shielded", bounty: 58, leak: 6, tier: 5 },
  harrier: { name: "harrier", hp: 1150, speed: 0.1, armor: "light", bounty: 52, leak: 5, tier: 5 },
};

export const CREEP_IDS = Object.keys(CREEPS);

export function creepData(id) {
  const entry = CREEPS[id];
  if (!entry) throw new Error(`unknown creep ${id}`);
  return entry;
}
