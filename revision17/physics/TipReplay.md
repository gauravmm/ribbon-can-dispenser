# Divider tip contact replay

The v17 print files are unchanged. The campaign at commit `c689522` used
two cylinders and a box for each divider tip. During settling, a contact
between can eight and a rounded tip jumped from about 0.001 mm to 9.048 mm
of reported overlap in one 0.125 ms solver step. Both pickup scenarios
shared the first eight cans. Both ended before the first removal.

The revised contact model uses one convex extrusion per rail, with the
same width, rounded ends and flat land. The profile test checks the
support distance against the two radii in 2,049 directions on both end
faces to within 0.001 mm. Earlier designs retain their original models.

## Reproduce

From the repository root, run the following commands with the simulation
environment installed.

```sh
OPENBLAS_NUM_THREADS=1 sim/.venv312/bin/python sim/tip17.py
PYTHONPATH=sim sim/.venv312/bin/python -m unittest sim.test_tip17
```

The replay reconstructs B-116 and C-116 from retired seed 720104 and
checks both against the original input hashes. It runs the original
contact geometry at 0.125 ms and the revised model at 0.125, 0.0625,
0.03125 and 0.015625 ms. The shelf limit remains 165 mm throughout.

[Results](TipReplay.json) report the normal force summed across can
eight's shell contacts and the corresponding single-step impulse,
penetration and can height during the first 150 ms or until failure.
These measurements include every physics step. The separate rack peak
uses the ordinary 10 ms scoring interval over the whole trial.

The original impulse reached 0.234 N·s. The corrected runs stayed below
0.0045 N·s. Can eight stayed below 152.15 mm during settling. Both pickup
sequences completed at every tested timestep. The highest sampled rack
height was 163.20 mm in these corrected runs.

The original campaign remains archived. Use commit `c689522` to reproduce
that complete campaign. These targeted replays do not establish a new
reliability rate. The three known A-145 stress variants and mixed-length
A-113 still timed out in separate standard-step checks.
