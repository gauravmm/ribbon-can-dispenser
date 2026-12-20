# Ribbon can dispenser: 23.5 s explainer

A [Remotion](https://www.remotion.dev/) project. 1920×1080, 30 fps, silent.

```sh
npm install
npm run studio   # live preview with a scrubber at http://localhost:3000
npm run build    # renders out/ribbon.mp4
npm run stills   # one PNG per scene midpoint in out/stills/ (add frame numbers for more: npm run stills -- 240 300)
```

Studio, build and stills run prep first. The upright H.264 phone clips in `public/footage/` are tracked so you can render without the originals. Prep copies the failure replay, 3D hero meshes and motion listed in `src/edit.json` into `public/`.

If you supply the original phone recordings at the paths in `src/edit.json`, prep uses FFmpeg to refresh outdated proxies. `node scripts/prep.mjs --force` rebuilds all assets with available sources and keeps existing proxies for missing originals.

## Scenes

The video is built on one loop, run twice on a real failure and its fix: agent designs, tests check, fuzzer simulates. Pass 1 is v8, where the seventh can wedges at the turn in 17 of 120 full-rack trials. Pass 2 is v9, whose steeper heel clears all 120.

| # | id | What it shows |
|---|---|---|
| 1 | `intro` | "Agentic CAD" over the portrait fridge clip |
| 2 | `inUse` | Counter footage with one caption |
| 3 | `loop` | The three steps appear around a ring, which then shrinks into the corner badge |
| 4 | `design1` | v8 side profile with its two slopes |
| 5 | `tests1` | Thirteen reference cans seat on the v8 profile; two checks tick |
| 6 | `fuzz1` | 120 trial dots, 17 fail; one opens into the wedge replay and freezes |
| 7 | `design2` | The frozen failure lands beside the profile and the heel lifts to 11.5° |
| 8 | `tests2` | The same checks on the v9 profile, faster |
| 9 | `fuzz2` | All 120 dots pass |
| 10 | `forward` | Badge runs v9 to v17 over the live three.js replay of v17, with the trial total |
| 11 | `outro` | Title and URL |

`loop`, the badge and the travelling failure frame are drawn above the scenes by `LoopBadge` and `Carry` in `src/Video.tsx`, so they survive the transitions.

## Tweaking

Change only `src/edit.json` for routine edits:

- `scenes`: order, length in seconds and entry. Later scenes move to follow. The total length is the sum.
- Entries: `"cut"`, `"fade"`, `"push"` (the next step slides in from the right) and `"pushBack"` (from the left, used for the return to design). `transitionFrames` is their length.
- Each scene block: all on-screen copy (`\n` breaks a line), clip in-points (`in`, source seconds) and playback rates, reveal times.
- `colors`.

The proxies cover each whole raw clip, so a new in-point never needs a re-prep. Layout lives in `src/scenes/*.tsx`. Positions are in pixels on the 1920×1080 canvas, and text stays 96 px from the edges (`SAFE` in `src/theme.ts`).

### Loop ring and badge

`loop.steps` are the three step names and `loop.nodeAt` the scene seconds at which each appears. `loop.versions` are the badge labels for pass 1 and pass 2. The lit step follows the scene id (`design*`, `tests*`, `fuzz*`). In `forward`, the badge spins for `forward.spinSeconds` while the label counts from `fromVersion` to `toVersion`.

### Design and tests (side profile)

`src/components/Profile.tsx` draws the rack's side profile in millimetres from `revision8/build.py`. v8 and v9 differ only in the heel, so one `heelDeg` value morphs between them. `design.lowerDeg`, `upperDeg` and `heelDeg` are the real slopes and also drive the drawing. Each entry of `design.passes` has the typed `note`, the angle `chips` with their reveal times and, for pass 2, `morphAt`.

`tests.checks` is the copy of the two ticks. The beat shows the check these versions had: thirteen reference cans placed on the tracks and an interference inspection. The seventh lower can is drawn 1.5 mm short of its pattern position so its outline clears the rear fillet.

### Fuzzer

- `fuzz.total` is the number of dots and `passes[n].passed` how many pass. The failing dots are a fixed scatter. The counts are the full-rack removal results in `studies/lineage/versions.json` (v8: 103 of 120, v9: 120 of 120).
- `fuzz.replay`: `source` is a key in `sources` (768×432 at 24 fps). `in` and `freeze` are source frames where playback starts and where it freezes on the failure, and `rate` is the playback speed. `growAt` and `start` are scene seconds when the replay opens from its dot and starts playing.
- `crop` is `[x, y, width]` in source pixels; the window is 16:9. `hudMask` covers the case/time readout burned into the replay.
- The replay freezes at `start + (freeze - in) / 24 / rate` seconds. Keep that at least 1 s before the scene ends, because the frozen frame leaves for the next scene 0.4 s early.

To check a new in-point or freeze frame, make a contact sheet of the source, e.g.
`ffmpeg -i ../studies/lineage/media/v8.mp4 -vf "select='not(mod(n\,6))',scale=384:216,tile=5x4" -frames:v 1 out/tmp/sheet.png`.

### Forward (3D)

`src/components/HeroReplay.tsx` ports the site's viewer (`studies/lineage/viewer.js`) to a perspective camera. It draws each frame from `useCurrentFrame`, so renders are deterministic. `forward.replay` in `edit.json`:

- `clip`: which recorded clip in `motion.json` (0 = load four onto five, 1 = remove one from thirteen, 2 = remove two from eight). `inFrame` is the first motion frame (30 fps) and `rate` the playback speed. The last pose holds if the clip runs out.
- Camera: `fov` in degrees, `distance` in mm from `target` (assembly mm, Z up), `pitch` and a yaw that eases from `yawFrom` to `yawTo` (radians; 0 looks along +Y at the side of the rack, negative swings toward the front end).
- `viewShiftX`: shifts the image left by that fraction of the width without changing the perspective, which keeps the text column clear.
- `holderOpacity`, `edgeOpacity`: the ghosted holder.

WebGL needs a GL backend in headless Chrome. `remotion.config.ts` and `scripts/stills.mjs` default to `swangle` (software, works without a GPU). Set `REMOTION_GL=angle-egl` or `vulkan` to try the GPU. If the 3D area renders blank, that is the setting to check.

A new scene id in `scenes` also needs a component registered in `SCENES` in `src/Video.tsx`.

Remotion downloads Chrome Headless Shell on the first render. If that download is slow or blocked, set `REMOTION_BROWSER=/path/to/chrome-headless-shell` and the build and stills scripts use that instead.
