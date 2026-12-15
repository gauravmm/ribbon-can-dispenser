# Ribbon dispenser • MuJoCo trials

Open [Highlights](Highlights.html) locally. It starts at the end of a repeatable stall. Press Play to restart, drag the timeline, or choose a different case. The circles are projections of simulated poses, so small overlaps in this view can reflect tilt. The orange can is next for pickup. Angle labels show signed sideways skew. All reports work offline.

## Main observations

502 trials cover the current 13-can assembly, matched sensitivity experiments and timestep checks. They share seeds and nominal cases. Pooling these trials into a failure probability would be misleading.

**The most repeatable stall is at the return.** In cycle-002 the first six cans dispense. Can 7 stops at x 374.6, z 50.9 mm. Can 8 rests against the stop near x 392.6, z 105.6 mm, supported from below by can 7. Can 9 remains on the upper rail at x 335.8 mm. These positions agree within 0.1 mm at 0.5, 0.25 and 0.125 ms. The case includes 0.71° rearward shelf tilt, a 0.28 mm raised return, and a sliding coefficient of 0.319. A virtual 111 mm stop still stalled with this input at 0.25 ms. In a separate case, sweep/can_only-001, can 12 climbed over the 86 mm stop. Its centre crossed x 418 mm at 14.76 s. Treat this as a hazard to test in a tray. This single event has no established frequency.

**Check the seam in both directions.** In cycle-005, 014 and 018, the return was about 0.3 mm lower than the front. That creates an uphill step for the returning lower row. All three stopped at x 312.7–314.8 mm at both 0.5 and 0.25 ms. In paired 0.25 ms trials levelling the seam moved all three stalls to the turn. Levelling and raising the stop to 111 mm let 005 and 014 finish. 018 still stalled.

### Completed trials out of 24 randomized inputs per row

The table excludes each profile's 000 nominal trial. The two columns replay the same draws.

| Test | 0.5 ms | 0.25 ms |
|---|---:|---:|
| One can | 22 | 22 |
| Five loaded sequentially | 23 | 19 |
| Thirteen already packed | 21 | 13 |
| Thirteen loaded sequentially | 12 | 8 |
| Thirteen, only diameter, length and mass varied | 21 | 3 |

For the 0.25 ms full sequential test, the other 16 outcomes were 6 turn timeouts, 7 lower timeouts and 3 blocked loading attempts. The nominal full cycle completed at 0.5 and 0.25 ms. At 0.125 ms nominal loading stopped at 11 cans. Only 1 of the first 8 randomized full cycles completed at that step. **The counts have not converged.** Coupled contacts, impact timing and can-end geometry matter. Use recurring positions and matched replays to select physical tests.

### Matched virtual changes at 0.25 ms

| Condition | 86 mm stop | 96 mm stop | 111 mm stop |
|---|---:|---:|---:|
| Full variation | 8/24 | 5/24 | 11/24 |
| Can dimensions and mass only | 3/24 | 0/24 | 23/24 |
| Full variation with step and twist removed | 9/24 | — | 12/24 |

Changing only the stop can move the point where a can wedges. A taller removable guard is worth testing, but the evidence does not establish a final height. The virtual guard extends the vertical contact wall without redesigning the surrounding crown. In a separate 0.5 ms screen, reducing the full-diameter barrel length by 4 mm at each end gave 10/24 completions with one overheight event. Moving the loading point 10 mm forward gave 12/24. Neither change established a reliable improvement.

**Next physical test.** Use the short return plus a temporary tray and a levelled splice. Measure a real can's full-diameter span and rim. Film a single roll, then load until the lower lane fills and remove six cans in sequence. Watch for the upper can to perch on the rear stop. Compare the stock part with a temporary 111 mm guard. Check both seam steps with a straightedge and shims. Measure the minimum slope for steady rolling and travel time over a known distance, dry and damp. Use those observations to calibrate rolling resistance and effective inertia before optimizing the CAD.

## Run and replay

From this directory on Linux or WSL with Python 3.12 and uv, use the following commands. The workspace already has the environment in .venv312.

```sh
uv venv --python 3.12 .venv312
uv pip install --python .venv312/bin/python -r requirements.txt
source .venv312/bin/activate
python -m unittest -v
python run.py --profiles single cycle --samples 4 --jobs 4 --out runs/demo
python run.py --replay runs/check/cycle-002/case.json --dt .00025 --out runs/replay
```

Open the new report.html. Use a new output directory for every run. Replay reads a fully resolved input and executes MuJoCo again. The MJCF model.xml contains the rack and parked cans. The Python runner supplies loading and removal events. Opening the XML alone will not perform the test.

* [Sweep](runs/sweep/report.html) has 200 trials at 0.5 ms. [Check](runs/check/report.html) has 125 trials at 0.25 ms.
* [Stops](runs/stops/report.html) has 100 virtual guard trials. [Flush](runs/flush/report.html) has 50 with the seam levelled.
* [Small step](runs/small_step/report.html) has 27 trials at 0.125 ms.
* Run `bash reproduce.sh runs/repeat` to repeat all five sets. To regenerate an existing report use `python report.py runs/check`. Run `python highlights.py` to rebuild the selected comparison from the original run folders.
* Each run includes results.csv, config.json, versions.json and one directory per case with the exact case.json, model.xml, result.json, events and 30 ms trace. Trace records time in seconds and rows of zero-based can ID, XYZ in metres and quaternion wxyz. The UI displays one-based can numbers. Solver state and contacts are recalculated during replay. Cross-platform floating point differences can change marginal contacts.
* For a new SolidCraft revision with the same feature topology use `python snapshot.py ../Dispenser.sc > next.json`, then `python run.py --cad next.json --config cases.json --profiles cycle --out runs/next`. Verify can order and feed geometry. The snapshot reads evaluated parameters and can centres. New profile shapes and any changes to track topology require updating model.py and the schematic in viewer.html. This is an analytic contact model of Ribbon. It does not import arbitrary solids.

## Variation plan

Edit cases.json. A profile runs once at nominal values and then once per random sample. Inputs are independent uniform stress ranges. Only the 57.6 mm nominal and 57.8 mm maximum diameter were measured here. Other limits are assumptions for exploration.

| Input | Range or control | Scope |
|---|---|---|
| diameter, length, mass_g | 57.4–57.8 mm, 139.5–140.5 mm, 334–348 g | Per can |
| offset, yaw_deg | ±0.8 mm lateral, ±0.6° | Per can, yaw only during loading |
| push_m_s, drop | 0–0.12 m/s, 0.1–1 mm | Per sequential placement |
| end_inset | 0 or 4 mm, rim radius 88% of barrel | Can profile sensitivity |
| pitch_deg, roll_deg | ±0.75°, ±0.5° | Positive raises rear or positive Y side |
| step, twist | ±0.35 mm, ±0.12 mm | Rear rail height offset is step ± twist |
| width_delta | ±0.5 mm | Change in full inside width |
| friction, rolling_mm | 0.12–0.40, 0.04–0.50 mm | Shared sliding coefficient and MuJoCo rolling resistance length |
| inertia_factor | 0.32–0.65 | Axial inertia divided by mass times radius squared |
| entry_delta, stop_delta | Added mm | Virtual loading position and rear guard adjustments |

Add profiles with a mode of load or packed and a count. Use set for fixed overrides and vary to restrict randomized keys. Supply pair with a shared profile name for matched draws. Use --seed to change the sequence. Keep the range keys stable for paired comparisons. Packed starts with CAD X positions in lower-first order, heights adjusted to each diameter. It omits push, drop and yaw variation. Change load_interval_s to vary handling cadence. A new placement waits for a collision-free pose. The default minimum interval is 0.85 s. After the target count loads, the oldest can must be within x 42 mm and z 43 mm of the origin with longitudinal speed below 40 mm/s for 0.4 s before removal. It is removed instantly. No hand or extraction trajectory is simulated.

## Interpretation and limits

A pass requires all requested cans to be served in order. Entry_blocked means the next insertion could not be made within the wait window. A timeout labels the location of the next can after eight seconds without a pickup. It can indicate slow motion or a stall. Last_motion_mm is the maximum remaining centre displacement over roughly the last second. Gap_x locates the downstream gap's upstream can by Euclidean distance, a diagnostic heuristic. Escape checks centre bounds. Overheight checks the tilted cylindrical envelope against 165 mm. No shelf or lid pushes a can back. Metrics use 10 ms sampling, so peak penetration and height can miss short excursions.

The rack is fixed. The collision model includes both rail pairs, the lip, segmented heel, rear stop, rounded nose proxy, braces and side bands. It simplifies outer corners, lips, nose and stop taper. The semicircles use 16 convex slices each. Screw details and noncontact ties are omitted. Six-degree-of-freedom cylinders contact the rack. A separate capsule per can models barrel contact with other cans only, avoiding unreliable cylinder end contacts in close packing. Do not use this proxy for large rotation or end-on collisions. Contact compliance permits small numerical overlaps. Sampled excursions reached about 1.13 mm, larger than the static clearance margin. These trials cannot certify fit or reliability.

Future measured inputs worth adding include end chime and neck profiles, dent depth and ovality, side-specific wet friction, track warping and upper-rail deflection. Liquid slosh, PLA creep, actual moisture films and refrigerator shocks are outside this rigid-body model. The inertia range only approximates liquid coupling.

## Native replay and video

The stored 502 original trials were reproduced and compared against the original trace, event log, MJCF and result before adding history.npz. Each new trial stores native mjSTATE_INTEGRATION snapshots at the runner's 10 ms sampling interval plus queue events and final state. These include velocities, warm starts, time and positions. Active membership is separate. Simultaneous changes retain the last pose. Use the matching XML and MuJoCo 4.1.0. The controller timers are external, so these records support viewing rather than resuming the queue controller at an arbitrary point.

From sim with the environment active, export existing states using FFmpeg and a working MuJoCo graphics backend.

```sh
MUJOCO_GL=egl python playback.py runs/check/cycle-002 jam.mp4 --focus 7 8 --start 14
bash films.sh /tmp/ribbon-films
```

This loads recorded frames into [Studio history](https://mujoco.readthedocs.io/en/latest/studio/) in bounded windows. It uses [MuJoCo's state API](https://mujoco.readthedocs.io/en/stable/programming/simulation.html) and forward kinematics with no time integration. The renderer hides the side walls. Labels count from one. By contrast run.py --replay and backfill.py integrate the physics again.

The supplemental runs/bounds directory has 78 tests with the assumptions in plausibility.json. Treat them as sensitivity cases. A water-like 325 ml fill weighs about 325 g. Adding an illustrative 12 g shell and up to 10 g extra fluid mass suggests 337–347 g. [F&N](https://www.fnnfoods.com/business-support/) reports gross carton weights, which include packaging. No measured single-can mass is available. The liquid may rotate only partly with the shell. A thin 12 g shell alone gives an axial factor near 0.035. Approximating the remainder as a rigid filled cylinder gives about 0.52. The two limits motivate testing 0.04–0.51. The true effective factor can vary during a roll. The original upper bound 0.65 is an aggressive stress case. The contact coefficients are estimates. All 78 tests retain a nominal 140 mm length. Only the study inputs change.

## Focused turnaround study 01

The 183 primary cases and 33 matched checks use the same sampled rack and matching can IDs across profiles, with length fixed at 140 mm. Execute the following in sim to reproduce into fresh folders.

```sh
python run.py --config first.json --out runs/repeat1 --samples 60 --jobs 12
python run.py --config first.json --dt .0000625 --out runs/recheck1 --samples 10 --jobs 10
python analyse.py runs/repeat1 runs/recheck1
```

The primary timestep is 0.125 ms. A places cans 6 through 9 individually after five settle. B removes one from thirteen. C removes two from eight, waiting for can 8 to join the bottom row before pickup two. Each action must close the queue within eight seconds. For 0.4 s, the leading centre must be below x 42 mm and z 43 mm, all centre speeds below 40 mm/s, up to seven lower centres below z 65 mm in order, remaining centres above and in upper queue order, and adjacent gaps no more than 5 mm by centre distance less radii. The four-second pickup target uses the start of a confirmed 0.4 s hold, independent of the full queue check. A timeout stops all further actions. Analysis includes final contacts above 0.01 N. Diagnostic maxima are sampled every 10 ms including setup.

See runs/first/report.html, runs/first_verify/report.html and the corresponding audit.csv files. For the existing folders, bash first_films.sh regenerates the numbered clips from stored states. Profile A passed 56/60, B 22/60 and C 34/60. The nominal cases are separate. Fine verification changed four A outcomes including the nominal and no B or C outcomes.

## Replay standard

Export at **50 fps** from the 100 Hz recorded state history. The default command creates three MP4s with identical frame times. Side shows the rail profile with webs hidden, oblique shows depth and top shows skew. Use `--view side`, `--view oblique` or `--view top` for one view. Labels use one-based IDs. Simulation timestep, recording interval and encoded video rate are independent. Keep archived 25 fps replays at their original speed.

## Combined revision • Study 02

Use the same first.json sample definitions. Run one set with `python run.py --config first.json --cad ribbon2.json --out runs/new-combined --samples 60 --jobs 12`. The completed set lives in runs/combined. Run `python -c 'from analyse import Path, summarize; summarize(Path("runs/combined"))'` to refresh its audit from saved poses. Use `bash combined_films.sh` for all 21 clips. The committed source commands are in ../revision2/Dispenser.json. The original CAD in the project root remains the reference for ../revision2/build.py.

Relative to the original CAD the stop reaches 118 mm, the divider ends at x 350 mm, the rear brace has 0.9 mm inward relief, each side has two 5 mm locating keys and the lip rises 21.5 mm. The new collision approximation explicitly rounds the guide, lip contact and divider tip. The rigid simulation limits residual step per side to ±0.15 mm, representing the key fit. It does not model the key flexing or interference during assembly. The setup height uses that same bound. During development the initial height used an unclipped step and B-009 and C-009 failed to initialise. The 68 affected packed cases were regenerated with corrected placement and the same inputs. Only one result per input is counted.

The 60 random cases per profile gave 60 loading successes, 30 full-rack successes and 60 two-pickup successes. The nominal controls passed A and C only. All 29 full-rack transfer timeouts ended with can 8 in contact with cans 7 and 9 and the rear guide. B-022 had a motion timeout. The timestep was 0.125 ms throughout. Use the native histories to review sensitivity before interpreting any individual stall. The contact approximation changed along with the CAD, so differences cannot be attributed to any one modification.

## Study 03 · Flat and radiused pickup

Run `python -m unittest discover -s sim -v` at the repository root with the simulation environment active and solidcraft-cli on PATH. The standard suite builds both histories in temporary directories, compares v6 body properties to the v5 checkpoint, checks v7 for the unchanged rear module, checks the two Ø8 driver paths, screw and dowel gauges, window clearance, bodies, print meshes, bed contact, H2C envelope, web sections and the centered path. It also checks the matched cases and collision geometry.

Run from sim in a fresh checkout with the locked dependencies. The paired study requires the tracked snapshots. Refresh these with snapshot.py after regenerating the corresponding SolidCraft documents. Use an empty runs directory for the following commands.

```sh
bash paired.sh
python analyse.py runs/v6 runs/v7
python refine.py
python report.py runs/v7fine
bash paired_films.sh
```

To continue a broken primary run with unchanged code and inputs, use e.g. `python resume.py 7 12` then `python report.py runs/v7`. Each profile uses one nominal control and 60 matched inputs from first.json. Runs use 0.125 ms steps in 3D with instantaneous pickup, a rigid shell, pair contact capsules and simplified rack contact. For the inclined joint the rail transitions occur at their separate surface crossings. A starting can straddling the seam is placed above the higher step. The alignment pin clearance is not treated as a deterministic bound on printed track error. Step and twist are the original sampled stress inputs. Guides, bevels, recessed webs and joint errors are approximate. Hardware and flex are omitted. The rounded seat uses 24 tangent facets on each end by default. refine.py doubles that resolution for all B trials. Both designs have the same retention height. There is no simulation of fingers or lift force.

For SolidCraft use revision6/build.py from each output directory, with --round for revision7. Both versions build independently of older design histories. The matching checks use the checkpoint under checkpoints/v5.

## Study 04 · Turnaround iterations

Run from sim with the environment active in a fresh checkout. The version-specific CAD histories and evaluated snapshots are tracked. For regeneration, run python3 build.py in each revision directory and save the resulting Dispenser.json through solidcraft-cli. Refresh the associated snapshot from the new document before running. Revision 8 contains the shared source for all three. Test using make test in the repository root.

```sh
for v in 8 9 10; do
  bash turn_trials.sh "$v"
  bash turn_trials.sh "$v" fresh
  python analyse.py "runs/v$v" "runs/v${v}fresh"
done
python web_audit.py
bash turn_films.sh
```

Use resume.py with e.g. 10fresh and a worker count to finish interrupted runs and then report.py to generate the viewer. Use studies/turn_report.py after exporting CAD documents, GLBs, print meshes and PNGs for all three versions. It verifies that all matching inputs except CAD agree and checks the duration and FPS of each selected video. All six runs use the same first.json definitions with seeds 100325 and 100326. Treat the second draw as a common validation set. Both draws include the same nominal control per profile. The trial IDs repeat across seeds. The UI uses numbered cans starting at 1, and diagnostic file indices start at 0.

V8 changes both slopes and the side profile. V9 adds a second inclined segment along the lower supporting lips and moves the rear can reference onto it. V10 adds a guide, moves the divider end and upper reference positions back by 3 mm and corrects the simplified centre web slope. For reproducibility v9 retains the approximation of a linear web between its seam and raised end. No baseWeb1 contacts were observed at the 179016 recorded v9 states. Models approximate the guard, front and rear bands, windows and fillets. All use 3D cylinders and auxiliary can-to-can collision capsules. The paired comparison evaluates designs as a whole. Inputs and performance criteria are unchanged.
