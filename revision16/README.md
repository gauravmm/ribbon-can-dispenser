# Ribbon v16 · Keyed pickup stops

The assembled rack is **420 mm deep and 152 mm wide**. The extra 2 mm at the front uses the entire previous installation allowance. Check for room at the closed fridge door. The 165 mm height envelope still applies. The [physics campaign](physics/Report.md) passed 597/600 fresh trials but found two new stress failures. Physical fit remains unverified.

Open [Joint.html](Joint.html) in a WebGL-capable browser to rotate the left joint and move the assembly slider. Orange shows the separately printed stop. The screw is illustrative. The CAD and hole gauges define the fit.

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

## Checks

The rebuild checks the assembled and print meshes, moves the stops along the insertion path and sweeps a centered can over 5,010 positions. Both tabs obstruct ±3° rotation in the nominal seated model. That check does not measure retention force or plastic strength. The screw checker verifies bearing material, hole sizes and through passages on both M2 and M4 joints.

The small-gap check searches within each connected body for opposing planar faces across less than 1 mm of air with at least 1 mm² overlap. It catches the old pickup slots and upper guide slits. It may miss tapered or curved gaps.

Run from the repository root with SolidCraft CLI and the simulation environment installed.

```sh
sim/.venv312/bin/python revision11/verify.py 16
sim/.venv312/bin/python revision16/screw_gauges.py --export revision16/gauges
sim/.venv312/bin/python revision16/close_faces.py --limit 1 --min-area 1 --fail revision16/print/*.stl
sim/.venv312/bin/python -m unittest revision16.test_screw_gauges revision16.test_close_faces
sim/.venv312/bin/python revision16/preview.py
```
