# Siege command manual

The castle defense game contains several independent campaigns. A campaign is reconstructed from its legal moves in `/app/save/journal.jsonl`, so command results are deterministic and a reset removes only the selected campaign's moves.

## Commands

All successful commands print the current campaign state as JSON.

- `/app/bin/siege campaigns` lists campaign progress and score targets.
- `/app/bin/siege show CAMPAIGN` prints the full current state and next wave.
- `/app/bin/siege build CAMPAIGN SLOT archer|oil|ballista` builds on an empty slot.
- `/app/bin/siege upgrade CAMPAIGN SLOT` improves an emplacement, up to level 3.
- `/app/bin/siege sell CAMPAIGN SLOT` removes an emplacement and refunds part of its invested supply.
- `/app/bin/siege repair CAMPAIGN SEGMENT AMOUNT` restores that much missing wall integrity at two supply per point.
- `/app/bin/siege start CAMPAIGN` resolves the next wave.
- `/app/bin/siege reset CAMPAIGN` erases that campaign's moves and starts it over.

Rejected commands do not enter the journal.

## Wall and coverage

Every keep has numbered wall segments with separate integrity totals. If any segment reaches zero, the campaign ends immediately in a breach. Damage persists between waves and repairs can only be ordered while preparing for the next wave.

Each emplacement slot has a wall position. An attacker has a target segment and an approach distance. Its coverage distance from a slot is the approach distance plus twice the difference between the slot position and target segment. An emplacement may fire only when that value is no greater than its range. It attacks the closest covered enemy, preferring a siege engine when distance is tied.

## Emplacements

Archer galleries cost 45 supply. They have range 10, fire every third combat tick, and are strongest against infantry.

Boiling oil costs 65 supply. It has range 3, fires every seventh combat tick, and damages all enemies within one segment and 1.5 approach distance of its target. It is most effective once infantry or cavalry reaches the wall.

Wall ballistae cost 80 supply. They have range 16, fire every fifth combat tick, and are strongest against siege engines, with a smaller advantage against cavalry.

Upgrades increase damage by 45 percent of the base damage and add one range per level after the first. Upgrade costs depend on the emplacement and current level. Selling returns 65 percent of all supply invested in that emplacement.

## Attackers and waves

Infantry advances steadily and attacks its target wall every fourth tick after arriving. Cavalry has more health, advances faster, and strikes harder. Siege engines are slow and heavily armored, stop five distance units from the wall, and bombard their target every seventh tick.

Each next_wave lists groups with attacker type, count, target segment, spawn interval, and an optional hit point scale. A wave resolves without further commands. Kills pay supply bounties, and a surviving keep receives its campaign's between-wave supply before the next preparation.

## Score and victory

Every resolved wave earns 100 points plus four points per kill. Lifting the siege adds twice the remaining integrity across all wall segments plus unused supply. A campaign is won only after every wave, with every wall segment above zero and the final score at least minimum_score.
