# Scoring Model

Each hidden board is played with the same submitted strategy. Safe revealed cells earn points, low-risk frontier choices earn small bonuses, and clearing the target safe-cell count awards a completion bonus.

Revealing a mine ends that board and applies a penalty. The final score is the sum of all board scores in the seeded tournament.

The public state includes board dimensions, mine count, and allowed cells, but not mine locations before submission.
