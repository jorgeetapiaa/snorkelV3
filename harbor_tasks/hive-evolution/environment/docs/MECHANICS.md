# Mechanics

## The campaign

A level fixes a number of waves and the ordered roster of enemies. The hive carries its swarm and its traits across the whole campaign. Before each wave the hive may spend mutation points on traits and spend larvae to add units to its castes, and then it advances to fight the current wave. Clearing a wave earns score, mutation points, and larvae; being overrun or failing to kill the wave before the round cap ends the run. The per-level configuration lives in src/game/levels.mjs.

## Mutation trait tree

Mutations are organised into three branches, carapace, venom, and speed, each a path of three tiers. A tier-two trait requires at least one level in its branch's tier-one trait, and a tier-three trait requires its branch's tier-two trait. The tree is gated by a specialization lock-out: the moment the swarm takes any level in a tier-two or tier-three trait, that branch becomes its specialization and the deeper tiers of the other two branches are locked for the rest of the run. Every branch's tier-one trait stays available, so a hive can dip shallowly into all three paths but can only go deep down one.

Raising a trait costs more for each level already held: taking a trait from level L to level L+1 costs L+1 mutation points, so pouring points into a single trait yields steeply diminishing value and spreading across traits and castes is more efficient. Carapace traits add armor, damage reduction, and unit toughness. Venom traits add flat swarm damage, damage equal to a percentage of the enemy's maximum health each round, and a flat damage-over-time that ignores armor. Speed traits add initiative, an extra-strike multiplier, and an opening burst. The exact per-level effects are in src/game/data/traits.mjs and are reported in the state.

## Castes

Larvae produced between waves are spent to grow the swarm. Workers drive the mutation-point economy but do not fight. Soldiers are the swarm's damage and the front line that absorbs losses. Queens are expensive but spawn soldiers back into the line mid-battle, buff the swarm's offense, and produce the larvae the hive grows on. Between-wave income reflects the caste balance: mutation points scale with the square root of the worker count, so worker income has diminishing returns, and larvae scale with the number of queens. A hive that neglects any caste falters. The caste costs and roles are in src/game/data/castes.mjs.

## How a wave resolves

Each wave is one of three archetypes drawn from the seed. A brute wave is a small number of powerful attackers, a horde wave is a fast swarm that chips the hive down, and an armored wave is a slow mass with a large health pool and heavy armor that shrugs off flat damage. A wave is described in aggregate by its health, the damage it deals to the swarm each round, its armor, and its speed.

A wave runs in rounds up to the round cap. Each round the faster side acts first, decided by the swarm's initiative against the wave's speed. The swarm's offense is its soldier count times per-soldier attack times the extra-strike multiplier times the queen buff, reduced by the wave's armor, plus the venom percentage and damage-over-time which ignore armor and plus the opening burst on the first round. The wave's attack, reduced by the swarm's damage reduction and armor, becomes a casualty pool that removes units, soldiers first and workers and queens only once the soldiers are gone, with each unit's toughness deciding how many fall. At the end of each round queens spawn soldiers back toward the wave's starting count. The wave is cleared when the enemy health reaches zero before the swarm loses all its fighters and before the round cap; otherwise the swarm is overrun. The full resolution lives in src/game/combat.mjs.
