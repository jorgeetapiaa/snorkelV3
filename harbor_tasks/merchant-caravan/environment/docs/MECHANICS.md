# Mechanics

## The circuit and stops

A level fixes a circuit of towns and a number of stops. The caravan visits the circuit in order, repeating it until it has made the required number of stops, so a long run revisits the same towns on later legs with prices that have moved. At each stop you trade freely, and then you travel to the next stop. Travelling away from the final stop ends the run.

## Markets and prices

Every town quotes a buy price and a sell price for each good. Both are set from the same mid price, the buy quote a fixed margin above it and the sell quote the same margin below it, so buying and immediately reselling in one town always loses money. The mid price is the good's base price scaled by two things: the town's relationship to that good, and a per-leg market swing. A town's own produce trades below base there and a good the town demands trades above base there. The market swing moves the price up or down within the good's volatility band and is fixed by the seed, the town, the leg, and the good, so the same stop on the same seed always quotes the same prices. The price and margin formulas live in src/game/pricing.mjs, the goods in src/game/data/goods.mjs, and the town supply and demand in src/game/data/towns.mjs.

## Goods, cargo, and capacity

Each good has a base price, a volatility, a weight per unit, and a spoil fraction. The caravan has a cargo capacity measured in weight; a purchase is allowed only if the added weight fits. Heavier goods therefore tie up more capacity per unit, and higher-volatility goods swing further from base and so open wider gaps between towns. Perishable goods have a non-zero spoil fraction and lose that fraction of their quantity, rounded down, on every journey, so they must be sold within a few stops of buying them.

## Journeys and hazards

Each journey between two towns draws exactly one hazard, keyed to the seed and the journey index. A clear journey passes without incident. A raid steals a fraction of every good in the cargo, rounded down; each hired guard cancels part of that fraction up to a cap, so guards protect a valuable load. A toll charges gold in proportion to the cargo weight carried, so a heavier caravan pays more. Every hazard also carries a magnitude that scales its severity. On every journey, hazard first and then spoilage are applied to the cargo before the caravan arrives at the next stop. The hazard model and guard mitigation live in src/game/data/events.mjs.

## Guards and wagons

Between trades you can spend gold on the caravan itself. Hiring a guard permanently raises raid mitigation; adding a wagon permanently raises cargo capacity by a fixed block. Each further guard and each further wagon costs more than the last. Both are investments that only pay off if the rest of the run makes use of them.

## The run

The caravan starts with a pool of gold and no cargo. Buying, selling, hiring guards, and adding wagons happen at the current stop; travelling advances to the next stop and resolves that journey's hazard and spoilage. When the caravan travels away from the final stop the run is complete. Because remaining cargo is not counted at the end, goods left unsold when the run ends are worth nothing.
