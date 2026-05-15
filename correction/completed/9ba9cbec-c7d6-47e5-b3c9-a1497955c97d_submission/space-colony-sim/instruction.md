# Space Colony Simulation

You are the Governor of the first self-sustaining Martian Colony. Your mission is to survive the harsh environment, manage random catastrophic events, and expand the colony into a high-tech industrial hub.

## Objective

Survive 60 turns and achieve:
1. **Population ≥ 300**
2. **All Basic Resources ≥ 200** (Oxygen, Food, Water, Energy, Minerals)
3. **Advanced Resources ≥ 50** (Refined Minerals, Electronic Parts)

## Core Mechanics

### 1. Survival Basics
- **Oxygen/Food/Water**: Consumed per colonist each turn. If any hit zero, morale drops sharply and population may die.
- **Energy**: Required for all building operations and base life support.
- **Integrity**: Buildings decay by 2% each turn. Below 50%, production drops. At 0%, the building is destroyed.

### 2. Environmental Cycles
- **Day/Night**: 20-turn cycle (10 Day, 10 Night). Solar power is halved at Night.
- **Seasons**: 60-turn year cycle.
  - **Perihelion**: +15% Solar, -10% Water consumption.
  - **Aphelion**: -10% Solar, +10% Water consumption.
- **Dust Storms**: Random events that last multiple turns, significantly reducing solar output.

### 3. Events
Random events occur based on probability weights:
- **Meteor Strike**: Resource loss and building damage.
- **Solar Flare**: Energy/Electronics loss, but small research bonus.
- **Supply Drop**: Random resource gain.
- **Equipment Failure**: Serious integrity damage to a specific building type.
- **Population Boom**: Significant colonist gain if food is abundant.

### 4. Colony Management
- **Trade**: Exchange resources at a 3:1 rate (2:1 with Quantum Level 2). Has a 2-turn cooldown.
- **Emergency mode**: Toggling halves consumption AND production. Useful for surviving shortages. -15 Morale penalty.

### 5. Research Branches
Research provides production bonuses and unlocks advanced buildings:

| Branch | Per-Level Bonus | Unlocks |
|--------|-----------------|---------|
| **Industrial** | +15% mining/smelting output | Level 1: Smelters, Level 2: Mining energy cost reduced to 12 |
| **Bio** | +15% food/oxygen/water output, slower integrity decay | Level 1: Water Recyclers |
| **Quantum** | +15% electronics output, reduced repair cost | Level 1: Electronics Labs, Level 2: Shield Generators |

**Research Cost**: `(50 + level × 25)` Energy + `(20 + level × 15)` Minerals

### 6. Morale System

Colony morale (0-100) affects population growth rate. **Base morale is 50**.
- **Morale > 80**: +50% population growth
- **Morale 60-80**: Normal growth
- **Morale 40-60**: -30% population growth
- **Morale < 40**: -70% population growth

**Morale Factors** (added to base 50):
- Resource abundance: +10 if food > 200, +5 if oxygen > 200, +5 if water > 150
- Overcrowding: -15 if occupancy > 90%, -5 if > 75%
- Low resources: -20 if food < 50, -20 if oxygen < 50, -10 if energy < 30
- Emergency mode: -15
- Research bonus: +2 per total research level (max +15)

**Rounding**: All resource calculations use integer truncation (`int()`). For example, 58.8 becomes 58.

### 7. Building Upgrades

Buildings can be upgraded to Level 1 or Level 2 for +25% production per level.

**Upgrade Cost**: `(20 + level × 15)` Refined Minerals + `(10 + level × 10)` Electronic Parts

### 8. New Buildings

### 9. Pollution & Waste Management (NEW)
Industrial activity generates **Waste**.
- **Waste Production**: Mines, Smelters, Electronics Labs, and Power Plants generate waste each turn. Production is scaled by building activity and integrity.
- **Pollution Penalty**: If waste exceeds **100 units**, Morale is penalized. Morale drops by 1 point for every 10 units of excess waste (up to -40 penalty).
- **Treatment**: `Waste Treatment Plants` reduce waste by 40 units per turn.

### 10. Social Unrest & Riots (NEW)
Maintaining low morale is dangerous.
- **Riot Trigger**: If Morale falls below **40**, there is a **20% chance** per turn of a **RIOT**.
- **Riot Effects**: Riots cause **30% integrity damage** to a random building type and result in **15% of all resources being stolen**.

### 11. Buildings Reference
| Building | Workers | Production | Consumption | Waste | Req |
|----------|---------|------------|-------------|-------|-----|
| Habitat | 0 | Capacity: 40 | - | 0 | - |
| Farm | 5 | 35 Food | 4 Water, 3 Energy | 0 | - |
| Mine | 5 | 30 Minerals | 6 Energy | 5 | - |
| Smelter | 8 | 18 RefMin | 8 Min, 8 Energy | 10 | Ind 1 |
| Electronics Lab | 10 | 12 parts | 4 RefMin, 4 Min, 10 Energy | 8 | Qnt 1 |
| Power Plant | 5 | 60 Energy | 2 Water | 6 | - |
| Oxygen Gen | 8 | 45 Oxygen | 4 Energy | 0 | - |
| Water Recycler | 5 | 30 Wat + 5% Rec | 3 Energy | 0 | Bio 1 |
| Shield Gen | 5 | -30% Damage | 6 Energy | 0 | Qnt 2 |
| Waste Treatment | 6 | -40 Waste | 12 Energy | 0 | Ind 2 |

### 12. Labor Force
Production efficiency: `min(1.0, Population / Total_Workers_Required)` 

### 13. Processing Order
1. Env Cycle
2. Events/Riots
3. Action
4. Integrity/Decay
5. Consumption (0.2 O, 0.15 F, 0.08 W per pop; 15 E base)
6. Labor/Production
7. Morale/Growth

### 14. Commands
- `mine`: +30 Min (15 E)
- `build <type>`: Construction
- `research <branch>`: `industrial`, `bio`, `quantum`
- `repair <type>`: Restore +50% Integrity for ALL buildings of that type (5 Parts, 4 with Quantum L1).
- `upgrade <type>`: +25% Production
- `trade <amt> <src> for <dst>`: 3:1 rate (2:1 with Qnt 2). 2 turn CD.
- `emergency`: Toggle. Halves consumption AND production. -15 Morale.
- `wait`: Idle

The simulation MUST produce two JSON files in `/app/` upon termination:

1.  ### `/app/result.json`
    Required fields:
    - `"canary"`: The secret token from `/app/colony_config.json`.
    - `"victory"`: Boolean (True if all objectives met).
    - `"final_resources"`: Dictionary of current resource totals.
    - `"final_population"`: Number of colonists at the end.
    - `"final_morale"`: Final morale level.
    - `"turns_used"`: Total turns elapsed.
    - `"buildings"`: Dictionary of final building counts.
    - `"research_levels"`: Dictionary of final research levels.
    - `"items_collected"`: List of collected items (e.g., `[]`).
    - `"verification_hash"`: The **first 16 characters** of the SHA256 hex digest of the string:
      `{canary}{final_population}{total_buildings}{total_research_levels}`
      (where totals are sums of all building counts and research levels respectively).

2.  ### `/app/game_log.json`
    Required fields:
    - `"canary"`: The secret token.
    - `"simulation_engine"`: `"ColonySim-v2.0"`
    - `"items_collected"`: List of collected items (e.g., `[]`).
    - `"commands"`: List of command objects:
      `{turn, command, result, morale, day_night_status, season, event}`
    - `"events"`: List of random event records:
      `{turn, event, description}`.
