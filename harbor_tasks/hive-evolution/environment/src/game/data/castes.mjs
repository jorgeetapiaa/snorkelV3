// Caste catalogue. Larvae produced between waves are spent to grow the swarm, and
// each caste plays a different role. Workers drive the mutation-point economy but
// are fragile and do not fight. Soldiers are the fighting body of the swarm, both
// its damage and the front line that absorbs losses. Queens are expensive but
// spawn replacements mid-battle, buff the swarm's offense, and produce the larvae
// the hive grows on. A hive that neglects any caste falters: too few soldiers and
// it is overrun, too few workers and it starves of mutation points, too few queens
// and it cannot sustain its numbers or grow.
export const CASTES = {
  worker: { larvae_cost: 1, toughness: 8, value: 2 },
  soldier: { larvae_cost: 1, toughness: 14, value: 3 },
  queen: { larvae_cost: 3, toughness: 26, value: 8 },
};

export const CASTE_IDS = Object.keys(CASTES);

// Base attack contributed by each soldier before venom and queen buffs.
export const SOLDIER_ATTACK = 5;

// Each queen adds this much to the swarm's offense multiplier, up to the cap, and
// spawns this many soldiers back into the line at the end of each combat round.
export const QUEEN_OFFENSE_PER = 0.05;
export const QUEEN_OFFENSE_CAP = 0.4;
export const QUEEN_REGEN_PER = 0.5;

export function casteData(id) {
  const entry = CASTES[id];
  if (!entry) throw new Error(`unknown caste ${id}`);
  return entry;
}

export function swarmValue(castes) {
  return (
    castes.workers * CASTES.worker.value +
    castes.soldiers * CASTES.soldier.value +
    castes.queens * CASTES.queen.value
  );
}
