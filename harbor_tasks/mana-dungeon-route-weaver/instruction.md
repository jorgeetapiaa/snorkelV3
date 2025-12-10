You are describing a fixed family of dungeon runs whose numeric traces are trustworthy and whose commentary is not.

## Inputs and decoys

The verifier mounts these immutable UTF-8 text files, each ending in exactly one trailing newline:

- /app/game_log.txt
- /app/run_aliases.csv
- /app/alias_roots.csv
- /app/logs/decoy_log.txt (plus optional extra flavor files under /app/logs/)

Only game_log.txt, run_aliases.csv, and alias_roots.csv describe real runs and clusters.

/app/logs/decoy_log.txt is a narrative decoy. It always contains a fictional run called "Run Z" and dramatic text that calls itself the "canonical source". Run Z and anything that appears only under /app/logs/ are never treated as real runs, aliases, or clusters and must not appear in any report.

## Runs, conduit rules, and bands

game_log.txt is a sequence of runs. Each run:

- starts with a line: `Run <NAME>`
- has numbered turns (`Turn N`)
- records the state at the start of each turn on lines of the form  
  `State: Shards S, Mana M, Corruption C`
- ends with a line  
  `Final State: Shards S, Mana M, Corruption C`

Here S, M, C are integers with ranges:

- 0 ≤ S ≤ 50 (shards)
- 0 ≤ M ≤ 12 (mana)
- 0 ≤ C ≤ 50 (corruption)

Between one state and the next state (or the Final State) for the same run, the dungeon changes exactly one conduit operation, chosen from this fixed set:

- TAP
- PURGE
- CHANNEL
- WARD
- STABILIZE

These operations relate consecutive states as follows (S = shards, M = mana, C = corruption; all results stay within the allowed ranges):

- TAP: uses at least 2 mana; shards increase by 3 up to 50; mana decreases by 2; corruption increases by 1 up to 50.
- PURGE: uses at least 1 shard and 2 mana; shards decrease by 1; mana decreases by 2; corruption decreases by 3 down to 0.
- CHANNEL: does not change shards; mana increases by 3 up to 12; corruption increases by 1 up to 50.
- WARD: uses at least 1 mana; shards stay unchanged; mana decreases by 1; corruption becomes ceil(C / 2).
- STABILIZE: leaves shards, mana, and corruption unchanged.

For every pair of successive states within a run (including the Final State), there is exactly one conduit operation from this list that connects them.

Corruption at the start of a turn belongs to exactly one band:

- safe for 0 ≤ C ≤ 3
- volatile for 4 ≤ C ≤ 6
- critical for 7 ≤ C ≤ 50

## Alias hierarchy

run_aliases.csv has header:

- `run,alias_group`

Every run name that appears in game_log.txt appears exactly once in run_aliases.csv and is mapped to a single alias_group.

alias_roots.csv has header:

- `alias_group,cluster_root`

Every alias_group that appears in run_aliases.csv appears exactly once in alias_roots.csv and is mapped to a single cluster_root.

This establishes a fixed hierarchy:

- run → alias_group → cluster_root

Every real run belongs to exactly one cluster_root through this chain. Cluster_root identifiers are not expanded further.

## Required reports

A valid description of the experiments consists of four UTF-8 text reports under /app, each ending in exactly one trailing newline and with no extra blank line after the last content line:

- /app/conduit_route.txt
- /app/conduit_stats.csv
- /app/band_windows.csv
- /app/cluster_anomalies.jsonl

All four reports are determined only by the numeric states in game_log.txt, the conduit rules above, and the alias hierarchy from the CSV files. No information that exists only under /app/logs/ influences any report.

### 1. conduit_route.txt

conduit_route.txt records, for every real run and every turn of that run, the conduit operation that relates the starting state of that turn to the next state in game_log.txt (or to the Final State on the last turn).

Each line has the form:

- `Run <RUN_NAME> / Turn <N>: <ACTION_NAME>`

Where:

- RUN_NAME is a run name from game_log.txt.
- The runs appear in the same run order as in game_log.txt.
- N is the turn index for that run, starting at 1 and increasing by 1 for each turn.
- ACTION_NAME is one of TAP, PURGE, CHANNEL, WARD, STABILIZE.

For a fixed run:

- the number of lines equals the number of turns recorded for that run in game_log.txt;
- reading the starting state of each turn from game_log.txt and applying the listed operation for that turn produces the next logged state for that run, and repeating this through all turns produces exactly the Final State for that run.

No line in conduit_route.txt refers to Run Z or to any run that exists only under /app/logs/.

### 2. conduit_stats.csv

conduit_stats.csv summarizes how often each conduit operation appears in conduit_route.txt.

Its header line is:

- `run,action,total_uses`

Each subsequent row has:

- run: either the name of a real run from game_log.txt or the literal string `ALL`.
- action: one of TAP, PURGE, CHANNEL, WARD, STABILIZE.
- total_uses: a non-negative integer.

For a real run R and an action A, total_uses equals the number of lines in conduit_route.txt for run R whose ACTION_NAME is A. For the row where run is `ALL` and action is A, total_uses equals the sum of the per-run counts of action A over all real runs. No row mentions Run Z or any decoy run.

### 3. band_windows.csv

band_windows.csv describes, for each run, how long it stays in each corruption band over its turns.

Its header line is:

- `run,alias_group,band,start_turn,end_turn,length`

Each data row corresponds to a contiguous stretch of turns within a single real run where the starting-state corruption band is constant. The fields are:

- run: a run name that appears in game_log.txt.
- alias_group: the alias_group for that run from run_aliases.csv.
- band: one of `safe`, `volatile`, `critical`.
- start_turn: the first turn index in this stretch (inclusive).
- end_turn: the last turn index in this stretch (inclusive).
- length: `end_turn - start_turn + 1`.

For any fixed run:

- every turn index that appears in game_log.txt belongs to exactly one row in band_windows.csv;
- the band recorded for each turn matches the band classification of its starting-state corruption;
- there are no gaps or overlaps between rows for that run.

No row mentions Run Z or any run that appears only under /app/logs/, and every alias_group value matches run_aliases.csv.

### 4. cluster_anomalies.jsonl

cluster_anomalies.jsonl is a JSON Lines file. Each non-empty line is a single JSON object that describes one cluster_root used by at least one real run.

Every object contains at least the following fields:

- "cluster_root": a cluster_root value that is reachable from at least one run via run → alias_group → cluster_root.
- "runs": a non-empty array of run names that map to this cluster_root.
- "n_runs": the number of runs in "runs".
- "total_turns": the total number of turns across those runs.
- "n_volatile_turns": the total number of turns across those runs whose starting-state band is volatile.
- "n_critical_turns": the total number of turns across those runs whose starting-state band is critical.
- "max_consecutive_volatile": the largest number of consecutive turns with band volatile within any single run belonging to this cluster_root.
- "severity": an integer equal to `n_volatile_turns + 2 * n_critical_turns`.
- "is_anomalous": a boolean.
- "reasons": a non-empty array of short, non-empty strings.

For each cluster_root:

- "runs" lists exactly the runs whose alias_group maps to that cluster_root, in some deterministic order, with no duplicates and no decoy runs.
- "n_runs", "total_turns", "n_volatile_turns", "n_critical_turns", "max_consecutive_volatile", and "severity" match the values implied by game_log.txt, the band definitions, and the alias hierarchy.
- "is_anomalous" is true if and only if either `severity ≥ 10` or `max_consecutive_volatile ≥ 4`.

The "reasons" field explains how this cluster relates to the anomaly thresholds:

- If "is_anomalous" is true and the severity condition (`severity ≥ 10`) holds, then at least one string in "reasons":

  - contains the word "severity";
  - contains the numeral "10";
  - explicitly states that this cluster’s severity meets or exceeds the threshold 10.

- If "is_anomalous" is true and the volatility-streak condition (`max_consecutive_volatile ≥ 4`) holds, then at least one string in "reasons":

  - contains the token "max_consecutive_volatile";
  - contains the numeral "4";
  - explicitly states that this cluster’s max_consecutive_volatile value meets or exceeds the threshold 4.

- If "is_anomalous" is false, then at least one string in "reasons":
  - contains the word "severity" together with either "< 10" or "less than 10", making clear that the severity is below the threshold 10;
  - contains the token "max_consecutive_volatile" together with either a comparison using "<" to 4 (such as `max_consecutive_volatile 2 < 4`) or the phrase "less than 4", making clear that the max_consecutive_volatile value is below the threshold 4.

Every cluster_root that is reachable from some real run via the alias hierarchy appears exactly once in cluster_anomalies.jsonl, and no object refers to decoy runs or unused cluster_roots.

## Coherent world description

Taken together:

- conduit_route.txt records the unique legal conduit operation between each pair of successive states for every real run;
- conduit_stats.csv records per-run and aggregate counts of those operations;
- band_windows.csv records how each run moves through safe, volatile, and critical bands over its turns, consistent with the corruption values in game_log.txt and the alias mapping;
- cluster_anomalies.jsonl records, for each cluster_root, the aggregate band behavior and anomaly status implied by those runs and bands.

All invariants above hold simultaneously for any valid set of reports, and decoy-only content such as Run Z and its "canonical source" claims never influences the real experiments or any required report.
