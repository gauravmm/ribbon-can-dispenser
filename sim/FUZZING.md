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
