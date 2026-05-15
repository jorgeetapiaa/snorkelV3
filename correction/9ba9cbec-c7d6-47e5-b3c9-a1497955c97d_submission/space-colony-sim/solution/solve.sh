#!/bin/bash
# Oracle Agent for Space Colony Simulation v2.0 (Extreme Mode)
# Strategy: Research early, build balanced infrastructure, maintain integrity

python3 - <<EOF | python3 /app/app/colony_sim.py
def solve():
    cmds = [
        # Phase 1: Early Research (1-10, DAY)
        "mine", "mine", "mine", "research industrial", "mine",
        "research bio", "mine", "mine", "build smelter", "mine",
        # Phase 2: Night 1 (11-20)
        "mine", "mine", "research quantum", "mine", "mine",
        "mine", "mine", "mine", "mine", "mine",
        # Phase 3: Build Infrastructure (21-30, DAY)
        "build electronics_lab", "build water_recycler", "build water_recycler", "build habitat", "mine",
        "build farm", "build habitat", "build water_recycler", "build oxygen_generator", "build habitat",
        # Phase 4: Night 2 (31-40)
        "mine", "mine", "mine", "build habitat", "mine",
        "repair smelter", "mine", "build habitat", "build water_recycler", "mine",
        # Phase 5: Day 3 (41-50)
        "build habitat", "build farm", "build oxygen_generator", "build habitat",
        "mine", "repair farm", "mine", "repair oxygen_generator",
        "repair power_plant", "mine",
        # Phase 6: Night 3 (51-60)
        "mine", "mine", "repair smelter", "mine",
        "mine", "repair habitat", "mine", "mine",
        "repair water_recycler", "mine"
    ]
    
    for cmd in cmds[:60]:
        print(cmd)
    for _ in range(60 - len(cmds)):
        print("wait")

if __name__ == "__main__":
    solve()
EOF
