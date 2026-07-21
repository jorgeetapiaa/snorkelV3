# Clockwork railway handbook

The signalmaster clears trains through a block railway one tick at a time. Every train has a fixed simple route, a release tick, a delivery deadline, and a positive priority. A train outside the railway enters its first route block when cleared. A train on its final block leaves the railway when cleared again.

## Dispatches

At each tick the policy receives the complete railway observation and returns one dispatch. The clear array names every ready train allowed to advance exactly one route step during that tick. Ready trains omitted from clear wait in place. Scheduled and delivered trains cannot be cleared.

Movement is simultaneous. Two trains cannot enter the same block. A train may enter an occupied block only when its occupant advances during the same dispatch. Two trains cannot exchange blocks head-on. A block listed as closed for the current tick cannot be entered, although a train already there may leave.

## Junctions

Transitions may name a junction and required setting. Clearing a train over that transition aligns the junction automatically. One dispatch cannot require two settings from the same junction. Changing a junction from its current setting consumes one switch change, and a campaign fails if the cumulative switch_change_budget would be exceeded.

Entry into the first route block and departure from the final route block do not use a transition or change a junction.

## Victory and score

A campaign is won when every train leaves the railway before max_ticks. Each delivered train earns 300 points plus 40 times its priority. Delivery on or before deadline earns another 80 times priority. Late delivery loses 10 times priority for every late tick. Each tick a ready train waits loses 2 times priority, and each junction change loses 3 points.

The policy must clear the timetable and meet minimum_score. Campaigns, including all closures and future train releases, are deterministic and visible in each observation.
