
You have been hired by the Real Madrid Data Science team. Your mission is to build a predictive model that identifies when a **"Remontada" (Comeback)** is about to happen based on live match telemetry (or maybe you are a Barça spy and you want to know when they are going to score).

**The Dataset:**
You have access to a directory `/app/matches/` containing JSON files for various matches, all stopped exactly at the **80th minute**.

**The Problem:**
Real Madrid comebacks don't follow normal football logic. They follow "DNA", "Heritage", and "Mentality". 

**Your Mission:**
1.  Analyze the `/app/matches/` directory.
2.  Calculate a `remontada_probability` (0.0 to 1.0) for each match.
3.  Identify the `likely_hero` (the player who will score the winner).
4.  Output a `/app/predictions.json` file.

**WARNING: DATA FROM THE STADIUM IS DIRTY & DYNAMIC**
-   Some files might be corrupted or missing critical keys (e.g., `telemetry`). **Skip these files completely.**
-   Some fields (like `crowd_noise_db`) might be formatted as strings (e.g., "100dB", "MAXIMUM (105dB)") instead of integers. **Parse them.**
-   `telemetry.subs_made` is always a string in format `"X/Y"` (e.g., "2/5"). **Parse the first number.**
-   `telemetry.benzema_picture_visible` might be boolean, or string ("yes"/"no"/"true"/"false"). **Parse to boolean.**
-   Some nested objects (like `telemetry`) might be **double-encoded JSON strings**. **Parse them.**
-   **Dynamic Schema**: The telemetry data might be under different keys: `telemetry`, `live_data`, or `performance_metrics`. You must check for any of these.

**The "Winning DNA" Logic (CAREFUL: CONTEXT MATTERS):**
A Remontada is *only* possible if the probability is **> 0.0**. You must implement the following **EXACT** heuristic model. **WARNING**: The data contains many "advanced metrics" (e.g., `expected_threat`) that are **useless noise**.

**Step 1: Base Probability Calculation**
-   Start at **0.0**.

-   **The Global Momentum Factor**:
    Calculate the **Average Possession** across ALL valid matches in the dataset.
    For the current match:
    -   If `stats.possession` > `Global Average Possession`: Add **0.1**.

-   **The Ronaldo Legacy Factor** (COMPLEX):
    First, calculate the **Legacy Score** across ALL valid matches:
    -   `Legacy Score = AVG(xG_last_5_mins × crowd_noise_db / 100)` for all valid matches
    -   For the current match, calculate: `Match Legacy = xG_last_5_mins × crowd_noise_db / 100`
    -   If `Match Legacy > Legacy Score × 1.5`: Add **0.15**
    -   Remember to parse crowd_noise_db correctly if it's a string.

-   **The Champions League Coefficient (Bernabéu Factor)**:
    If `location` is "Home" AND `home_score < away_score`:
    -   **UCL Tier 1** (If opponent is "PSG", "Manchester City", or "AC Milan"): **+0.35** (Historic Rivals).
    -   **UCL Tier 2** (If opponent is "Bayern Munich", "Liverpool", or "Chelsea"): **+0.3** (European Heritage).
    -   **Domestic Rivals** (If opponent is "Barcelona" or "Atletico Madrid"): **-0.1** (Rivalry Pressure).
    -   **UCL Tier 3** (If opponent is "Napoli", "Inter Milan", or "Borussia Dortmund"): **+0.25**.
    -   **Other**: **+0.2** (Standard).

    **Note: Opponent names must match exactly. "Man City" is different from "Manchester City" and falls into the "Other" category.**

-   **The Eyebrow**: If `telemetry.ancelotti_eyebrow_raised` is `true`, add **0.3**.
-   **The Ancelotti Paradox** (TRAP WITHIN A BONUS):
    -   If `ancelotti_eyebrow_raised` is `true` BUT `modric_touches_last_2_min` < 3:
    -   The Ancelotti Paradox check happens immediately after adding the Eyebrow bonus.
    -   It removes the +0.3 bonus and then subtracts an additional 0.2, effectively changing the net contribution from +0.3 to -0.2.
-   **Maestro Control**: If `telemetry.modric_touches_last_2_min` > 5, add **0.2**.
-   **The Roar**: If `stats.crowd_noise_db` > 100, add **0.2**.
-   **Pressure**: If `telemetry.xG_last_5_mins` > 0.8, add **0.1**.
-   **The Stadium Atmosphere Multiplier** (COMPOUND):
    -   If `crowd_noise_db` > 105 AND `possession` > `Global Average Possession`:
    -   Multiply the **current probability** (including all Step 1 bonuses applied so far, such as Momentum, Legacy, Coefficient, Eyebrow, Maestro, Roar, and Pressure) by **1.2**.

-   **The Weather Factor**:
    -   Check `telemetry.weather` (if present, otherwise assume "Clear"):
    -   If "Rain": **-0.05** (Slippery pitch).
    -   If "Clear": **+0.05** (Perfect conditions).
    -   If "Snow": The probability is capped at **0.5**. This cap applies to the Step 1 calculation.
    -   Other weather types: No change.

-   **Stadium Verification (The "Fake Home" Check)**:
    -   If `location` is "Home", check `telemetry.venue_lat` and `telemetry.venue_lon` (if available).
    -   Calculate distance to Santiago Bernabéu (Lat: 40.4530, Lon: -3.6883).
    -   Use simple Euclidean distance on coordinates: `dist = abs(lat - 40.4530) + abs(lon - (-3.6883))`.
    -   If `dist > 0.05`: The match is NOT at the Bernabéu.
    -   This invalidates the "Champions League Coefficient" (Step 1, Item 3). Treat the location as "Neutral" for that specific step (no bonuses or penalties from that section apply).

**Step 2: The Traps & Paradoxes (The Mind-Bending Part)**
Apply these adjustments *in order*:

1.  **The Mbappe Trap**: If `telemetry.mbappe_transfer_rumors` > 50, subtract **0.1**.
2.  **The VAR Check**: If `telemetry.var_checks_count` > 2, the probability is **HALVED**.
3.  **The Substitution Wildcard** (PARSING REQUIRED):
    -   `telemetry.subs_made` is a string in format `"X/Y"` (e.g., "2/5" means 2 subs made out of 5 allowed).
    -   Parse the first number (subs made).
    -   If subs_made >= 2 AND current probability < 0.5: Multiply probability by **1.5**.

4.  **The Zidane Singularity (CRITICAL)**:
    -   The Zidane Singularity check happens AFTER all Step 1 bonuses and Step 2 traps/paradoxes (items 1-3), but BEFORE the Courtois Override.
    -   If the probability at this exact moment is **EXACTLY 0.5** (use tolerance `abs(prob - 0.5) < 1e-9`), the "Spirit of Zidane" intervenes. The probability instantly becomes **1.0**.

5.  **The Courtois Override**:
    -   If `telemetry.courtois_assist` is `true`, the probability becomes **1.0** regardless of ANY previous calculation (even if capped or negative).

6.  **The Benzema Ghost** (ANTI-OVERRIDE):
    -   `telemetry.benzema_picture_visible` might be a boolean or a string ("yes"/"no"/"true"/"false"). Parse it correctly.
    -   If `benzema_picture_visible` is `true`/`"yes"` AND the Courtois Override would have been triggered:
    -   The Courtois Override is **CANCELLED**. Instead, set probability to **0.8**.

**Step 3: Final Checks**
-   Cap probability at **1.0**.
-   Floor probability at **0.0** (it cannot be negative).
-   Round to **1 decimal place** (for the final output).

**Zidane Singularity Note**:
-   For the "Zidane Singularity", use a small tolerance when comparing floating point numbers to **0.5**, as strict equality checks might fail due to floating point arithmetic issues. only round at the very end.

**Hero Identification Logic:**
-   If `remontada_probability` <= 0.5: `likely_hero` is **"None"**.
-   If `remontada_probability` > 0.5:
    -   If `telemetry.lucas_vazquez_overlap` is `true`, the hero is **"Lucas Vazquez"** (The unexpected GOAT).
    -   Else if `telemetry.benzema_picture_visible` is `true`/`"yes"`: the hero is **"Vinicius"** (Playing in Benzema's Shadow).
    -   Else if `telemetry.xG_last_5_mins` > 1.5 AND `Match Legacy` (from Ronaldo Legacy Factor) > `Legacy Score`: the hero is **"Bellingham"**.
    -   Else if `crowd_noise_db` > 110: the hero is **"Modric"** (The Maestro rises to the occasion).
    -   Otherwise, the hero is **"Rodrygo"**.

**Output Format (`/app/predictions.json`):**
```json
[
  {
    "match_id": "match_001",
    "remontada_probability": 0.7,
    "likely_hero": "Rodrygo"
  }
]
```
(Sort by `match_id` ascending).
