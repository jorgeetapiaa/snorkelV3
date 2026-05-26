# Scoring Model

Each hidden order wave is picked with the same submitted strategy. Picked units earn points, urgent orders earn bonuses when handled early, and clearing a wave without late or over-capacity work earns a completion bonus.

Travel distance, aisle congestion, packing-station overload, battery shortfalls, and late urgent orders subtract points. The final score is the sum of all wave scores in the seeded tournament.

The public state includes the warehouse layout and scoring constants, but not the hidden order waves before submission.
