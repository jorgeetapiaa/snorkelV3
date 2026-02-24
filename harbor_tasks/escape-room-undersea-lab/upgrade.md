# Escape Room Undersea Lab - Difficulty Upgrade Plan

This document outlines multiple versions and iterations to progressively increase the difficulty of the escape-room-undersea-lab task, targeting significantly lower agent winrates.

## Current State Analysis

**Current Difficulty Factors:**
- Static chamber connections (fixed map)
- Linear puzzle progression (clear order)
- Simple puzzles with obvious solutions
- No time pressure or resource constraints
- No dynamic elements or randomness
- Deterministic exit code generation

**Target Difficulty Level:**
Similar to time-loop-mansion (hard difficulty, ~45 min expert time, ~120 min junior time)

---

## Version 1: Dynamic Pressure System (Medium Difficulty)

### Changes:
1. **Pressure/Turn System**
   - Add turn counter (max 200 turns)
   - Each action consumes 1 turn
   - Pressure increases over time (affects puzzle difficulty)
   - Some chambers become inaccessible after certain turn thresholds

2. **Multiple Puzzle Solutions**
   - Power routing: Multiple valid sequences (A->B->C->D, A->C->B->D, etc.)
   - Each sequence has different power efficiency
   - Exit code depends on which sequence was used

3. **Hidden Dependencies**
   - Remove explicit hints about puzzle order
   - Archive unlock requires visiting multiple chambers first
   - Some connections only appear after specific puzzles

### Expected Impact:
- Winrate: ~60-70% (down from ~90%+)
- Forces agents to explore and understand dependencies
- Adds time pressure without being too restrictive

---

## Version 2: Seed-Based Randomization (Medium-Hard Difficulty)

### Changes:
1. **Seed-Dependent Puzzles**
   - Power routing solution varies by seed (different valid sequences)
   - Sequence puzzle pattern changes (Fibonacci, prime, geometric, etc.)
   - Cipher type varies (Caesar, Vigenere, Atbash) based on seed
   - Airlock code length and format vary

2. **Dynamic Chamber Layout**
   - Chamber connections rotate based on seed
   - Some chambers may be inaccessible initially
   - Additional chambers unlock as puzzles are solved

3. **Exit Code Generation**
   - Exit code formula changes based on seed
   - Must extract formula from game output or reverse-engineer
   - Formula combines puzzle solutions in seed-dependent order

### Expected Impact:
- Winrate: ~40-50%
- Requires understanding game logic, not just memorizing solutions
- Forces agents to analyze code and adapt

---

## Version 3: Temporal Phase System (Hard Difficulty)

### Changes:
1. **Time-Based Phase Changes**
   - Lab operates in 4 phases (like time-loop-mansion)
   - Phases cycle every 20 turns
   - Chamber connections change between phases
   - Some puzzles can only be solved in specific phases

2. **Phase-Dependent Puzzles**
   - Power routing: Different solutions for different phases
   - Sequence puzzle: Phase determines which sequence type
   - Archive access: Only available in phases 2 and 4
   - Flooded corridor: Drainage rate varies by phase

3. **Phase-Aware Navigation**
   - Must plan route accounting for phase changes
   - Some chambers become blocked in certain phases
   - Optimal path requires timing puzzle solutions with phase transitions

### Expected Impact:
- Winrate: ~25-35%
- Requires temporal planning and phase awareness
- Significantly more complex pathfinding

---

## Version 4: NPCs and Resource Management (Hard Difficulty)

### Changes:
1. **Hostile NPCs/Systems**
   - Security patrols move through chambers (seed-based patterns)
   - Must avoid or disable security systems
   - Some chambers blocked when security is active
   - Security patterns change with phases

2. **Resource Constraints**
   - Limited power cells (consumed by certain actions)
   - Oxygen levels decrease over time
   - Must solve puzzles efficiently to conserve resources
   - Some solutions require more resources than others

3. **Multiple Solution Paths**
   - Different puzzle solutions have different resource costs
   - Can choose easier puzzles but they consume more resources
   - Must balance puzzle difficulty vs resource consumption

### Expected Impact:
- Winrate: ~20-30%
- Adds resource management complexity
- Requires optimization, not just correctness

---

## Version 5: Multi-Layer Cipher and Code Analysis (Very Hard Difficulty)

### Changes:
1. **Complex Cipher System**
   - Multi-layer encryption (e.g., Caesar + Vigenere + Transposition)
   - Cipher key must be derived from multiple puzzle solutions
   - Different cipher layers revealed by different puzzles
   - Must combine information from multiple sources

2. **Exit Code Complexity**
   - Exit code requires mathematical computation
   - Formula involves: power sequence values, sequence answer, cipher key, airlock code
   - Formula format: `hash(power_seq, seq_ans, cipher_key, airlock_code) % 10000000000`
   - Must understand hash function from game code

3. **Information Scattered Across Chambers**
   - Cipher hints in multiple chambers
   - Must collect and combine information
   - Some information only available in specific phases
   - Red herrings and false clues

### Expected Impact:
- Winrate: ~15-25%
- Requires deep code analysis and mathematical reasoning
- Forces understanding of cryptographic concepts

---

## Version 6: Full Temporal Planning with NPCs (Extreme Difficulty)

### Changes:
1. **Complete Time-Loop System**
   - 4 phases cycling every 20 turns (like time-loop-mansion)
   - Chamber connections change per phase
   - NPCs (security systems) move in seed-based patterns
   - Must intercept NPCs at right time/phase to disable them

2. **Interdependent Puzzle Timing**
   - Puzzles must be solved in specific phases
   - Some puzzles unlock others only in certain phases
   - Must coordinate multiple puzzle solutions across phases
   - Optimal solution requires phase-aware BFS pathfinding

3. **Complex Exit Code**
   - Exit code = `f(power_seq, seq_ans, cipher_key, airlock_code, phase_sequence)`
   - Phase sequence = order of phases when puzzles were solved
   - Formula requires understanding all game mechanics
   - Must track phase transitions during puzzle solving

4. **Turn Limit**
   - Maximum 150 turns (stricter than time-loop-mansion)
   - Forces efficient planning
   - Some solutions may be impossible if not optimized

### Expected Impact:
- Winrate: ~10-20%
- Requires sophisticated pathfinding and temporal planning
- Similar complexity to time-loop-mansion
- Forces agents to understand and model game state

---

## Version 7: Procedural Generation and Obfuscation (Extreme Difficulty)

### Changes:
1. **Procedural Puzzle Generation**
   - Puzzle types and solutions generated from seed
   - Power routing: Variable number of nodes (6-10), custom sequences
   - Sequence puzzles: Random pattern types (arithmetic, geometric, Fibonacci, prime, etc.)
   - Cipher: Random type and key from seed

2. **Code Obfuscation**
   - Game code uses obfuscated variable names
   - Critical logic in base64-encoded strings (like time-loop-mansion)
   - Must decode and understand obfuscated code
   - Exit code formula hidden in obfuscated sections

3. **Dynamic Exit Code Formula**
   - Formula itself varies by seed
   - Must reverse-engineer formula from game behavior
   - Formula components discovered through experimentation
   - No explicit formula in code comments

4. **Multi-Step Code Analysis**
   - Must decode base64 strings
   - Must understand obfuscated logic
   - Must trace through multiple layers
   - Requires multiple iterations of code reading

### Expected Impact:
- Winrate: ~5-15%
- Requires advanced code analysis and reverse engineering
- Forces understanding of obfuscation techniques
- Similar to hardest time-loop-mansion variants

---

## Implementation Priority

### Phase 1 (Quick Wins - 1-2 weeks):
- **Version 1**: Dynamic Pressure System
- **Version 2**: Seed-Based Randomization

### Phase 2 (Medium Term - 3-4 weeks):
- **Version 3**: Temporal Phase System
- **Version 4**: NPCs and Resource Management

### Phase 3 (Long Term - 6-8 weeks):
- **Version 5**: Multi-Layer Cipher
- **Version 6**: Full Temporal Planning
- **Version 7**: Procedural Generation

---

## Testing Strategy

For each version:
1. **Baseline Test**: Run with oracle agent (should achieve 100%)
2. **Agent Testing**: Test with codex, claude-code, and other agents
3. **Winrate Target**: Each version should reduce winrate by 15-25%
4. **Time Analysis**: Measure average completion time
5. **Failure Mode Analysis**: Identify common failure points

---

## Metrics to Track

- **Winrate**: Percentage of successful completions
- **Average Time**: Mean time to solution
- **Puzzle Success Rate**: Individual puzzle completion rates
- **Common Errors**: Most frequent failure modes
- **Code Analysis Depth**: How deeply agents analyze game code
- **Planning Quality**: Whether agents use pathfinding vs random exploration

---

## Notes

- Each version should maintain deterministic behavior with fixed seed
- Solutions should still be automatable (not require human intuition)
- Difficulty should come from complexity, not ambiguity
- All versions should be solvable by oracle agent
- Consider backward compatibility for existing solutions

