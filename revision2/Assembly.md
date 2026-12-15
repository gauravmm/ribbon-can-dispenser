# 100PLUS dispenser • 13 cans • Revision 2

The verified CAD file is Dispenser.sc. Dispenser.json is the SolidCraft CLI command sequence. Rebuild with `solidcraft-cli run Dispenser.json --save Rebuilt.sc`. The reference cans are excluded from the seven print files.

## Print and assembly

1. Print one of each STL in PLA. The frames lie outside face down. Rotate both 312 mm parts in the bed plane so the long edge follows the H2C's 320 mm axis. Check the printable area and avoid a wide brim. Start with 0.24 mm layers, four walls, 15% infill. Inspect the preview at the recessed screw seats and horizontal pilots for bridging.
2. Start with the two return frames (106 mm installed, 111 mm including keys), heel stretcher and splice bridge. Test a screw in a pilot before printing the long frames. The model uses 12 M3 × 16 mm socket head cap screws, six per side. Each passes through a 3.4 mm hole with a 6.6 mm counterbore, leaving a 5 mm seat and 11 mm of thread engagement in a 2.6 mm diameter, 14 mm deep pilot. Hand start straight. Stop if PLA whitens, cracks or requires excessive torque. Repeat swaps may wear these threads.
3. Place both frames on a flat surface with rails facing inward. Centre the 68 mm bridge across the joint, 34 mm per side of the seam. Attach the rear half using the two rear holes on each side. The 18 mm tall stretcher fits at the heel. Check the rear module by rolling one actual can off the short upper track.
4. Fit the long front pair to the free half of the bridge. Fit the 10 mm tall stretcher under the front rails. Seat all parts flat and align both track seams before snugging down. Slide the two keys on each return straight into the mating front sockets before tightening the bridge. The 5 mm keys have 0.15 mm nominal clearance above and below and 0.30 mm at the end. Check printed fit and both rolling directions. To swap the return, leave the bridge on the long frames and undo its four rear screws.
5. Load through the upper opening, then lift the leading lower can over the 21.5 mm lip. Test empty, partly filled and full queues at refrigerator temperature with damp cans. Check for bouncing, binding and skew. Verify shelf and door clearance before filling. The loading opening has roughly 3 mm overhead margin for a 58 mm can.

## Design limits

The model uses millimetres. The shelf envelope is 420 deep by 165 high. InstallGap reserves 2 mm in depth. Width is CanLength + 2 × (SideGap + SideWall). SplitAt is measured from the pickup end. ReturnRadius is CanDia/2 + 3.5 mm. TurnExtra sets a 6 mm allowance above diameter in the rear passage. The reference positions show packing, not the final resting positions under gravity.

Changing counts changes the reference queues. TopStart provides clearance for seven lower stations even when fewer cans are shown. After editing, recheck interference, envelope limits, screw locations, entry clearance and the feed path. STLs represent the default configuration only. The single-can sweep does not predict friction, collisions between cans, shelf tilt or long-term loaded deflection.

## Version A • Ribbon with bow-tie braces

BraceAt locates the front brace 92 mm from the pickup. SplitAt centres the rear brace at the 312 mm joint. Each frame contributes half of the 16 mm BraceWaist there. The two halves remain separate and the base bridge secures the joint. BraceRadius sets the inward semicircles to 26.5 mm and BraceZ sets their centre height to 53 mm. Check the upper track for sag and seam alignment under a full load before regular use.

The left and right frames are mirror images. Use the matched pair of each length. The upper jaw starts 20 mm back from the front, and the loading rail starts at 34 mm. Place the first can fully onto both rails before releasing it. The return has a 50 mm lower bend, a 2 mm outer crown radius and a 118 mm continuous rear guide. The rear stretcher axis is now 379 mm from the front. Keep this revision's return frames together. Test the rear guide with a moving can before loading a queue.

The rear brace has 0.9 mm of internal relief. The swappable return requires the matching keyed front frames. Half the simulated full-rack trials did not replenish and settle the lower queue within eight seconds. This is a test prototype. Verify the higher lip allows easy lifting in the drawer.
