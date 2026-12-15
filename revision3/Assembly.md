# Ribbon 3 · Two-piece dispenser

Use the forward-lean pair first. Pickup is at x = 0, turnaround at x = 418 mm. The top of the joint moves toward the pickup for a positive angle from vertical. Use both parts from the same folder.

| Dimension in mm | Forward +30° | Rear −30° |
|---|---:|---:|
| Seam x at roof / floor | 274.5 / 342.6 | 349.5 / 281.4 |
| Feed / return track joint x | 291.6 / 331.3 | 331.2 / 291.5 |
| Feed run from joint to divider tip | 58.4 | 18.8 |
| Front print XYZ | 250.1 × 174 × 296.7 | 277.0 × 174 × 272.0 |
| Turnaround print XYZ | 155.7 × 174 × 123.6 | 169.8 × 174 × 100.0 |
| Bed contact per part, mm² | 4517 | 4409 |

Forward lean gives a can diameter of continuous feed surface ahead of the tip where cans have wedged. The lower joint is closer to the relieved rear brace, so check closely for a step on the return. Rear lean moves that lower joint forward and saves about 25 mm of print height. Choose it if lower-track snagging or tall-print stability dominates. Jam performance remains untested for both versions.

## Fit and assembly

- Allow 418 mm depth, 174 mm width at the four clamp locations (152 mm across the walls) and 158.5 mm loaded height plus handling space. The 420 mm depth limit leaves 2 mm. The reference layout uses thirteen Ø58 × 140 mm envelopes in a 144 mm lane.
- Print one Front and one Turnaround in PLA on separate plates. Keep the supplied seam face down. Confirm the H2C single-nozzle profile, check for islands at the window crowns and return curve, and preview the tie arms and pickup lip for local supports. Use an outside brim for the tall front if needed. Start with 0.2 mm layers, four walls and 15% infill. Check the slicer before committing to a full build.
- Remove first-layer flare around the seam and hole mouths. The side walls, rails and ties are integral. The front upper V links the rails underneath the loading path. The return tie follows the feed surface and stops 6 mm before the divider tip. The front 10 × 10 mm underside bevel reinforces the rail for 175 mm and ends before the turn.
- Dry-fit two optional tubular metal dowels on diagonally opposite tabs, 4 mm OD, at least 3.2 mm ID, 6 mm long. Each side has a Ø4.2 × 3.2 mm seat. Check the printed bores for slip fit first. Both bed faces stay flat. Without sleeves, align the tracks by hand before tightening.
- Fit four M3 × 25 socket-head screws normal to the joint through Ø3.4 holes, each with two flat washers (~0.5 mm each) and a standard plain M3 nut. Two 10 mm tabs give 20 mm grip. Tighten diagonally just until seated to avoid crushing PLA. No glue. Check both rails with a straightedge and roll a single can in each travel direction before loading the queue.

## Parameters and checks

The seam follows x = SplitAt + (BraceZ − z) tan(SeamAngle). Window centers sit at SplitAt ± SeamReach, where SeamReach = (BraceRadius + SeamMargin) / cos(SeamAngle). With R26.5 and 8 mm perpendicular clearance, the rear waist is 26.67 mm. The front waist remains 16 mm. Recheck clearances, clamp locations and print faces after parameter changes.

Both 30° builds passed SolidCraft interference checks with the reference cans. Each print mesh has two triangles per edge and a planar bed footprint. A centered cylinder sampled at 501 positions per path section showed at most 0.013 mm intrusion on the tessellated turn, within the 0.05 mm mesh check tolerance. This check omits yaw, friction, part distortion and queue dynamics. No slicer, physical print or new MuJoCo trial has validated this revision.

### Regenerate from the repository

Run from revision3 with the revision2 source present. Use −30 (ASCII minus) for rear lean in a separate working copy. The sweep uses NumPy and the default can and race dimensions.

```sh
python3 build.py 30 8
solidcraft-cli run Dispenser.json --save Dispenser.sc --results --json-out results.json
mkdir -p print
solidcraft-cli run export.json --in Dispenser.sc
python3 check.py
solidcraft-cli run assembled.json --in Dispenser.sc
python3 sweep.py .
```

Only the STLs under print are oriented for slicing.
