# Mycelium frontier handbook

A campaign is an undirected patch network played for a fixed number of turns. The colony begins at start.patch. It must keep that heartwood alive, reach every required root, and finish above minimum_score.

Each turn contains at most operation_limit operations, applied in array order:

- grow moves through one listed edge from an owned patch into an unowned patch. It costs biomass equal to the target hardness, must leave at least one biomass at the source, and creates the new colony with one biomass.
- reinforce spends 1 through 3 biomass at an owned patch and adds the same amount of resilience.
- fruit spends 1 through 3 biomass at an owned patch and adds amount multiplied by that patch's fruit_value to fruit score.

After operations, every owned patch gains its nutrient plus the current turn's rain, capped at biomass_cap. Frost damages every colony. A patch named by blight takes another 3 hazard. Resilience absorbs hazard one for one and is consumed before biomass is lost.

Colonies at zero biomass die. Any colony no longer connected to start.patch through owned patches also dies. Losing start.patch ends the campaign immediately.

Final score is fruit score plus 25 for each owned patch, 5 for each remaining biomass, and 8 for each remaining resilience. Victory requires the heartwood to survive all turns, every required root to remain owned, and final score to meet minimum_score.
