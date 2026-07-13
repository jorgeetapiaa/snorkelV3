# Burrow keeper's field almanac

The replay field models one colony across a fixed line of raids. Before each raid, a keeper may spend forage on the nest, spend food on brood, or advance into battle. A campaign is deterministic for its tier, seed, and turns. Its observation therefore includes the complete raid roster as well as the colony's current resources and condition.

## Reading an observation

The tier selects either the twelve-raid trail campaign or the sixteen-raid river campaign. Raid is one-based and identifies the enemy in current_raid. Raid_roster contains every enemy in order. The score target is 2650 on trail and 4850 on river. A successful field replay ends with status complete, end_reason colony_triumphant, and a score at or above the tier target.

Forage never spoils. Food left after a battle is reduced by spoilage before new food arrives, then limited by food_cap. Income_preview reports the next forage and food settlement at the colony's present size. The queen regenerates only after a cleared raid.

## Brood castes

Foragers do not fight. They increase forage income through the square root of their count and preserve the colony's digging economy. Soldiers supply ordinary attack and absorb losses first. Majors cost three food each, increase offense, restore soldiers between combat rounds, and stand between a broken soldier line and the queen. The observation's caste_catalog gives each caste's food cost, toughness, and score value.

## Chamber galleries

Fortress, chemical, and network each contain three chambers of increasing depth. A depth-two chamber requires its depth-one chamber, and depth three requires depth two. Digging any deep chamber specializes the colony into that gallery and seals the deep chambers of the other two galleries. Shallow chambers remain available in every gallery.

Palisade, moat, and vault provide armor, damage reduction, and toughness. Formic, acid, and spore provide flat damage, percentage damage, and armor-bypassing damage. Galleries, broodcomb, and warren provide initiative, a strike multiplier, and an opening burst. Taking a chamber from level L to L plus one costs L plus one forage. The chamber_menu reports prerequisites, current level, next cost, and whether each chamber is open.

## Raids

Beetles hit harder than their listed attack. Swarms deal an amplified strike when their speed exceeds colony initiative. Termites have reinforced armor against physical damage and a large health pool, while chemical percentage and spore damage still pass through their plating. Soldiers attack using the chamber-adjusted soldier value and major multiplier. Casualties fall on soldiers, then majors, then the queen. A raid also fails if the enemy remains after the round cap.

The replay driver loads a policy module once and calls its selectTurn export with a deeply frozen observation before every decision. The function returns one turn object synchronously. It must be one legal dig, brood, or advance turn matching /app/schemas/turn.schema.json.
