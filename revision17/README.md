# Ribbon v17 · Lower loading guide

[Validation report](physics/Report.md) · [Trial table](physics/Trials.csv)

**Prototype.** The measured-can design cleared the original bank but failed
the stress check. Three loading trials stalled near the turn or on the
upper track. Two mixed-length trials reached **165.06 mm** while the
queue settled. The design exceeds the 165 mm limit and has not passed
independent validation.

The frame is 420 mm deep, 158.7 mm wide and 130 mm tall. The 165 mm shelf target
leaves insufficient margin. A centered 58 × 146.7 mm gauge had
only 0.543 mm overhead clearance on the fixed insertion path. Check hand
access and the closed door before printing.

The cans measure 146.2 ± 0.5 mm standing upright. They lie across the
150.7 mm lane, leaving 2 mm on each side of a centered 146.7 mm can.
The guide rises 0.65 mm and projects 1.55 mm per side at x = 94 mm.
This leaves 147.6 mm at the throat, or just 0.4 mm total clearance if
the lane prints 0.5 mm undersize. Check the inlet with your longest can.

Use all four v17 files in [print](print/). The
[joint viewer](../revision16/Joint.html) shows how the stop fits.

## Print four parts

Use the four STLs under `print/` in their saved orientations. Print one each of Front, Turnaround, StopLeft and StopRight. The stops sit on their flat inner ends with the tap holes vertical. A 45° slope supports the leading edge of each locating tab. Files under `gauges/` are inspection envelopes only.

## Assemble the stops

1. Check the Ø1.6 mm through pilot in each stop and tap it through for M2 × 0.4. Check the printed Ø2.2 mm clearance in each frame cheek.
2. Hold the stop upright with its rounded end up. Slide it in from the front about 3 mm above its final position. Lower the bottom tab into the floor pocket. Check that the foot rests flat and the outer face touches the wall. If it binds, inspect the tab and pocket before inserting the screw.
3. Insert one fully threaded M2 × 12 button-head screw from outside each cheek. Tighten gently by hand. The screw holds the stop against the wall and the rectangular tab resists rotation. No adhesive is required by the design.
4. Confirm both heads sit below the exterior, both screw tips stay inside their stops and the stops do not rock. Test retention and pickup with one can before filling the rack.

The 6 mm thick stops retain the original inside contact at x = 4 mm and the 25.5 mm crown height. Each tab measures 3 × 6 × 2 mm before the lead-in. Its 3.4 × 6.4 × 2.2 mm pocket gives 0.2 mm nominal clearance on each side and below.

The head recess is Ø4.5 × 1.8 mm. The [reference M2 × 12 drawing](https://www.aspenfasteners.com/content/2D_PDF/product64/ME125-204X12.PDF) specifies a head up to Ø3.8 × 1.3 mm. The nominal installed screw engages 9.8 mm of the stop and ends 2.2 mm short of the inner face. The [metric drill chart](https://staff.washington.edu/wcjh/_refdata/machining/metric_tap-clearance_drill_sizes.pdf) lists the tapping and clearance sizes.

## Assemble the frame

Use the two Ø2 × 12 mm alignment dowels in the upper Ø2.1 mm sockets. Start each about 6 mm into the front rail and bring the halves together. Tap the front block’s Ø3.3 mm through pilots for M4 × 0.7. From the turnaround, fit two fully threaded M4 × 30 button-head screws through the Ø4.5 mm clearance holes into the front block.

## Design experiments

The original guide experiments below used 140 mm cans and a 144 mm lane.
The measured-can build moves the rails, dowels, screws and stops outward
by 3.35 mm on each side. It keeps the selected guide profile and grades.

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
upper joint taper depth in millimeters. Fields 20 and 21 give the
nominal can length and its tolerance in millimeters. Guards compare the exported
guide, joint and wall surfaces against the requested profile.

```sh
make test
export OPENBLAS_NUM_THREADS=1
out=$(mktemp -d)
sim/.venv312/bin/python sim/fit17.py
sim/.venv312/bin/python sim/replay17.py "$out"
sim/.venv312/bin/python sim/report17.py "$out" --diagnostic
```

The strict campaign in `sim/campaign17.py` stops at the stress gate.
The replay command confirms that rejection and runs the known cases as
diagnostics. The 87 fit trials in `Fit.json` cover nine combinations of
can length and lane tolerance per task plus 60 mixed-length trials.

The campaign resumes only with identical geometry, simulator and inputs.
Use a different directory for a new design and reserve a new validation
seed. For the branch screens extract the panel and trial files in
physics/Search.zip into a clean sim/runs/search/ after restoring the
earlier corpora as described in [the search policy](../sim/FUZZING.md).
The three commands are sim/branches17.py with arguments 13, 14 and 15.
Keep the frozen panel files and move the matching round files aside in
the working copy to recompute rather than resume completed trials.
