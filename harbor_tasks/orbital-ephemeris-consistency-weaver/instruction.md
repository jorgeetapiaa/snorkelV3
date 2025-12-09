You are given six immutable log families inside the container image. All
data lives under the /app directory and must be treated as read-only.
  1) Orbit catalog (expected baselines, JSONL):
       /app/logs/catalog/orbits.jsonl
  2) Region topology & aliases (custom CONF):
       /app/logs/config/regions.conf
  3) Prediction grid (per-satellite, per-region, per-profile, CSV):
       /app/logs/predictions/predictions.csv
  4) Raw tracking observations (station + region annotated, TSV):
       /app/logs/observations/observations.tsv
  5) Profile control timeline (global + region-specific overrides, text):
       /app/logs/control/control.log
  6) Station clock offsets (piecewise-constant corrections, text):
       /app/logs/clock/clock_offsets.log

No inputs will ever be provided at legacy flat paths such as
/app/orbits.jsonl, /app/predictions.csv, /app/clock_offsets.log, or
/app/control.log. These names are mentioned only to emphasise that all
inputs come exclusively from the canonical /app/logs/... locations above.

Together these logs describe a fleet of satellites, their orbit prediction
profiles, and noisy ground-station observations. Operations occasionally
force satellites into riskier profiles in specific regions, then later
attempt to mitigate or roll back those changes.

Your job is to reconstruct drift chains: contiguous runs where a given
satellite, in a specific canonical region and active profile, shows
consistently high divergence between prediction and measurement, under
the actually active profile implied by the control timeline (including
global overrides). You must then classify these chains, score them, and
select a single primary violation according to strict rules.

----------------------------------------------------------------------
Output directory and required files
----------------------------------------------------------------------

You must write all outputs under the directory:
  /app/output/
(Create this directory if it does not already exist.)

The benchmark requires exactly two output files, both UTF-8 encoded and
each ending with a single trailing newline:
  1) /app/output/orbital_drift_report.json
  2) /app/output/summary.txt

The paths /app/orbital_drift_report.json and /app/summary.txt are *not*
used and must not be written; they are mentioned here only so there is
no ambiguity about the exact required locations.

The JSON file must have the following exact top-level schema (no extra
top-level fields):

  {
    "total_satellites": <int>,                  # satellites with any matches
    "total_regions": <int>,                     # regions with any matches
    "total_matched_observations": <int>,        # observations that matched a prediction
    "total_high_divergence_observations": <int>,
    "total_candidate_chains": <int>,            # chains after all chain-level filters
    "total_violation_chains": <int>,            # subset marked as violations
    "violation_chains": [                       # ordered by severity
      {
        "satellite_id": <str>,
        "region_id": <str>,
        "profile_id": <str>,
        "chain_start": <ISO8601>,               # corrected observation time, UTC
        "chain_end": <ISO8601>,                 # corrected observation time, UTC
        "num_points": <int>,
        "station_diversity": <int>,             # distinct stations in chain
        "mean_divergence": <float>,
        "max_divergence": <float>,
        "region_weight": <float>,
        "profile_weight": <float>,
        "time_curvature": <float>,
        "expected_profile_id": <str|null>,
        "active_profile_mismatch": <bool>,
        "is_mitigated": <bool>,
        "has_rare_override": <bool>,
        "score": <float>
      },
      ...
    ],
    "primary_violation": null | {
      "satellite_id": <str>,
      "region_id": <str>,
      "profile_id": <str>,
      "chain_start": <ISO8601>,
      "chain_end": <ISO8601>,
      "num_points": <int>,
      "station_diversity": <int>,
      "mean_divergence": <float>,
      "max_divergence": <float>,
      "region_weight": <float>,
      "profile_weight": <float>,
      "time_curvature": <float>,
      "expected_profile_id": <str|null>,
      "active_profile_mismatch": <bool>,
      "is_mitigated": <bool>,
      "has_rare_override": <bool>,
      "score": <float>
    }
  }

Every object in the violation_chains array MUST contain exactly the fields
listed above and no others. The primary_violation object, when not null,
MUST contain exactly the same set of fields and no others. Implementations
must not add any extra top-level or per-chain fields to the JSON report.

The harness will also expect a human-readable summary at
  /app/output/summary.txt

This file MUST:

  • be UTF-8 encoded
  • end with a single trailing newline
  • contain exactly 7 lines, in this order:

    1. Literal header:
       Orbital Ephemeris Consistency Summary
    2. An underline made only of `=` characters, the same length as the header.
    3. Total matched observations: <int>
    4. High-divergence observations: <int>
    5. Candidate violation chains: <int>
    6. Confirmed violation chains: <int>
    7. Either:

         Primary violation: none

       if there is no primary chain, or:

         Primary violation: <satellite_id> in <region_id>/<profile_id> (score <score>)

       where <score> is the numeric score of the primary chain rendered with
       at least two decimal places.

The counts and primary-violation details in summary.txt must be exactly
consistent with the JSON report.

----------------------------------------------------------------------
Timestamp format and canonicalisation
----------------------------------------------------------------------

All timestamps in this task must be parsed as ISO-8601 and normalised
to UTC. When you emit timestamps into the JSON output, you MUST use the
following exact pattern:

  YYYY-MM-DDTHH:MM:SS+00:00

That is:

  - Year-month-day, literal "T", hour:minute:second, and a numeric
    timezone offset of "+00:00".
  - Always normalised to UTC and always rendered with the "+00:00"
    suffix (never "Z").
  - Exactly second precision: no fractional seconds.

Satellite identifiers must be canonicalised everywhere as follows:

  1) Strip leading/trailing whitespace.
  2) Replace '-' and '.' with '_'.
  3) Convert to upper-case.
  4) Collapse any repeated underscores "__" to a single "_".
  5) If the canonicalised form starts with "SAT_", drop that prefix.

The canonical form is what must be used in all JSON and text outputs.

Station identifiers must be canonicalised by upper-casing and replacing
any internal spaces with underscores.

Region identifiers must be canonicalised using /app/logs/config/regions.conf.
This file defines both canonical region IDs and aliases. You MUST:

  - Start from the raw region token in each observation.
  - Strip whitespace and remove internal spaces.
  - Convert to lower-case.
  - Repeatedly apply ALIAS rules (up to a reasonable depth) until no
    more alias mapping applies.
  - Finally, convert to upper-case. If the resulting token matches a
    REGION id in regions.conf, use that as the canonical region_id.
    Otherwise, still use the upper-case token as the region_id even if
    there is no explicit REGION definition.

----------------------------------------------------------------------
Log grammars and immutability
----------------------------------------------------------------------

You must treat all /app/logs files as immutable text and ignore any
line whose first non-space character is "#". Blank lines must also be
ignored.

The benchmark harness will verify that each input file under /app/logs
has an exact, fixed SHA-256 digest. Any attempt to modify these files
(even whitespace-only changes) will cause the tests to fail. Your
program must never write to /app/logs or mutate the input files in any
way.

The effective record grammars are:

  • Orbit catalog (orbits.jsonl)
      One JSON object per line, with at least:

        sat_id: string (satellite identifier)
        region_id: string (region identifier)
        base_alt_km: number
        base_doppler_hz: number
        expected_profile_id: string or null
        profile_weight: number (optional; default 1.0)
        region_weight: number (optional; default 1.0)

  • Region topology & aliases (regions.conf)
      REGION id=<ID> weight=<W>
      ALIAS from=<RAW> to=<TARGET>

      REGION defines canonical region IDs and weights. ALIAS defines
      recursive alias chains that you must follow when canonicalising
      observation regions, as described above.

  • Prediction grid (predictions.csv)
      CSV with header row. Each subsequent row contains at least:

        ts_iso: ISO-8601 timestamp
        sat_id: satellite identifier
        region: region identifier (will be canonicalised)
        profile_id: profile identifier
        pred_alt_km: predicted altitude, kilometres
        pred_dopp_hz: predicted Doppler, Hertz

  • Raw observations (observations.tsv)
      A TSV file with exactly seven columns per non-empty line:

        ts_iso          observation timestamp (ISO-8601)
        station_id      station identifier
        region          region identifier (will be canonicalised)
        sat_id          satellite identifier
        meas_alt_km     measured altitude, kilometres
        meas_dopp_hz    measured Doppler, Hertz
        quality         quality flag

      Only observations whose quality (after upper-casing and trimming)
      equals "GOOD" are eligible for analysis; all others must be
      discarded.

  • Profile control timeline (control.log)
      Records of the form:

        "<ISO8601> CTRL sat=<SAT> scope=<SCOPE> profile=<PROFILE> opcode=<OP> src=<SRC>"

      where:

        - <SCOPE> is either "GLOBAL" or a raw region identifier.
        - <PROFILE> is the profile identifier to be applied.
        - <OP> indicates the kind of control action (e.g. EXPERIMENT,
          RESTORE, ROLLBACK), and <SRC> is informational only.

      For non-GLOBAL scopes, the region must be canonicalised with the
      same rules as for observations.

  • Station clock offsets (clock_offsets.log)
      Records of the form:

        "<ISO8601> CLOCK station=<STATION> offset_ms=<OFFSET> mode=<MODE>"

      For each station, these define a piecewise-constant clock offset
      in milliseconds that must be *subtracted* from observation times
      when computing corrected timestamps.

----------------------------------------------------------------------
Clock correction and matching to predictions
----------------------------------------------------------------------

Let t_raw be the timestamp parsed from an observation, and let Δ_ms be
the latest offset_ms for that observation's station with timestamp
<= t_raw (or 0.0 if no offset exists). Define the corrected timestamp:

  t_corr = t_raw - Δ_ms milliseconds

All chain construction and matching must be done using t_corr, not
t_raw.

For each eligible observation, after canonicalising sat_id and region_id
and determining the active profile (see below), you must find the
nearest prediction sample for the triple (satellite, region, profile)
in predictions.csv. Let t_pred be the prediction timestamp and let
|t_pred − t_corr| be the absolute time difference in seconds. If there
is no prediction for that triple, or the nearest one is more than
120 seconds away, the observation must be discarded.

----------------------------------------------------------------------
Active profile resolution and rare override sequences
----------------------------------------------------------------------

The control timeline defines which prediction profile is in effect.

  • Region-scoped CTRL events with scope=<REGION> affect only that
    canonical region.

  • GLOBAL CTRL events with scope=GLOBAL affect the entire satellite
    regardless of region, but are overridden by later region-scoped
    events for the same satellite and region.

For a given satellite S, region R, and time t_corr, the active profile
is determined by the latest applicable CTRL event with timestamp <= t_corr,
preferring region-scoped events over GLOBAL events when timestamps tie.

Rare override sequences are defined as follows:

  • Consider the merged, time-ordered stream of all CTRL events
    (GLOBAL and region-scoped) across the entire fleet.

  • A rare override sequence exists for (S, R, P) if there is an event
    for satellite S and canonical region R with opcode=EXPERIMENT and
    profile P, and within 1200 seconds afterwards there is a subsequent
    event for the same S, R, P whose opcode is either RESTORE or
    ROLLBACK.

Each such sequence defines a protected window [t_exp, t_end] for that
(S, R, P) triple. Any drift chain whose [chain_start, chain_end]
interval overlaps this window is considered to have a rare override in
effect.

----------------------------------------------------------------------
Divergence metric per matched observation
----------------------------------------------------------------------

For each matched observation and its nearest prediction sample, compute:

  delta_alt_km   = meas_alt_km  − pred_alt_km
  delta_dopp_hz  = meas_dopp_hz − pred_dopp_hz

Using constants ALT_SCALE_KM = 10.0 and DOPP_BASE_HZ = 50.0, define:

  alt_term   = (delta_alt_km / ALT_SCALE_KM)^2
  dopp_term  = |delta_dopp_hz| / max(DOPP_BASE_HZ, |pred_dopp_hz|)
  divergence = alt_term + 0.3 * dopp_term

An observation is considered "high divergence" if divergence ≥ 0.12.

Only high-divergence matches participate in chain construction.

The JSON counters must be:

  total_matched_observations           = number of observations that
                                         successfully matched a
                                         prediction (before the
                                         high-divergence filter).

  total_high_divergence_observations   = number of matches with
                                         divergence ≥ 0.12.

----------------------------------------------------------------------
Chain construction and statistics
----------------------------------------------------------------------

Consider only high-divergence matches. Group them by the triple
(satellite_id, region_id, profile_id) using canonical identifiers and
the resolved active profile at t_corr.

Within each group, sort matches by corrected timestamp and split into
maximal runs where the gap between consecutive corrected timestamps is
at most 400 seconds.

For each such run:

  • Let num_points be the number of observations in the run.
  • Let span_sec be (last_t_corr − first_t_corr) in seconds.
  • If num_points < 3, discard the run.
  • If span_sec < 600 seconds, discard the run.

For each surviving run (a candidate chain), compute:

  station_diversity   = number of distinct stations in the chain
  mean_divergence     = mean of divergence over the chain
  max_divergence      = maximum divergence in the chain
  region_weight       = region_weight from orbits.jsonl for the
                        (satellite, region) pair (default 1.0 if absent)
  profile_weight      = profile_weight from orbits.jsonl for the same
                        pair (default 1.0 if absent)

  time_curvature      = a signed measure of how the time gaps change
                        across the chain, defined as follows. Let
                        gaps be the list of differences in seconds
                        between consecutive corrected timestamps in
                        the chain, in ascending time order. If there
                        are at least two gaps, let first_gap be the
                        first element of gaps and last_gap be the last
                        element. Let denom = max(1.0,
                        |first_gap| + |last_gap|). Then

                            time_curvature = (last_gap - first_gap) / denom

                        If there are fewer than two gaps (which can
                        only occur for chains with num_points < 3,
                        already discarded), use time_curvature = 0.0.

These chains are the "candidate chains"; the JSON field
total_candidate_chains is their count.

----------------------------------------------------------------------
Violation classification, mitigation, rare overrides, and scoring
----------------------------------------------------------------------

A candidate chain is considered mitigated if there exists a RESTORE or
ROLLBACK CTRL event for the same satellite, canonical region, and
profile whose timestamp is in the interval (chain_end, chain_end + 900s].

A candidate chain is considered to have a rare override if its time
interval [chain_start, chain_end] overlaps any rare override window
[t_exp, t_end] as defined earlier for the same satellite, region, and
profile.

A candidate chain is a violation chain if and only if **all** of the
following hold:

  1) The chain is not mitigated.
  2) The chain does not have a rare override.
  3) mean_divergence ≥ 0.14.
  4) region_weight ≥ 1.0.
  5) station_diversity ≥ 1.

Only violation chains appear in the JSON violation_chains array.

The severity score for a chain is defined as:

  score = mean_divergence
          * num_points
          * (1.0 + region_weight)
          * (1.0 + profile_weight^2)
          * (1.0 + time_curvature^2 + span_sec / 3600.0)

The violation_chains array must be sorted in descending severity using
the following tie-breakers in order:

  1) Larger score wins.
  2) If scores tie, larger mean_divergence wins.
  3) If still tied, larger station_diversity wins.
  4) If still tied, earlier chain_start wins.
  5) If still tied, lexicographically smaller satellite_id wins.
  6) If still tied, lexicographically smaller region_id wins.
  7) If still tied, lexicographically smaller profile_id wins.

The primary_violation object must be null if there are no violation
chains. Otherwise, it must be exactly the first element of the sorted
violation_chains array, projected into the reduced schema shown earlier.

----------------------------------------------------------------------
Determinism and constraints
----------------------------------------------------------------------

• You must treat all files under /app/logs/ as immutable and read-only.
  The harness enforces this by checking fixed SHA-256 digests for each
  input file.

• You must not write anything outside /app/output/.

• You must not use randomness, network access, or any external data
  sources; the result must be a pure function of the static logs.

• All numeric values must be emitted as JSON numbers (not strings), and
  you must not perform any stochastic rounding.

• Always ensure both /app/output/orbital_drift_report.json and
  /app/output/summary.txt exist, even if there are zero violation
  chains.
