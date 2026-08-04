# Immune defense manual

This terminal game holds several independent scenarios. A scenario is reconstructed from its legal moves in `/app/save/journal.jsonl`, so every command result is deterministic and a reset removes only the selected scenario's moves.

## Commands

All successful commands print the current scenario state as JSON.

- `/app/bin/immune scenarios` lists scenario progress and score targets.
- `/app/bin/immune show SCENARIO` prints the full current state and the next wave.
- `/app/bin/immune deploy SCENARIO SLOT antibody|phagocyte|cytotoxic` deploys a cell on an empty slot.
- `/app/bin/immune reinforce SCENARIO SLOT` improves a deployed cell, up to level 3.
- `/app/bin/immune recall SCENARIO SLOT` removes a cell and refunds part of its invested budget.
- `/app/bin/immune soothe SCENARIO SEGMENT AMOUNT` removes that much inflammation from a vessel segment at three budget per point.
- `/app/bin/immune advance SCENARIO` resolves the next wave.
- `/app/bin/immune reset SCENARIO` erases that scenario's moves and starts it over.

Rejected commands do not enter the journal.

## Vessel, organ, and coverage

The vessel is a line of numbered segments. Pathogens enter at segment zero and travel toward the vital organ past the far end. When a pathogen crosses the far end it strikes the organ and is removed. There is a single organ integrity pool; if it reaches zero the scenario ends immediately in organ failure.

Each slot sits at a vessel position. A deployed cell covers every pathogen within its range (measured in segments) of that position, and each shot it takes hits the covered pathogen nearest the organ. Reinforcing a cell adds one segment of range beyond the first level, so higher-level cells guard a wider band of the vessel.

## Cell types

Antibody swarms cost 40 budget. Range 4, fire every second combat tick, low damage, and are strongest against bacteria and weak against parasites.

Phagocytes cost 55 budget. Range 2, fire every fourth combat tick, hit hard, and are strongest against parasites and weak against viruses.

Cytotoxic cells cost 70 budget. Range 3, fire every third combat tick, and are strongest against viruses and weak against bacteria. Every shot they fire adds one inflammation to their own segment.

A cell deals its base damage times a matchup multiplier: 1.7 against the type it is strong against, 1.0 against the neutral type, and 0.5 against the type it is weak against. Reinforcing raises damage by 45 percent of the base per level. Reinforce cost scales with the cell and its current level, and recall returns 65 percent of everything invested in that cell.

## Pathogens

Bacteria are cheap and fast to clear individually but replicate: each living bacterium spawns a copy at its position on a fixed timer, so an uncovered band is quickly overrun. Antibodies answer them best.

Viruses move quickly and can infect a cell sharing their segment, disabling that cell for several combat ticks so it cannot fire. Cytotoxic cells answer them best.

Parasites are slow and heavily armored, drain the organ a little every tick they remain alive, and take only half damage from any cell that is not a phagocyte. Phagocytes answer them best.

Every next wave lists groups with pathogen type, count, spawn interval, and an optional hit point scale. A wave resolves without further commands. Kills pay budget bounties, and a surviving host receives the scenario's between-wave budget before the next preparation.

## Immune memory and inflammation

When a wave is cleared and a cell type landed a killing blow on the pathogen it counters, that type gains a lasting memory stack (up to five) that adds eight percent damage for the rest of the scenario.

Inflammation builds up in the segments where cytotoxic cells fire. At the end of a wave, any segment above the inflammation tolerance deals its excess to the organ, and inflammation halves between waves. Soothing keeps hot segments below the tolerance.

## Score and victory

Every resolved wave earns 100 points plus three points per kill. Clearing the final wave adds twice the remaining organ integrity, all leftover budget, and five points per memory stack. A scenario is won only after every wave, with the organ still above zero and the final score at least the scenario's minimum_score.
