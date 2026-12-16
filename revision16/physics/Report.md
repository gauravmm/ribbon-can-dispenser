# Ribbon v16 · MuJoCo campaign

Model SHA-256 `b1e678dc08116074a12feaa8e655fbb554f29c3121c8d45215644267acddbe0e` · MuJoCo 4.1.0

The design uses two 6 mm pickup stops with one locating tab and one M2 screw each. The simulation models the assembled contact geometry as rigid. It cannot establish fastening strength, tab fit or printed friction. Final geometry review is pending.

## Acceptance

The target is at least 597 passes out of 600 new randomized trials and 359 out of 360 original trials, all nominal controls, no unsafe starts or escapes, and a peak height at or below 165 mm. Only previously recorded stress and timestep misses are allowed. The new sample uses 200 trials for each task. The old validation set checks repeatability. The panels include repeated inputs and should be scored separately.

| Panel | Load | Remove one | Remove two | Total excluding controls | Controls | Peak height | Gate |
|---|---:|---:|---:|---:|---:|---:|---|
| New validation · 720103 | 197/200 | 200/200 | 200/200 | 597/600 | 3/3 | 163.68 mm | Pass |
| Validation replay · 720102 | 197/200 | 200/200 | 200/200 | 597/600 | 3/3 | 163.68 mm | Pass |
| Original | 120/120 | 120/120 | 120/120 | 360/360 | 6/6 | 163.7 mm | Pass |
| Stress | 132/136 | 13/13 | 16/16 | 161/165 | 3/3 | 163.7 mm | Fail |
| Timestep pairs | 5/6 | 2/2 | 4/4 | 11/12 | — | 163.49 mm | Pass |

**Overall decision — hold for review.** The stress panel contains new failures on v16. Two new stress misses are A-145 (c25004a534ec3e5052ea) and A-168 (ef8394c2a778239a0509). Both timed out on v16 at both tested timesteps. On v15 they passed at 0.125 ms and timed out at 0.0625 ms. These are sensitive inputs. The tests alone cannot attribute the stalls to the physical stops.

22 historical failure replays reproduced their expected outcomes. They are separate from the 1,752 v16 panel runs.

## Misses and paired diagnostics

| Panel | Case | Key | v16 | v15 | X (mm) | Z (mm) | Gap (mm) |
|---|---|---|---|---|---:|---:|---:|
| New validation · 720103 | A-019 | 47bed23d7b65bde6bac2 | transfer_timeout | transfer_timeout | 84.49 | 133.4 | 189.396 |
| New validation · 720103 | A-118 | 2a21bb648432b4824147 | transfer_timeout | transfer_timeout | 94.31 | 132.96 | 128.711 |
| New validation · 720103 | A-189 | 7ae15991abd1902bf16a | transfer_timeout | transfer_timeout | 340.52 | 123.58 | 14.419 |
| Validation replay · 720102 | A-015 | b6e1fd5f9ddcadee023f | gap_timeout | gap_timeout | 92.44 | 132.99 | 234.14 |
| Validation replay · 720102 | A-041 | 12aeef29bcd0af136bec | transfer_timeout | transfer_timeout | 333.31 | 123.78 | 12.584 |
| Validation replay · 720102 | A-172 | 14c7d1fd7d2cc2f523df | gap_timeout | pass | 325.99 | 55.37 | 7.481 |
| Stress | A-145 | c25004a534ec3e5052ea | transfer_timeout | pass | 327.97 | 124.15 | 12.18 |
| Stress | A-145 | 0d994c1ea036e1d4591f | transfer_timeout | transfer_timeout | 290.76 | 125.47 | 18.09 |
| Stress | A-145 | b0db8fe4947c60b3d154 | transfer_timeout | transfer_timeout | 283.91 | 125.54 | 20.891 |
| Stress | A-168 | ef8394c2a778239a0509 | transfer_timeout | pass | 262.73 | 126.39 | 18.177 |
| Timestep pairs | A-056 | cbefa8c6eb1b04404516 | gap_timeout | gap_timeout | 281.92 | 125.66 | 55.827 |

For the new sample, only the three v16 misses were repeated on v15. All three also stalled on v15. They cannot estimate a v15 success rate. Coordinates refer to the reported can center.

- Original had 0 new misses and 0 recoveries versus v15.
- Validation replay · 720102 had 1 new misses and 1 recoveries versus v15.
- Stress had 2 new misses and 0 recoveries versus v15.
- Timestep pairs had 0 new misses and 0 recoveries versus v15.

## Rechecking changed outcomes

Repeating the same inputs at a finer timestep tests numerical sensitivity. The prescribed timestep controls the score. On the validation replay v16 recovered A-054 and lost A-172 at the original timestep. Both outcomes reversed at the finer timestep.

| Case | Input key at original timestep | Revision | Timestep (ms) | Outcome | Residual gap (mm) |
|---|---|---|---:|---|---:|
| A-054 | 197aa2a3f047a1cc5e34 | v15 | 0.125 | transfer_timeout | 50.8 |
| A-054 | 197aa2a3f047a1cc5e34 | v15 | 0.0625 | transfer_timeout | 18.663 |
| A-145 | c25004a534ec3e5052ea | v15 | 0.125 | pass | 1.086 |
| A-145 | c25004a534ec3e5052ea | v15 | 0.0625 | transfer_timeout | 31.793 |
| A-168 | ef8394c2a778239a0509 | v15 | 0.125 | pass | 0.035 |
| A-168 | ef8394c2a778239a0509 | v15 | 0.0625 | transfer_timeout | 23.378 |
| A-172 | 14c7d1fd7d2cc2f523df | v15 | 0.125 | pass | 0.132 |
| A-172 | 14c7d1fd7d2cc2f523df | v15 | 0.0625 | pass | 0.1 |
| A-054 | 197aa2a3f047a1cc5e34 | v16 | 0.125 | pass | 0.018 |
| A-054 | 197aa2a3f047a1cc5e34 | v16 | 0.0625 | transfer_timeout | 18.723 |
| A-145 | c25004a534ec3e5052ea | v16 | 0.125 | transfer_timeout | 12.18 |
| A-145 | c25004a534ec3e5052ea | v16 | 0.0625 | transfer_timeout | 36.703 |
| A-168 | ef8394c2a778239a0509 | v16 | 0.125 | transfer_timeout | 18.177 |
| A-168 | ef8394c2a778239a0509 | v16 | 0.0625 | transfer_timeout | 22.459 |
| A-172 | 14c7d1fd7d2cc2f523df | v16 | 0.125 | gap_timeout | 7.481 |
| A-172 | 14c7d1fd7d2cc2f523df | v16 | 0.0625 | pass | 0.118 |

The archive contains the inputs and outcomes, CAD snapshots, failure replay checks and scripts. Run the scripts with PYTHONPATH=sim from the repository root using the simulation environment. Use sim/accept.py with --revision 16 for the comparison panels. Run fresh.py with an output directory and a worker count for the independent sample.
