# Ribbon v17 · Measured-can reliability replay

**Released for hardware testing with an explicit exception for A-145.**
The automated stress check still fails because one previously passing
case jammed. The release decision leaves the scoring rules unchanged
and the independent sample on seed 720105 sealed.

The [CAD snapshot](../../sim/ribbon17.json) binds these results to SolidCraft
SHA-256 `d277fa54601a607e6c35469a390158ce7d9aa3d17a4e992ed67433ae5b820264`.
The [trial table](Trials.csv) and [replay bundle](Results.zip) include
the diagnostic cases. The bundle also includes the configuration lock,
exact inputs, outcomes and a machine-readable verdict in `outcome.json`.

## How often did it work?

The mixed-length replay passed **599/600 (99.83%)** using the retired
seed 720104. Length varies independently for each can from 145.7 to
146.7 mm. The extra random draw changes subsequent inputs, so the two
720104 rows cannot be paired trial by trial. The other panels preserve
the archived inputs except for replacing 140 mm with 146.2 mm.

| Panel | Load | Remove one | Remove two | Total | Controls | Peak (mm) |
|---|---:|---:|---:|---:|---:|---:|
| Original bank | 120/120 | 120/120 | 120/120 | 360/360 | 6/6 | 163.70 |
| Stress | 133/136 | 13/13 | 16/16 | 162/165 | 3/3 | 163.70 |
| Timestep pairs | 5/6 | 2/2 | 4/4 | 11/12 | — | 163.49 |
| Replay 720102 | 200/200 | 200/200 | 200/200 | 600/600 | 3/3 | 163.68 |
| Replay 720103 | 198/200 | 200/200 | 200/200 | 598/600 | 3/3 | 163.68 |
| Replay 720104 | 197/200 | 200/200 | 200/200 | 597/600 | 3/3 | 163.70 |
| Mixed lengths 720104 | 199/200 | 200/200 | 200/200 | 599/600 | 3/3 | 163.68 |

The controls are separate from the scores. Do not pool the rows.
Several panels reuse cases. The target for the original and validation
banks is 99.5%, with every control passing, no escape or invalid trial
and a maximum height of 165 mm. Stress and timestep checks allow only
previously recorded exceptions with the same input and failure type.

## Why did the height result change?

The earlier model reported 165.06 mm during settling in B-116 and C-116.
The solver briefly reported 9.048 mm of overlap between can eight and the
divider tip. Replacing the overlapping contact primitives with one convex
profile removed the impulse without changing the printed geometry. Both
pickups passed at four timesteps. See the [divider contact replay](TipReplay.md).

## What to check on the printed rack

Start with five cans seated, add a sixth and wait for it to settle. Then
add the seventh. Watch whether it reaches the lower track within eight
seconds and whether the largest gap closes to 5 mm or less. Repeat with
different cans and record the shelf pitch and any drag at the bend.

All three A-145 variants stalled on the upper track. Case 636c2722 had
passed on v14 and left an 11.85 mm gap on v17. Cases 19a9541d and
3c94c09a repeated known transfer timeouts with gaps of 23.92 and 13.02 mm.
These related stress cases cannot estimate the frequency of jams in use.

| Panel | Trial | Key prefix | Outcome | x (mm) | z (mm) |
|---|---|---|---|---:|---:|
| Stress | A-145 | 19a9541d | transfer timeout | 277.86 | 125.78 |
| Stress | A-145 | 636c2722 | transfer timeout | 322.13 | 124.38 |
| Stress | A-145 | 3c94c09a | transfer timeout | 334.09 | 123.86 |
| Timestep pairs | A-056 | adcbb1fa | gap timeout | 268.54 | 126.19 |
| Replay 720103 | A-187 | 67a59b60 | setup timeout | 277.68 | 51.83 |
| Replay 720103 | A-074 | b8571b3c | transfer timeout | 268.18 | 126.1 |
| Replay 720104 | A-113 | 81312b91 | transfer timeout | 265.8 | 126.16 |
| Replay 720104 | A-061 | 1ddcd51a | gap timeout | 324.54 | 55.33 |
| Replay 720104 | A-076 | f826c8f2 | transfer timeout | 342.48 | 123.15 |
| Mixed lengths 720104 | A-113 | 74154ade | transfer timeout | 324.03 | 123.75 |

## Sensitivity to can size and timestep

Each stress variant was repeated with every can set to the same length.
The three 146.2 mm cases at 0.125 ms are the original stress
observations. The other 15 cases appear under `limits` in the archive.

| Timestep | 145.7 mm | 146.2 mm | 146.7 mm |
|---|---:|---:|---:|
| 0.125 ms | 1/3 | 0/3 | 0/3 |
| 0.0625 ms | 0/3 | 0/3 | 0/3 |

In a separate diagnostic at 0.0625 ms, the ten v16 misses and A-054
gave 1/11 passes on v16 with 140 mm cans and 3/11 on v17 with
146.2 mm cans. Both geometry and length changed. These targeted probes
describe numerical sensitivity and cannot estimate a real-world jam rate.

## Before printing

The 87 fit checks passed. The longest can has 0.9 mm total clearance at
the throat, falling to 0.4 mm if the lane prints 0.5 mm narrow. Check the
420 × 158.7 mm footprint with the door closed. The centered insertion
path cleared the shelf by 0.543 mm. The highest simulated can reached
163.70 mm, leaving 1.30 mm below the shelf. Printed friction,
hand clearance and real can behavior remain unverified.

See the [assembly and design notes](../README.md) and the
[testing policy](../../sim/FUZZING.md) for the replay procedure.
