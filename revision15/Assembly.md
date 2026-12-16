# Ribbon v15 · Final tweaks and DFM check

Use the print/ meshes for slicing. Keep the two pieces from the same version. The v14 track positions are unchanged.

## Upper alignment

Use two smooth Ø2 × 12 mm dowel pins. Each half has two Ø2.1 mm blind sockets, one per upper rail. Each socket is 6.5 mm deep along the rail at its center. Start each pin about 6 mm into the front piece. Fit both holes on the turnaround and bring the pieces together parallel to the tracks. Check for a slip fit and flush rolling surfaces. The pins locate the upper rails and the screws clamp the joint. The pins are optional for a dry fit.

## Lower fasteners

The front piece has two Ø3.3 mm through pilots for M4 × 0.7 cutting taps. Check the printed diameter before tapping. Keep the tap parallel to the longitudinal axis, not perpendicular to the sloped seam. Confirm chips can exit the opposite face of the block. The front block is 21 mm long on the screw axis. The Ø4.5 mm clearance extends 2 mm into the front block at the screw axis. This puts the start of the Ø3.3 mm pilot on a flat face perpendicular to the screw. The 19 mm pilot provides 14 mm of nominal thread engagement and 5 mm beyond the tip.

The turnaround takes the screw heads. Its two Ø4.5 mm shank clearances pass through to the seam. The counterbores are Ø9 mm and 3.2 mm deep. Insert two fully threaded M4 × 30 mm ISO 7380-1 button heads from the rear. Tighten evenly and gently with a 2.5 mm hex key.

## Intentional wall changes

The standard wall is 4.0 mm. The entrance cheek adds 0.5 mm. The pickup pocket removes 0.4 mm locally. The joint brace, closed turn, rear sill and upper feed recesses remove 0.9 mm from the inside, leaving 3.1 mm at those pockets. Equal-depth adjacent cuts meet flush. Exposed pocket shoulders are square. The entrance bevel, joint lead-in and rounded heel contour are separate features.

The v14 recesses extended through the rear skin, forming two narrow slots per side. The v15 recesses end at the inside of the 4 mm stop. A 35 mm radius on the lower recess follows the curved heel. The mesh regression probes 2,352 points on the rear skin, checks the local wall thicknesses, samples both axes of each bore, and checks unbroken axial passages for both tap and screw clearance.

![v14 unintended slots](rear-v14.png)

![v15 closed rear skin](rear.png)

## Lower span

The lower span changes from 4.45° to 11.5° at x = 356 mm. Its edges follow the rail and the middle stays recessed 2 mm normal to the track. The central sheet remains 3 mm thick. The end stays at x = 379.5 mm. The heel arc starts at about x = 388 mm, beyond this span.

![Rail and lower span in side view](span.svg)

## Inspection

The two M4 files under `gauges/` are inspection tools in assembly coordinates. Keep them out of the slicer. Each tool combines the Ø9 × 3.2 mm head clearance, Ø4.5 mm shank clearance and Ø3.3 mm pilot. The clearance passes through the 30° seam and ends on the flat shoulder inside the front block. The pilot extends 5 mm past the screw tip.

From the repository root, run the following commands to check both assembled parts and regenerate the inspection meshes.

```sh
sim/.venv312/bin/python revision15/screw_gauges.py --depth-clearance 5 --export revision15/gauges
sim/.venv312/bin/python revision15/square_steps.py --limit 1.0
```

The screw check identifies the part supporting each head and checks the surrounding material as well as the empty space. It assumes this two-part joint and allows 0.03 mm of mesh error. The [square step check](SquareSteps.md) reports small sidewall shoulders for review.
