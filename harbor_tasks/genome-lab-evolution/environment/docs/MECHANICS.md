# Mechanics

## The run

A level fixes a number of generations and the ordered roster of environmental trials. The culture carries its roles, its genes, and its viability across the whole run. Before each trial the lab may spend research points to splice genes and spend nutrients to culture new organisms, and then it advances to face the current trial. Surviving a trial earns score, research points, and nutrients; losing culture viability or being overrun ends the run. The per-level configuration lives in src/game/levels.mjs.

## Gene tree

Genes are organised into three lineages, thermophile, predator, and pathogen, each a path of three tiers. A tier-two gene requires at least one level in its lineage's tier-one gene, and a tier-three gene requires its lineage's tier-two gene. The tree is gated by a dominant-trait lock-out: the moment the culture splices any level of a tier-two or tier-three gene, that lineage becomes its specialization and the deeper genes of the other two lineages lock for the rest of the run. Every lineage's tier-one gene stays available, but shallow genes outside the specialization only express at half strength once a deep commitment is made.

Splicing a gene costs more for each level already held: taking a gene from level L to level L+1 costs L+1 research points, so pouring points into a single gene yields steeply diminishing value and spreading across genes and roles is more efficient. Tier-three genes also carry documented trade-offs that weaken other combat stats as they level up. Thermophile depth reduces initiative, predator depth reduces percent damage, and pathogen depth reduces armor. The exact per-level effects are in src/game/data/genes.mjs and are reported in the state.

## Roles and culture viability

Nutrients gathered between trials are spent to grow the culture. Collectors drive the research-point economy but are fragile and do not fight. Defenders are the culture's damage and the front line that absorbs casualties. Curators are expensive but spawn defenders back into the line mid-trial, buff the culture's offense, and hold genetic diversity that staves off inbreeding depression once a lineage is committed. A culture that neglects any role falters. The role costs and duties are in src/game/data/roles.mjs.

Culture viability is a single protected pool representing the core flask. It does not fight, but the run ends the instant it reaches zero. Between trials that are survived it recovers a fixed amount up to its maximum.

Once a lineage is committed, inbreeding depression applies when curators are too small a share of the culture. The state reports an inbreeding factor that scales combat offense and toughness down when curator diversity falls below the safe ratio.

Stored nutrients do not keep well. After each survived trial the nutrients already in storage first decay by the level's drift fraction, then the trial's nutrient income is added, and finally a storage cap discards any surplus, so hoarding nutrients across generations is wasteful. Research points do not decay.

## How a trial resolves

Each trial is one of three archetypes drawn from the seed. A heat trial stresses thermophile adaptations. A predator trial stresses carapace and reflex genes. A pathogen trial stresses antigen and antibody expression. A trial is described in aggregate by its health, the damage it deals to the culture each round, its armor, and its speed.

A trial runs in rounds up to the round cap. Each round the faster side acts first, decided by the culture's initiative against the trial's speed. The culture's offense is its defender count times per-defender attack times the strike multiplier times the curator buff, reduced by the trial's armor, plus percent and damage-over-time which ignore armor and plus the opening burst on the first round, all scaled by the inbreeding factor. The trial's attack, reduced by the culture's damage reduction and armor, becomes a casualty pool that removes units, defenders first and then the curators that guard viability; once both are gone the leftover pool strikes viability directly, while collectors stay in the incubator and take no combat losses. At the end of each round curators spawn defenders back toward the trial's starting count. The trial is survived when the enemy health reaches zero while viability still lives; if viability hits zero the culture collapses, and if the round cap passes with the enemy still standing the culture is overrun. The full resolution lives in src/game/combat.mjs.
