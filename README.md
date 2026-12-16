# Ribbon can dispenser

A gravity-fed dispenser for thirteen cans with two main prints and two keyed pickup stops. The [interactive design history](https://gauravmm.github.io/ribbon-can-dispenser/) follows the design branches and shows the remaining jams.

**[Read the iterative hardware design skill](skills/iterative-hardware-designs/SKILL.md)** · [Get the v17 CAD and print files](studies/search/v17.zip) · [Assembly instructions](revision17/README.md#assemble-the-stops)

[![Watch the interactive v17 loading and pickup sequences](studies/lineage/media/v17-leader.png)](https://gauravmm.github.io/ribbon-can-dispenser/)

## What was verified

[v17 · Lower loading guide](revision17/README.md) is **released for hardware testing** with 146.2 ± 0.5 mm cans. All 87 fit trials and 360 original cases passed. The mixed-length replay passed 599/600 and the campaign peaked at 163.70 mm. Three of 165 stress cases stalled during loading. We accepted the A-145 jam for this release while retaining the failed regression check and keeping the independent sample sealed. See the [reliability report](revision17/physics/Report.md).

The assembled dispenser measures 420 × 158.7 × 130 mm (depth × width × frame height). Allow 165 mm of shelf height for loading and use. A 58 × 146.7 mm gauge cleared the fixed insertion path by 0.543 mm. Check the closed door, printed fit and actual can friction before relying on these results.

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
make replay
```

`make test` covers geometry, the fixed-path sweep, release consistency and simulator regressions. `make replay` reproduces the stress rejection, the known panels, the length and timestep probes, and the historical witnesses. Set `EVAL_DIR` to resume. The [v17 instructions](revision17/README.md#reproduce) cover archive regeneration.

`make evals` is the strict acceptance run. It stops at the stress gate on this build and leaves seed 720105 sealed. `make acceptance` runs the tests followed by that strict check.

## Browse and rebuild the site

Install Pandoc and FFmpeg, then run the following commands. The Pages workflow runs the same static build on pushes to main. It publishes the recorded results without requiring the CAD environment.

```sh
make site
python3 -m http.server --directory _site 8000
```

Open [the local site](http://localhost:8000/). Edit the narrative in [history.py](studies/history.py) and [versions.json](studies/lineage/versions.json). The generator also converts the assembly notes, simulation notes, policy and skill into linked HTML. To regenerate the perspective videos from a completed eval directory, use `sim/.venv312/bin/python sim/lineage_movie.py "$EVAL_DIR/history" /tmp/replays`. The [successful montage](sim/success.py) uses separate successful sequences from the nominal controls of the 720104 replay. Rendering requires an EGL-capable MuJoCo installation and DejaVu Sans.

The interactive hero uses v17 meshes and recorded MuJoCo poses. Drag to rotate, scroll or pinch to zoom, and use the timeline to inspect a frame. With the canvas focused, use the arrow keys to rotate, + and − to zoom, and Space to toggle playback. Browsers without WebGL 2 get the video. The viewer loads [Three.js](studies/lineage/vendor/three-license.txt) locally.

Rebuild the hero data with `sim/.venv312/bin/python studies/hero_data.py` and the three failure excerpts with `python3 studies/jam_clips.py`. Run `make site` afterward.
