# Simulation Mechanics

The arena is a circle centred on the player. The simulation advances in fixed time steps (tick_seconds). All cooldowns are derived from attacks_per_second, so a run is fully determined by the level, the seed, and the augment choices.

## Player

The player is fixed at the centre and cannot move. Each attack cooldown the player rotates to face the closest living zombie and strikes it if it is within range. Range never grows with the wave; it only grows through augments. The player's base damage, maximum hit points, and attacks per second grow by the level's player scaling each wave after the first.

## Zombies

Zombies spawn on the arena edge at seeded angles and walk straight toward the player at their move speed. A zombie stops at its own attack range and attacks the player on its attack cooldown. A zombie's hit points, damage, and attacks per second grow by the level's enemy scaling each wave after the first.

Only a limited number of the closest in-range zombies can attack the player at once (melee_capacity); the rest crowd behind them and wait. This bounds the incoming damage from a packed horde but does not stop it.

## Waves

Each wave spawns a budget of zombies. An initial burst spawns first, then reinforcement bursts arrive every reinforcement_interval_seconds until the wave's total budget is spent. Within a burst, zombies are staggered by spawn_gap_seconds so the horde streams in rather than appearing all at once. The starting amount, the reinforcement size, and the total budget all grow each wave by the level's wave steps. A wave ends when every zombie that the wave will spawn has been spawned and killed; the run ends immediately if the player dies first.
