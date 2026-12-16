# Closed-wall dispenser trials

**v14 met the 99.5% target on seed 720102.** It passed 597/600 fresh
randomized sequences plus all three nominal controls. Loading passed
197/200, single pickup 200/200 and double pickup 200/200. A-015 left a
gap near the entrance. A-041 and A-054 timed out during transfer.
Peak simulated height was 163.68 mm, leaving 1.32 mm below the ceiling.
Peak skew was 6.67°. The prescribed equal mix of scenarios determines
the overall score. Loading alone achieved 98.5%.

[CAD, assembly notes and print files](v14.zip) · [Trial index](trials.csv)

The result is an observed rate under the modeled conditions. Physical
clearance, printed friction, assembly offsets, actual can ends and hand
placement still need prototype testing. All 17 software tests passed.
SolidCraft reported closed bodies and no interference. The print meshes,
25 joint checks and 44 guide, wall and rail checks passed.

![Detail of v14 loading guide](../../revision14/detail.png)

## Original random samples

The same two sets of 60 trials per scenario test each revision. Loading
adds four cans to five. Single pickup starts with 13 cans, double pickup
with eight. Six nominal controls passed on every design and are excluded
from percentages.

| Revision | Load | Pick one | Pick two | Overall |
| --- | ---: | ---: | ---: | ---: |
| v9 closed | 116/120 | 120/120 | 118/120 | 354/360 (98.33%) |
| v11 | 116/120 | 118/120 | 115/120 | 349/360 (96.94%) |
| v12 | 120/120 | 117/120 | 120/120 | 357/360 (99.17%) |
| v13 | 119/120 | 120/120 | 120/120 | 359/360 (99.72%) |
| v14 | 120/120 | 120/120 | 120/120 | 360/360 (100%) |

The closed-wall reference is saved in commit 8e13b2a. The fixed bank is
development data and influenced design choices. Each revision must pass
at least 359 random sequences here before testing a fresh sample.

## Discovery and changes

| Campaign | Trials | Stalls | Above 165 mm | Invalid starts | Passed |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 1,221 | 575 | 0 | 2 | 644 |
| 2 | 654 | 296 | 3 | 0 | 355 |
| 3 | 696 | 279 | 0 | 0 | 417 |
| 4 | 538 | 182 | 0 | 0 | 356 |

The search found 1,335 failures among 3,107 valid trials (43.0%).
The two impossible starts remain in the log. This fraction measures
how well the search concentrated near jams. Many cases are closely
related. Do not pool these with the random trials.

- v11 cleared the six old failures but introduced eleven others. A steep
  return and a large entry bevel both affected later cans.
- v12 fixed loading on the original bank. A full queue exposed a pinch
  at the entrance and a separate catch on the lower pickup brace.
- v13 keeps the 144 mm lane, 0.5 mm entry cheeks and closed return.
  It reduces the loading bevel to 1.68 mm per side with a 0.95 mm rise.
  The guide begins 52 mm from the front, peaks at 100 mm and ends at
  121 mm. A 0.4 mm pocket clears the pickup brace and adjoining web.
  The 353 mm divider end and 11.5° heel are unchanged from v12.

All five brace and guide variants passed 60 matched full-rack cases each.
Of four loading variants, the lowest bevel did best (41/46). The final
screen compared it with a longer, higher bevel on 158 cases. The short
bevel passed 152 and the long one 149. Five short-bevel failures came
from variations on a single off-center, high-yaw release (A-145).
The remaining failure on original A-013, seed 100325, left a gap in
the queue after eight seconds. The 12 numerical checks passed 11 times.
One mutated A-056 stalled at 0.0625 ms but passed at 0.125 ms. Its peak
height stayed below 164 mm at both steps.

See the [search policy](../../sim/FUZZING.md) for inputs, stopping rules,
geometry parameters and replay. [The trial index](trials.csv) identifies
every result by set, seed and case. The compressed JSON lines store the
actual can and rack inputs, geometry and result for each trial.

## Fresh sample 720101

v13 passed 197/200 loading, 199/200 single pickups and 197/200 double
pickups (593/600, 98.83%). All three controls passed. The sample failed
the gate and became development data for v14. Peak height was 163.70 mm.
The highest skew reached 5.68° as C-161 wedged against both upper sills.

## v14 changes

The fourth search concentrated on transfer over the inclined joint
and off-center cans touching the rear sill. Its individual failure
fraction was 33.8%. Every case remains in the discovery dataset.

The joint lead-in alone passed 43/50 difficult sequences. A local
wall recess alone passed 44/50. With both changes, the strongest
combination passed 48/50. The next screen brought the bevel peak
forward to x = 94 mm, projecting 1.65 mm inward and rising 1.2 mm.
This version cleared 51/52 trials and then 166/168 in the final
comparison. Both misses were mutations of A-145. The 1.62 mm bevel
at x = 100 mm cleared 165/168. The final geometry passed the seven
known failures from seed 720101. Only selected cases from that sample
were replayed.

The closed side wall has a 0.9 mm internal recess at the return, and
the existing upper wall recess extends down to 96 mm at the rear. The
lower track has a 0.45 mm lead-in over 12 mm. Width between the nominal
lane walls remains 144 mm. These clearances are local. Neither track
moved sideways. The loading guides physically steer the rim and leave
the randomized release angles and offsets unchanged.

The largest original-bank skew was 6.61° on A-011 (100326). That can
recovered. The same mutated A-056 as in v13 still stalled at the finer
step, giving 11/12 sensitivity passes. Contact timing and side friction
remain important physical uncertainties.
