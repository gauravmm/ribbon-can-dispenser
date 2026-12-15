# Ribbon v4 · Recessed webs

The forward-lean joint divides both continuous webs between the front and turnaround. Each web follows its 3° race. The side lips carry the cans. Each 10 mm transition drops 2 mm to a 100 mm wide recessed flat. The flat is 3 mm thick measured normal to the track.

- WebMin sets the central thickness. WebDrop sets the recess and WebBlend the chamfer run. Divider equals WebMin + WebDrop, so changing either thickness also updates the upper track and reference can heights. Recheck the pickup, nose and turn after edits.
- FloorCutoff solves for the first station with enough floor clearance for the full web, x = 52.97 mm. The bottom web ends just ahead of the heel at x = 379.5 mm. The top web spans x = 38 to 344 mm at its lip edge. Its host rail has uniform thickness, so only the rounded ends limit its length.
- Overall depth 418 mm, width 174 mm including tabs, loaded height 158.5 mm rounded up. Leave space to load and lift cans out.
- Print one of each STL on separate plates in the supplied seam-down orientation. The front is 296.7 mm tall. The narrower joint footprint is about 3018 mm² per part. Consider an outside brim and inspect window roofs and pickup overhangs in the slicer. Solid CAD volume rose 28.7% over v3. Check filament and time in the slicer.
- Remove first-layer flare. Use two optional 4 mm OD, 3.2 mm ID, 6 mm long metal sleeves on diagonal tabs. Use four M3 × 25 socket screws with two flat washers each and plain nuts. Align the running lips flush, tighten diagonally and roll one can through before filling.

Static CAD, mesh, cross-section and centered path checks passed. No print or dynamic trials yet.

## Rebuild in revision4

The generator reads the revision2 command list. The geometry checks use NumPy and the default parameters.

```sh
python3 build.py
solidcraft-cli run Dispenser.json --save Dispenser.sc --results --json-out results.json
mkdir -p print
solidcraft-cli run export.json --in Dispenser.sc
python3 ../revision3/check.py
solidcraft-cli run assembled.json --in Dispenser.sc
python3 check_webs.py
python3 ../revision3/sweep.py .
```
