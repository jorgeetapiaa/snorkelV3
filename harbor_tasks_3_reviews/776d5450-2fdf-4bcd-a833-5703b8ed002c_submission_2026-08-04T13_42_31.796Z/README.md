# clear-or-flag-each-haul-rope

## Difficulty rationale

The band ran after one hardening round, which closed a leak that let the calibration
signal be read off without the reference fit and tightened the flag budget so blanket
strategies could no longer hide inside it. On the measured band, claude-opus-4-8 passed
3 of 5 real trials, a 60 percent pass rate. The gpt-5.5 leg could not be run because the
Snorkel credentials were exhausted, so the recorded accuracy is the single available
model's mean, 60 percent, which lands in the core tier. The record is marked
provisional for that reason; the platform will recompute with both models, and one
model's reading should not be taken as the final word.

The two failed trials show which axes actually bite. Nothing in the container scores a
candidate ruling, so a model that mis-scales the parse or fits the head's droop loosely
gets no warning before grading. The recurring failure is the margin call: a
point-estimate correction is right on average, but a handful of graded segments carry
real damage in attenuated regimes where the corrected reading still sits near the line,
and clearing one of them fails the whole run. Hedging the other way runs into the
breakout budget. The passing trials did the reference fit and then added caution
deliberately rather than by feel.

## Solution explanation

The reference script installs a small Go program into /app/ropegate and builds it with
the same fixed command the verifier uses. The program walks each trace file as the
format note lays it out, scaling every sample by that file's own channel gains and
skipping the injected calibration pulses, which would otherwise inflate the damage
statistics. It then pairs the twelve historical traces with their breakout lab reports
and fits how far the head's reading sags as scan speed and lift-off rise. Because the
corrected readings still scatter, it measures that scatter on the same twelve pairs and
shades each graded estimate toward caution by the smallest amount that would still have
caught every verified breakout. A segment is flagged when its shaded wire-count or
area-loss estimate reaches the regulator's limit, and the rulings go out as a two
column TSV. Nothing is keyed to segment names or roster size.

## Verification approach

The tests look only at the declared artifacts, /app/dispositions.tsv and the
/app/ropegate source. They check the ruling file is well formed with one verdict per
rostered segment, that every segment whose sealed breakout record meets a discard limit
is flagged, and that the flag total stays inside the published budget. The source is
then rebuilt with the fixed command, network off, and the fresh binary is run on a
holdout roster that exists only in the verifier image, under that roster's own budget
and the same two gates. A stored ruling from a plain raw-amplitude cut is asserted to
fail, which proves the corridor is real. No test inspects method, intermediate values,
or code structure, so a different correct approach, say a rank-based correction or a
Bayesian read of the reference pairs, passes as long as its rulings satisfy the floor
and the budget on both rosters.
