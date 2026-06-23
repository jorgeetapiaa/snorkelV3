# Mechanics

## Units, stars, and roles

Every unit has a cost tier from 1 (cheap, common) to 5 (premium, rare) and four base stats: hp (life), attack (raw damage before armor), armor (flat damage reduction), and speed (combat turn order). Each unit also has a combat role, front or back. Buying a third copy of the same unit at the same star level fuses the three into one copy at the next star, up to three stars. Each star multiplies a unit's hp and attack by 1.8; armor and speed do not change with stars. The full roster and base stats live in src/game/data/units.mjs.

## Traits and synergies

Every unit carries two traits, one origin and one class. A trait becomes active for a side when the number of distinct fielded unit ids holding it reaches a breakpoint; the highest reached breakpoint applies, and its flat stat bonuses are added to every fielded unit that holds the trait, after star scaling. Synergies are the core board-building lever, and the breakpoints and bonuses are listed in src/game/data/traits.mjs. The enemy squad is scored for synergies the same way your board is.

## Combat

When you end a round your fielded board fights the round's enemy squad. Combat runs in ticks. Within each tick every living unit acts once, in order of speed descending, with your side acting first on a speed tie and board slot breaking further ties. An acting unit strikes one enemy, preferring front-role enemies before back-role enemies, so a front line shields the back line. A hit deals attack minus the target's armor, never less than one, and is applied immediately, so a unit slain earlier in a tick does not get to act. The battle ends when one side has no living units or the tick cap is reached; if the cap is reached the side with more total remaining life wins, and an exact tie or a mutual wipe counts as a defeat for you. Combat consumes no random values, so its outcome is a pure function of the two boards.

## Economy

Each round after the first grants income: a flat base amount, interest of one gold per ten gold on hand up to a cap, and a streak bonus that scales with the length of the current win or loss streak. Rerolling the shop and buying experience each cost gold. Experience accumulates toward level thresholds; your level is also your board cap, the maximum number of units you may field, and it shifts the shop tier odds toward stronger units. The shop draws each slot independently by rolling a tier from the level's odds and then a unit of that tier, so rerolling and levelling both change what appears. Per-level economy values are in src/game/levels.mjs and the tier odds are in src/game/shop.mjs.

## The enemy gauntlet

The enemy squad for each round is generated deterministically from the seed and round number. As the run progresses the enemy fields larger squads, drawn from higher tiers, at higher star levels, so a board that coasts on cheap early units falls behind. A defeat removes life equal to a base amount plus a per-survivor amount for each enemy unit left standing; a clear costs no life. The run ends when life reaches zero or the final round is resolved.
