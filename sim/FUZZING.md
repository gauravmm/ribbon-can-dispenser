# Ribbon geometry search

## Acceptance fixed before tuning

Use the v9 closed-wall model in commit 8e13b2a as the reference. Retain the
418 mm depth, 165 mm ceiling, 13 stations, two halves and joint. All changes
start as simulation candidates. Check the generated CAD separately before
calling a result printable.

The target is at least 99.5% observed success on a new, unweighted set
of 600 randomized sequences (A/B/C, 200 each, first.json, seed 720101)
plus all three nominal controls separately. Use 0.125 ms integration, the
original 8 s deadline per action, 5 mm gap limit and 0.4 s settled queue.
Only pass counts. An escape, overheight, invalid simulation or impossible
start blocks acceptance. Also replay the 360 original randomized sequences
and six controls as a separate development regression gate at 99.5%.
Select one fixed candidate before opening the new set. If it fails, retire
the set to development and advance the validation seed by one for the next
candidate. Report every attempt. Equal scenario weights describe this test,
not users' actual loading frequency. Shared inputs within seed make trials
dependent. A point estimate is not a reliability guarantee.

## Discovery

Spend about ten minutes per campaign. Keep the original closed-wall v9
seeds 100325 and 100326 immutable. Always draw from them, never just from
the previous winners. Include new random inputs in all three profiles.
Retain earlier campaigns' failures by profile, phase and jam location.
Perturb can dimensions, insertion alignment, rack friction and assembly
errors within first.json bounds, plus local changes to lane clearance,
divider end and heel angle. Keep the packed stations and slopes consistent
with each geometry. Explore both small changes near failures and wider
changes that find the edge of the jam. Use failure-rate feedback to vary
mutation radius and revisit persistent modes. Target 40–50% failures in
the discovery corpus only. Keep all rows, including misses, and tag
invalid inputs separately. Do not estimate reliability from these runs.
Deduplicate by actual inputs, log parents and save replayable mutations.

## Iteration

Use two or three rounds of roughly three minutes each. Compare candidates
on matched inputs from the permanent bank, new modes, and the previous
round. Restore the candidate's design variables when replaying stresses.
Keep previously fixed failures as sentinels. Rank on real stalls, guard
against regression on other profiles and reject clearance violations.
Keep the timing and scoring code independent of geometry. Preserve raw
results and seeds, recheck critical cases at finer timesteps, and inspect
extreme skew and height. Continue with a new campaign when necessary.

## Campaign 1 amendments

The first broad sweep varied the half-gap as a search parameter. A second
sweep transplanted high-yaw cans into earlier loading slots and paired
offset and yaw signs. After the user selected entrance guidance, the
resumed broad search locked the nominal lane at 144 mm and retained the
original ±0.5 mm total width error. All fix candidates keep this lane.
The exploratory full-width sweep is not a manufacturing recommendation.
Do not clamp yaw, center the cans by software, or assume that a user
places them against a stop. Every insertion uses the original pose check.
The existing model covers release and rolling, not human hand motion.

Tuning tuples are half-gap, divider end x, heel degrees, depth of relief
on the receiving return rail, maximum entry guide inset on each side,
and guide top z (mm unless noted). The lead-in runs 12 mm to the joint.
The feed guide is part of the front print. Use the CAD slope for the
recessed rear web on all six-parameter candidates. Preserve the legacy
web approximation only for the three-parameter exploratory model.
The source of truth for interrupted campaigns is the saved JSONL corpus,
including the exact floating point inputs and lineage. Worker completion
order may change the next generation. A seed alone does not reconstruct it.

An optional seventh field specifies the height of the sloping entry bevel
instead of a vertical guide. The next two specify upper sidewall relief
above z = 104 and loading cheek projection. The first three screens used
the same upper rail positions throughout. The v11 result combined 0.45 mm
cheeks, 2.15 mm bevels rising 1.4 mm, 0.7 mm upper wall recesses, a 351 mm
divider end and 13° heel. All six baseline failures cleared. The full
regression caught eleven new failures (four loading, two full rack, five
double removal). Reject this design. No validation seed was used.

## Subsequent campaigns

Keep the original cases and failures, sample from prior searches by
failure location, and add every new regression failure. Mix one-variable
perturbations with broader simultaneous changes. Reserve fresh inputs.
Adapt the ratio of neighborhood to broad trials based on the observed
fraction of stalls. Always validate the exported CAD snapshot. Keep the
old JSONL datasets under studies/search for replay. A screen enriched
for prior failures is a diagnostic comparison only.

## Campaign 2

The 11 regression failures join the permanent bank. The previous fuzz
archive supplies parents stratified by outcome and failure location.
Broad mutations perturb multiple variables. Narrow mutations change one
active variable to check whether the stall survives. The small perturbations
are correlated and do not count as independent validation. Keep the
nominal lane width fixed and vary only the original manufacturing error.
Store the upper shelf recess separately from the rail width.

The optional last three geometry fields locate the start, apex and end
of the entry bevel along x. Model the solid rail under the bevel with
2 mm of backing inside the rail, avoiding a thin tetrahedron in the
contact solver. The backing is internal and does not change its exposed
faces. Check guide position and side clearance against exported STLs.
Use the same backed representation for all new candidate comparisons.
Screens 4–6 isolate the return, the entry and then the combination.
Freeze each matched panel on first use. Do not promote a design that
violates the height limit, even when a projection or solver artifact
seems plausible. Recheck the selected geometry at 0.0625 ms on the
same six numerical sensitivity witnesses used during diagnosis.

The second campaign found 296 stalls and three height violations in 654
trials. All three height violations remain in the archive. A duplicate
proposal loop interrupted generation after 654 trials. Proposal indexing
now advances on duplicates as well as accepted draws. The v12 CAD passed
120/120 loads and 120/120 double pickups but only 117/120 full-rack
removals. All six controls passed. Keep v12 as development data.

## Campaign 3

Inspect the contacts on the three failed sequences before changing the
design. B-002 (100325) pinched the last can at the crest, B-044 (100326)
stopped just beyond the crest, and B-030 (100325) caught a lower can
against both the pickup brace and adjacent base web. Keep the same 144 mm
lane and loading poses. A shallow ramp on each lip lifts the low end of
a misaligned can. Use the entry cheeks to guide lateral position. Reduce
the maximum bevel projection below 1.75 mm per side so a centered
140 mm can fits between the feet even at the narrowest modeled width.
The optional thirteenth field in mm recesses the pickup brace and adjoining
web only (x up to 128, z from 15 to 87.5). The rail positions stay fixed.

Use the v12 station coordinates for candidates sharing the same divider
and heel. This removes tiny trigonometric rounding differences that can
change individual contact outcomes. Earlier approximations carry
`exact=false` in the archive. Use the snapshot digest for all gates.
Screen full-rack removals first, then check loading and cross-scenario
regressions. The first component screen can overlap ongoing discovery
once the main jam families repeat. Freeze its input panel at that time.

## Reproduction

From the repository root, use the project's simulation environment and
set OPENBLAS_NUM_THREADS=1. For a clean checkout, restore archived inputs
under sim/runs/search with the following commands. Existing logs are
preserved. The CSV index is a summary. Use the compressed records for
the complete inputs and outcomes.

```sh
mkdir -p sim/runs/search
for file in studies/search/*.gz
do
    name=$(basename "$file" .gz)
    test -e "sim/runs/search/$name" || gzip -dc "$file" >"sim/runs/search/$name"
done
cd sim
.venv312/bin/python - <<'PY'
from search import OUT, rows, evaluate
trial = next(rows(OUT / "regress2.jsonl"))
print(trial["result"]["status"], evaluate(trial)["result"]["status"])
PY
```

Use refuzz.py N --seconds 600 with a new campaign number N after a failed
design. It loads revision(9+N) and the earlier corpora. Run probes.py
with a new screen number and a JSON list of candidate tuples. Save one
candidate as revisionR/geometry.json, then run revision11/verify.py R
from the repository root before validating. This rebuild replaces that
revision's CAD and snapshot. Keep archived revisions immutable. Run
validate.py N R from sim to enforce both gates, then sensitivity.py
--revision R for the numerical checks. Run search_report.py to archive
results. Campaigns can resume on the same inputs. Never change the
geometry under a running campaign or reuse the name of an earlier screen.

## Campaign 4

The first holdout is retired. Keep all seven failures in subsequent
screens. On the terminal frames, A-013 and C-042 straddled the joint.
A-061, A-168 and C-161 touched the bottom edge of the upper side recess,
with both ends of C-161 pressing against it above 7 N per side. A-055
and C-046 touched the closed side or end wall. B-076 touched the entry
bevel. Vary the divider, heel and receiving edge depth in the broad
search. Separate joint and wall experiments on the same cases before
combining them with entrance changes. Keep trial geometry aligned with
the CAD, and recheck the joint, wall and lip clearances on exported
parts. Geometry fields fourteen and fifteen set the local depth on
the closed return wall and the height at which the existing upper
wall recess begins at the rear. Keep both rails and the 144 mm lane fixed.

## Stop decision

v14 passed 360/360 original randomized cases, 597/600 fresh cases on
720102 and all nine nominal controls. Stop here. The 99.5% criterion
applies to the equally weighted fresh sample. Loading alone was 197/200.
The 9,043 archived trials include 3,109 unique discovery inputs with
1,335 stalls or height violations among 3,107 valid trials and two
invalid starts. Keep both fresh samples in the archive. Neither may
serve as unseen data in future comparisons. For any new revision start
with a new validation seed and reevaluate the physical assumptions after
prototype testing.
