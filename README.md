# Ribbon can dispenser

A two-piece, gravity-fed dispenser for thirteen cans. The [interactive design history](https://gauravmm.github.io/ribbon-can-dispenser/) follows the design branches and shows the remaining jams.

**[Read the iterative hardware design skill](skills/iterative-hardware-designs/SKILL.md)** · [Get the v15 CAD and print files](studies/search/v15.zip) · [Assembly instructions](revision15/Assembly.md)

[![Watch the successful v15 loading and pickup sequences](studies/lineage/media/successful-v15.jpg)](https://gauravmm.github.io/ribbon-can-dispenser/)

## What was verified

[v15 · Final tweaks and DFM check](https://gauravmm.github.io/ribbon-can-dispenser/versions/v15.html) closes rear slots, aligns the lower span with the ramp and gives each through pilot a perpendicular entry inside the front block. The CAD measures 418 mm deep by 152 mm wide. The simulation used 140 mm long cans and a 165 mm height limit. On the same 600 validation inputs used for v14, v15 passed 597 times. Loading passed 197/200, single pickup 200/200 and double pickup 200/200. All 360 development cases and nine nominal controls passed. These numbers describe the modeled conditions. The 1.3 mm overhead margin, real can fit and printed friction need physical checks.

## Find an earlier design

Each directory from [revision1](revision1/) through [revision15](revision15/) contains the SolidCraft model `Dispenser.sc`, command recipe `Dispenser.json` and bed-oriented meshes under `print/`. The first two versions have seven parts. Later versions have two. The [reverse seam](revision3/rear-lean/) is a separate alternative. The closed-wall v9 experiment used a virtual wall on v9, not a separate printable release.

- [Study index](studies/index.html) and [feature map](https://gauravmm.github.io/ribbon-can-dispenser/#map) connect the versions. The [trial index](studies/search/trials.csv) lists 9,043 simulation records from the four search campaigns and associated screens and checks.
- [Acceptance criteria](studies/Acceptance.md) and [search policy](sim/FUZZING.md) explain the tests, scenarios and stopping rule. `sim/ribbonN.json` binds the simulator to the exact CAD file by SHA-256.
- The [skill](skills/iterative-hardware-designs/) includes an example with specific decisions from this project. Copy the directory into your agent's skill directory to reuse it.

## Reproduce the checks

Run on Linux with Python 3.12, make and `solidcraft-cli` on PATH. The pinned MuJoCo build must support Studio history for video export.

```sh
python3.12 -m venv sim/.venv312
sim/.venv312/bin/python -m pip install -r sim/requirements.txt
make test
make evals
```

`make test` covers geometry, the fixed-path sweep, release consistency and simulator regressions. `make evals` reruns 1,149 v15 cases including repeats between panels, then 22 historical failure witnesses. It prints a temporary output path. Set `EVAL_DIR` to resume that run. `make acceptance` runs both. The replayed validation sample is now known. Reserve a new seed for a new design.

## Browse and rebuild the site

Install Pandoc and FFmpeg, then run the following commands. The Pages workflow runs the same static build on pushes to main. It publishes the recorded results without requiring the CAD environment.

```sh
make site
python3 -m http.server --directory _site 8000
```

Open [the local site](http://localhost:8000/). Edit the narrative in [history.py](studies/history.py) and [versions.json](studies/lineage/versions.json). The generator also converts the assembly notes, simulation notes, policy and skill into linked HTML. To regenerate the perspective videos from a completed eval directory, use `sim/.venv312/bin/python sim/lineage_movie.py "$EVAL_DIR/history" /tmp/replays`. The [successful montage](sim/success.py) uses separate successful sequences from seed 720102. Rendering requires an EGL-capable MuJoCo installation and DejaVu Sans.

The interactive hero uses v15 meshes and recorded MuJoCo poses. Drag to rotate, scroll or pinch to zoom, and use the timeline to inspect a frame. With the canvas focused, use the arrow keys to rotate, + and − to zoom, and Space to toggle playback. Browsers without WebGL 2 get the video. The viewer loads [Three.js](studies/lineage/vendor/three-license.txt) locally.

Rebuild the hero data with `sim/.venv312/bin/python studies/hero_data.py` and the three failure excerpts with `python3 studies/jam_clips.py`. Run `make site` afterward.
