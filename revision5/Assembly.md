# Ribbon v5 · Internal joint

Two seam-down PLA prints. Overall width 152 mm, depth 418 mm and loaded height about 158.5 mm. Allow room for loading and removal. The side openings trim the feed bevel. Both races retain the v4 recessed web. The bottom joint fills from the floor to the underside of that web.

## Hardware and assembly

1. Print Front and Turnaround separately with the supplied bed orientation. Check overhangs, first-layer expansion, and the bore openings in the slicer. Use extra perimeters around the pilots for thread purchase. Inspect the inclined seam for flare and dry-fit it.
2. Use two straight Ø2 × 12 mm metal dowels. The upper lips have Ø2.1 mm blind sockets along X, 6.5 mm deep per side at the centerline. Clean the bores to a slip fit. Avoid forcing pins into the thin lips. The pins align the upper tracks and carry shear. They do not latch the halves together.
3. Prepare the two Ø3.4 mm front pilots for M4 × 0.7 threads. Test on scrap first. A bottoming tap can help achieve full engagement. Keep the thread axis parallel to the floor along X. The angled joint gives about 16 mm nominal engagement with 2 mm extra pilot depth.
4. Insert both pins halfway, slide the turnaround toward the pickup along X and confirm the rolling surfaces align. From the rear underside, insert two fully threaded M4 × 30 mm ISO 7380-1 hex socket button heads without flanges or washers. The Ø4.5 mm through holes have Ø9 × 3.2 mm counterbores. The seating faces are parallel to YZ. Use a long straight 2.5 mm hex key from the rear. Alternate sides and snug gently. The two base screws provide the clamping force.
5. Check the upper seam stays closed under load and roll a single can through both tracks before filling.

[Button-head dimensions](https://normtorial.com/screws/iso-7380-1/) give a maximum Ø7.6 × 2.2 mm head. The recess leaves 1 mm axial allowance.

## Checks

Static SolidCraft checks used thirteen reference cans and temporary gauges for dowels, screw cores, shank clearance, rear insertion and the center window. Both seam-down STL meshes passed edge and bed checks. A sampled centered can cleared the assembled tracks within the 0.05 mm tessellation tolerance. Printed fits, joint strength and dynamic feeding remain untested.

From revision5 with the revision2 source available, run the following for the default geometry.

```sh
python3 build.py
solidcraft-cli run Dispenser.json --save Dispenser.sc --results --json-out results.json
python3 check_joint.py
mkdir -p print
solidcraft-cli run export.json --in Dispenser.sc
python3 ../revision3/check.py
solidcraft-cli run assembled.json --in Dispenser.sc
python3 ../revision3/sweep.py .
```
