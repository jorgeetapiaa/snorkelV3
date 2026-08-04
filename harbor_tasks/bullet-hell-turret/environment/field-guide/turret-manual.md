# Turret field manual

The turret sits at the center of a circular arena divided into equal angular sectors, numbered `0` to `sectors - 1`. Enemies appear at the outer `radius` inside a single sector and crawl straight inward one step per tick. When an enemy reaches the center it strikes the core and is destroyed. If the core reaches zero the arena is lost.

You play through the journal-backed CLI at `/app/bin/turret`. Every accepted command is appended as one JSON line to `/app/save/journal.jsonl`; the current state of an arena is always the replay of its recorded commands. A command that breaks a rule is rejected with an error and is **not** written to the journal.

## Commands

- `turret arenas` — list every arena with its status, current wave, score, and score target.
- `turret show ARENA` — print the full state of one arena, including the effective turret stats, your installed modules, remaining salvage, and the `next_wave` you are about to face.
- `turret install ARENA MODULE` — spend salvage to add one copy of a module to the turret. Modules stack; you have a fixed number of module slots.
- `turret uninstall ARENA MODULE` — remove one copy of a module and refund 60 percent of its average paid cost.
- `turret aim ARENA S0 S1 ...` — set the firing program: a cyclic list of sector numbers the turret cycles through, one sector per bullet. It persists until you change it and restarts from its first entry at the beginning of each wave.
- `turret start ARENA` — resolve the next wave with the current turret, modules, and firing program.
- `turret reset ARENA` — erase every recorded command for that arena and start it over.

## Firing

The turret has four base stats per arena: `damage`, `cooldown`, `pierce`, and `burst`. Installed modules adjust these; each stat is floored at 1 after adjustments. The effective values are shown under `turret_effective` in `show`.

The turret is ready on the first tick of a wave. It fires a volley of `burst` bullets, then needs `cooldown` ticks to reload before the next volley. Within a volley the bullets are fired one at a time, and each bullet is aimed at the next sector in the firing program, advancing cyclically through the program (the cursor continues across volleys within the same wave). A bullet travels down its sector and hits the nearest `pierce` living enemies in that sector, dealing `damage` to each. Bullets aimed at an empty sector are wasted.

If no firing program was set, the turret sweeps every sector in order.

## Modules

You have 5 module slots. Each module is a trade.

| Module | Cost | Effect per copy |
| --- | --- | --- |
| autoloader | 55 | cooldown -1, damage -3 |
| lance | 70 | pierce +2, cooldown +1 |
| overcharge | 65 | damage +8, pierce -1 |
| twin-mount | 85 | burst +1, damage -4 |

## Enemies

| Enemy | HP | Inward speed | Core damage | Bounty |
| --- | --- | --- | --- | --- |
| mite | 6 | 0.9 | 4 | 3 |
| husk | 18 | 0.55 | 9 | 6 |
| titan | 60 | 0.32 | 20 | 16 |

Later waves multiply enemy HP by a wave `hp_scale`.

## Salvage and scoring

Each arena grants `start_salvage` up front and `between_wave_salvage` after every survived wave, plus each kill pays its bounty. Salvage buys modules.

Score grows by 100 for every wave you clear plus 4 per kill. When you repel the final wave you also gain 3 points for each remaining point of core integrity and 1 point per unspent salvage.

## Winning

An arena is won when you repel every wave (`end_reason` becomes `swarm_repelled`), the core is still above zero, and the final score is at or above the arena's `minimum_score`.
