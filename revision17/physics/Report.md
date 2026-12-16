# Ribbon v17 · Loading guide validation

The printed entrance guide now rises 0.65 mm above the upper rail and
projects 1.55 mm on each side. The crest remains at 94 mm. This version
retains the 144 mm lane and the keyed stops from v16.

## Acceptance

The [CAD snapshot](../../sim/ribbon17.json) binds the model to SolidCraft
SHA-256 `c1d4b8e8d9ea2b64bbcf3bda4d4cec72cebcba78397be66ced692ba44f210a80`.
The [replay bundle](Results.zip) contains full inputs, outcomes and the
locked configuration. The [trial table](Trials.csv) separates panels and
timesteps. Some inputs recur across panels. Score each panel separately.

| Panel | v16 | v17 | v17 controls | v17 peak |
|---|---:|---:|---:|---:|
| Independent 720104 | — | 599/600 | 3/3 | 163.70 mm |
| Original bank | 360/360 | 360/360 | 6/6 | 163.70 mm |
| Replay 720102 | 597/600 | 598/600 | 3/3 | 163.68 mm |
| Replay 720103 | 597/600 | 600/600 | 3/3 | 163.68 mm |
| Stress | 161/165 | 163/165 | 3/3 | 163.70 mm |
| Timestep pairs | 11/12 | 11/12 | — | 163.49 mm |

The independent sample passed 199/200 loads, 200/200 single pickups and
200/200 double pickups (99.83% overall). A-113 timed out on the upper
feed with the reported can at x = 261.26 mm, z = 126.34 mm. All nominal
controls passed. No trajectory exceeded the height limit.

## What changed

Both new v16 stress failures (A-145 variant c25004a534ec3e5052ea and
A-168 ef8394c2a778239a0509) cleared at 0.125 ms. Two older A-145 mutations
still timed out. The timestep gate retained only the known A-056 gap
timeout. On 720102, A-015 and A-041 recovered, A-172 still stalled at the
lower joint and A-054 timed out after passing v16. On 720103 the revised
guide cleared all three v16 misses, A-019, A-118 and A-189.

A separate diagnostic repeated all ten v16 misses at 0.0625 ms. A-172
passed on both models, A-015 and A-118 only on v17. The other seven
stalled on both. The extra A-054 replay also stalled on both. These
paired probes target known failures. The difference between the two
timesteps means physical performance needs checking, especially under
high rolling resistance or with a misaligned joint.

## Scope

The independent sample weights loading, single removal and double removal
equally. Some scenarios share rack draws. The target is an observed
597/600 plus every nominal control, with no escape, invalid trial or
height above 165 mm. Printed friction, retention strength and user loading
behavior remain unverified. Check the 420 mm installed depth at the
closed door and the 0.543 mm centered insertion clearance at the shelf.

The [design notes](../README.md) explain the rejected first attempt and
the matched screens. The [protocol](../../sim/FUZZING.md) records the
stopping rules. Retire 720104 from independent use for future revisions.
