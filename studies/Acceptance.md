# Geometry acceptance and seeded evals

A **test** checks the geometry or the integrity of the inputs without advancing simulated time. An **eval** advances a specific seeded physical sequence and checks what happened. A historical failure replay succeeds when it reproduces the original failure. It is excluded from the product success rate.

## What the CAD must pass

- Build from the recipe in a temporary directory and compare the command list, parameters and reference stations with the released model. Require two closed printable bodies, thirteen can references, no reported or unchecked interference and the 418 × 152 × 165 mm envelope.
- Check 25 joint and tool gauges. Inspect both webs, mesh edge incidence, bed contact, usable build volume, packing positions and the contents of the release ZIP. Match regenerated print triangles to the delivered meshes.
- Test the inner wall and lip positions at 44 samples with a 0.025 mm tolerance. Include the cheeks, tapered bevel, pickup brace recess, lower lead-in and return recess on both sides. Verify the entry throat still admits a centered 140 mm can at the narrowest modeled width.
- Slide a centered Ø58 × 140 mm gauge along a fixed path through the assembled mesh. Clip triangle edges to its axial span. Check the distance from each center to the projected edges including the cap intersections. Sample insertion, lowering, feed, turn, drop, heel, return, lift and exit at 5,010 positions, counting shared endpoints. Require continuous joins and a maximum modeled overlap of 0.05 mm for mesh tessellation. The measured maximum was 0.0121 mm at the heel. The front insertion path uses the entire 165 mm height. It does not establish finger clearance or prove clearance between samples.

## Final tweaks and DFM check

The v15 inspection covers both assembled parts. It checks the 30° joint with two stepped M4 gauges. The Ø4.5 mm clearance continues 2 mm into the front block on axis. A flat shoulder starts the Ø3.3 mm pilot, which extends 5 mm beyond the screw tip. Deliberately tilted shoulders and swapped bore sizes must fail.

The skin check samples 2,352 points at the rear. Another 739 comparisons check the lower span against the two rail slopes and the recessed underside. A [square step inspection](steps.html) records the existing shoulders below 1 mm. These findings are for review.

## v15 replay results

The regression check compares all recorded fields against v14 for 1,149 cases, including controls and repeated inputs across panels. The MuJoCo model represents the running rails and contact surfaces with simplified geometry. The screw fit, printed skin and recessed span are checked separately against the CAD meshes. Physical testing remains necessary.


| Panel | Passes | Decision |
|---|---:|---|
| Original randomized inputs | 360/360 | At least 359 required |
| Original controls | 6/6 | All required |
| Seed 720102 | 597/600 | At least 597 required |
| Validation controls | 3/3 | All required |
| Targeted panel | 166/168 | Includes three controls and two known A-145 mutations |
| Timestep pairs | 11/12 | One known A-056 miss at 0.0625 ms |
| Historical diagnostics | 22/22 | Expected failure type reproduced |

Each panel checks the exact inputs and CAD snapshot. The two randomized gates use the original 8 s, 5 mm and 0.4 s rules. Height above 165 mm, escape and invalid starting states block acceptance. The targeted and sensitivity panels allow only the specific recorded misses, keyed by the full input and timestep. A new miss needs investigation even if another case improves.

Seed 720102 was untouched when v14 first passed. Its replay checks repeatability. The same data cannot validate a future design independently. Shared inputs across scenarios and selection over multiple revisions limit how broadly to interpret the 99.5% result.

Download the v15 cases and outcomes as compressed JSON Lines files. The [original panel](../search/v15-original.jsonl.gz), [validation replay](../search/v15-validation.jsonl.gz), [stress panel](../search/v15-stress.jsonl.gz) and [timestep checks](../search/v15-sensitivity.jsonl.gz) each record the CAD hash and simulation inputs.

## Reproduce

Run `make test` for the geometry, archive and simulator tests, `make evals` for the seeded panels and historical failures, or `make acceptance` for both. The commands print the output folder. Resume an interrupted run with `make evals EVAL_DIR=/path/to/that/folder`. A fresh output directory starts new simulations.

[Search policy](policy.html) · [Full trial index](../search/trials.csv) · [Historical replay inputs](../lineage/witnesses.json)
