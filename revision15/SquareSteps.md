# Square sidewall steps

Run from the repository root with NumPy installed.

```sh
sim/.venv312/bin/python revision15/square_steps.py --limit 1
sim/.venv312/bin/python revision15/square_steps.py --limit 0.5 --json --fail
sim/.venv312/bin/python revision15/test_square_steps.py
```

The default run uses solidcraft-cli to export both assembled meshes from Dispenser.sc into a temporary directory. Pass other closed, consistently wound binary STL files as positional arguments in the same orientation. Y runs across the lane. All dimensions are in millimetres. The limit applies **strictly** to the depth across Y, with wall positions rounded to 0.001 mm. Each row gives the XYZ bounds and length of one connected span on one part. Use `--fail` to exit with status 1 on any match.

The detector walks connected shoulder triangles and pairs rims against parallel walls facing the same way. Opposite-facing walls indicate material thickness. The rims must overlap in XZ with opposing edge directions. A 2° angular tolerance and 0.03 mm projected tolerance accommodate differently tessellated curves. A full 45° bevel breaks the square shoulder. Tapered walls, partial bevels and isolated edges lacking a second parallel wall can escape this check.

At 1 mm the v15 baseline has 16 front and 12 turnaround spans across both sides. Six measure 0.4 mm, two measure 0.5 mm and twenty measure 0.9 mm. The 0.5 mm pair belongs to the entrance guide at Z 122. A projection can also form a square ledge, so review each match before changing the geometry. The baseline test records known findings. Use the command with `--fail` to enforce zero findings.
