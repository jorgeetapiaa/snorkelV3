# Scoring Model

Each hidden delivery rush is executed with the same submitted strategy. Plated dishes earn points, rush tickets earn bonuses when delivered on time, and clearing a rush without spoilage or lateness earns a completion bonus.

Prep-station congestion, oven backlog, holding food past spoilage tolerance, and late rush deliveries subtract points. The final score is the sum of all rush scores in the seeded tournament.

The public state includes the kitchen layout and scoring constants, but not the hidden delivery rushes before submission.
