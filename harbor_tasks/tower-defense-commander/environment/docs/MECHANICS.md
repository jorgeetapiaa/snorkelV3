# Mechanics

## The lane and build slots

The lane is a line of tiles from position zero to the level's path length. Creeps enter at zero and advance toward the end; a creep that reaches the end leaks. Build slots are fixed positions along the lane. A tower placed on a slot can hit any creep whose lane position is within the tower's range of the slot, so where a slot sits and how far a tower reaches decide which stretch of lane it covers.

## Towers

Each tower type has a gold cost, a damage type, and combat stats: damage per shot, range in tiles, cooldown in ticks between shots, splash radius (zero means single target), and a slow that multiplies the speed of creeps it hits for a number of ticks. A tower fires at its furthest-advanced in-range target each time its cooldown is ready; splash towers also hit creeps near that target, and slow towers slow what they hit. A tower can be upgraded up to its maximum level, raising damage and adding the per-level range and splash bonuses, and it can be sold for a partial refund of the gold invested in it. The catalogue and upgrade scaling live in src/game/data/towers.mjs and src/game/stats.mjs.

## Creeps and the damage triangle

Each creep has hit points, a speed in tiles per tick, an armor type, a bounty paid when killed, and a leak cost in lives. Damage dealt is the tower's damage multiplied by a damage-type-versus-armor factor: physical shreds light armor, explosive cracks heavy armor, and magic pierces shielded armor, and each is resisted by the armor its counterpart shreds. Matching tower damage types to the armor coming down the lane is the central build decision. The full multiplier table is in src/game/data/damagetypes.mjs and the creep catalogue in src/game/data/creeps.mjs.

## Waves

Each wave is a list of creeps that spawn at fixed intervals. As the run progresses waves grow larger, draw from tougher creep tiers, and gain hit points. Within a wave the regular creeps are spread across the armor types available at the current tier, so most waves mix light, heavy, and shielded units rather than favoring one. Boss waves add one or more high-health bosses drawn from three archetypes that rotate through the armor types (a heavy juggernaut, a shielded leviathan, and a light harrier), and a multi-boss wave pairs bosses of different armor, so no single damage type answers every boss. Combat for a wave runs in ticks: creeps spawn when due, every ready tower fires, then creeps advance by their slowed speed and any that reach the end leak. Combat consumes no random values, so its outcome is a pure function of the towers and the wave.

## Economy and lives

You start with a pool of gold and a pool of lives. Killing a creep pays its bounty during the wave, and between waves you collect a base income plus interest of one gold per fixed amount of gold on hand up to a cap. Building and upgrading cost gold; selling returns part of what was invested. Each leaked creep removes its leak cost from your lives. The run ends in an overrun when lives reach zero, or holds the line when the final wave is cleared.
