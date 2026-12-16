# Ribbon can dispenser

A gravity-fed dispenser for thirteen cans with two main prints and two keyed pickup stops. The [interactive design history](https://gauravmm.github.io/ribbon-can-dispenser/) follows the design branches and shows the remaining jams.

**[Read the iterative hardware design skill](skills/iterative-hardware-designs/SKILL.md)** · [Get the v17 CAD and print files](studies/search/v17.zip) · [Assembly instructions](revision16/README.md#assemble-the-stops)

[![Watch the interactive v17 loading and pickup sequences](studies/lineage/media/v17-leader.png)](https://gauravmm.github.io/ribbon-can-dispenser/)

## What was verified

[v17 · Lower loading guide](revision17/README.md) passed 599/600 fresh simulated sequences. Loading passed 199/200, single pickup 200/200 and double pickup 200/200. All 360 original trials and all controls passed. The [report](revision17/physics/Report.md) details the remaining jams and sensitivity to timestep. Read [the story behind the project](https://gauravmanek.com/blog/2026/agentic-cad/).

The assembled dispenser measures 420 mm deep and 152 mm wide. A 58 × 140 mm gauge passed the fixed insertion path under a 165 mm shelf by 0.543 mm. Check the closed door, printed fit and real can friction before relying on these modeled results.

## Find an earlier design

Each directory from [revision1](revision1/) through [revision17](revision17/) contains the SolidCraft model `Dispenser.sc`, command recipe `Dispenser.json` and bed-oriented meshes under `print/`. The first two versions have seven parts. Versions 3–15 have two parts. Versions 16 and 17 add two detachable stops. The [reverse seam](revision3/rear-lean/) is a separate alternative. The closed-wall v9 experiment used a virtual wall on v9, not a separate printable release.

- [Study index](studies/index.html) and [feature map](https://gauravmm.github.io/ribbon-can-dispenser/#map) connect the versions. The [trial index](studies/search/trials.csv) lists 9,043 simulation records from the first four search campaigns and associated screens and checks. The [v16](revision16/physics/) and [v17](revision17/physics/) folders hold the subsequent trials.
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

`make test` covers geometry, the fixed-path sweep, release consistency and simulator regressions. `make evals` reruns 2,355 v17 panel cases including repeated inputs, 22 paired diagnostic runs and 24 historical witnesses. It prints a temporary output path. Set `EVAL_DIR` to resume that run. `make acceptance` runs both. The replayed validation sample is now known. Reserve a new seed for a new design.

## Browse and rebuild the site

Install Pandoc and FFmpeg, then run the following commands. The Pages workflow runs the same static build on pushes to main. It publishes the recorded results without requiring the CAD environment.

```sh
make site
python3 -m http.server --directory _site 8000
```

Open [the local site](http://localhost:8000/). Edit the narrative in [history.py](studies/history.py) and [versions.json](studies/lineage/versions.json). The generator also converts the assembly notes, simulation notes, policy and skill into linked HTML. To regenerate the perspective videos from a completed eval directory, use `sim/.venv312/bin/python sim/lineage_movie.py "$EVAL_DIR/history" /tmp/replays`. The [successful montage](sim/success.py) uses separate successful sequences from seed 720104. Rendering requires an EGL-capable MuJoCo installation and DejaVu Sans.

The interactive hero uses v17 meshes and recorded MuJoCo poses. Drag to rotate, scroll or pinch to zoom, and use the timeline to inspect a frame. With the canvas focused, use the arrow keys to rotate, + and − to zoom, and Space to toggle playback. Browsers without WebGL 2 get the video. The viewer loads [Three.js](studies/lineage/vendor/three-license.txt) locally.

Rebuild the hero data with `sim/.venv312/bin/python studies/hero_data.py` and the three failure excerpts with `python3 studies/jam_clips.py`. Run `make site` afterward.
