# Ribbon v17 · Lower loading guide

[Validation report](physics/Report.md) · [Trial table](physics/Trials.csv)

The entrance bevel peaks at 94 mm from the original front datum, as in
v16. The peak is 0.65 mm above the rail and projects 1.55 mm
per side, down from 1.20 and 1.65 mm. The guide still starts at 52 mm and
ends at 121 mm. Reducing the projection increases nominal clearance for a centered
140 mm can from 0.70 to 0.90 mm. At the modeled narrow tolerance, that
leaves 0.40 mm across both sides.

The 144 mm lane, 2.25° upper slope, 4.45° lower slope, 11.5° heel, joint,
dowels and removable stops are unchanged. The assembled size is 420 mm deep
and 152 mm wide. Check the closed door and shelf before printing. The
centered 58 × 140 mm gauge cleared the 165 mm shelf on insertion by only
0.543 mm. That margin assumes a straight, level approach.

Use all four files in [print](print/) and the [v16 assembly steps](../revision16/README.md#assemble-the-stops).
The [joint viewer](../revision16/Joint.html) shows the unchanged stop
interface. Use the v17 front mesh for the revised entrance.

## First attempt · move the crest forward

Seven exact v16 replays showed two cans resting on the loading guide, four
rubbing a sidewall ledge and one perched at the upper joint. The
[search archive](physics/Search.zip) contains the contact histories, frozen
panels, full input mutations, branch parameters and outcomes. Discovery
produced 210 stalls among 463 unique trials in 618 seconds, including the
last batch. There were 160 transfer timeouts, 49 gap timeouts and one
motion timeout. These deliberately correlated cases locate failure modes.

| Experiment | Result | Decision |
|---|---:|---|
| v16 on the 22 difficult inputs | 10/22 | Reference |
| Lower guide alone, 1.45 mm inset and 0.8 mm rise | 16/22 | Refine position and taper |
| Upper joint taper alone | 13/22 | Reduced dowel roof from 1.197 to 0.996 mm |
| Side ledge flush with the upper rail | 9/22 | New turnaround stalls |
| Lower guide and flush ledge, with or without joint taper | 9/22 each | Discard both combinations |
| Lower guide and 2.32° slope, crest at 94 mm | 21/22 | New A-023 timeout at half step |
| 2.32° slope, crest at 88 mm | 20/22 | Same new A-023 timeout |
| Original slope, 86 mm crest and 0.9 mm rise | 20/22 | Advance to full gates |

The second screen tested eight variants. The third compared three finalists
on another 30 inputs each, including the timestep gate and half-step
repeats of the ten v16 misses. The 86 mm design passed 22/30. Its eight
misses were the known sensitivity exception and seven half-step repeats.
The two new v16 stress failures cleared at the scoring step but still
stalled at half step. Test high friction, sideways drift and an assembly
step on the physical rack. A 2.40° slope separately failed the insertion
sweep by 0.288 mm. The 2.32° alternative left only 0.155 mm.

The first candidate passed all 360 original randomized trials, 164/165
stress cases and the timestep gate. It missed the 720102 replay threshold
by one trial at 596/600. A-101 and A-115 stopped near the earlier guide,
A-071 stalled near the turn and A-172 stopped by the lower joint. The
[frozen candidate](physics/AttemptA.zip) includes its CAD, runs and gate log.
The independent sample stayed sealed.

## Second attempt · reduce the rise

The [second search](physics/SearchB.zip) added the four replay misses to
the previous corpus. It found 150 stalls in 374 trials over 614 seconds.
The first screen evaluated twelve entrance profiles against fourteen
inputs each. A-172 stalled with all twelve. A second screen compared twenty
profiles on the other three misses, the two v16 stress regressions and
the A-023 half-step witness that rejected both steeper grades. The third
screen added 36 cases per finalist, including all three nominal actions,
finer timesteps and new discoveries. Full input identity prevented
counting an A-189 mutation twice after resetting its geometry.

| Crest, rise and projection per side | Six distinguishing cases | Additional 36 | Total |
|---|---:|---:|---:|
| 94, 0.65, 1.55 mm | 6/6 | 25/36 | 31/42 |
| 90, 0.70, 1.60 mm | 5/6 | 24/36 | 29/42 |
| 94, 0.75, 1.60 mm | 5/6 | 26/36 | 31/42 |

The lower of the two tied guides retained 0.1 mm more clearance across the
lane and cleared A-071 on the scoring step. These screens measure behavior
on selected difficult cases. Use the independent sample to estimate
performance across the modeled distribution.

## Reproduce

Run from the repository root with the [project environment](../README.md#reproduce-the-checks).
The v17 build reuses the v16 keyed stop generator. Fields 17–19 of
geometry.json specify upper grade in degrees, the flush ledge switch and
upper joint taper depth in millimeters. Guards compare the exported
guide, joint and wall surfaces against the requested profile.

```sh
make test
export OPENBLAS_NUM_THREADS=1
out=$(mktemp -d)
sim/.venv312/bin/python sim/campaign17.py "$out"
sim/.venv312/bin/python sim/report17.py "$out"
```

The campaign resumes only with identical geometry, simulator and inputs.
Use a different directory for a new design and reserve a new validation
seed. For the branch screens extract the panel and trial files in
physics/Search.zip into a clean sim/runs/search/ after restoring the
earlier corpora as described in [the search policy](../sim/FUZZING.md).
The three commands are sim/branches17.py with arguments 13, 14 and 15.
Keep the frozen panel files and move the matching round files aside in
the working copy to recompute rather than resume completed trials.
