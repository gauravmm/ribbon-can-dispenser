# Ribbon can dispenser: 25 s explainer

A [Remotion](https://www.remotion.dev/) project. 1920×1080, 30 fps, silent.

```sh
npm install
npm run studio   # live preview with a scrubber at http://localhost:3000
npm run build    # renders out/ribbon.mp4
npm run stills   # one PNG per scene midpoint in out/stills/ (add frame numbers for more: npm run stills -- 240 300)
```

Studio, build and stills run prep first. The upright H.264 phone clips in `public/footage/` are tracked so you can render without the originals. Prep copies the failure replays, 3D hero meshes, motion and test cards listed in `src/edit.json` into `public/`.

If you supply the original phone recordings at the paths in `src/edit.json`, prep uses FFmpeg to refresh outdated proxies. `node scripts/prep.mjs --force` rebuilds all assets with available sources and keeps existing proxies for missing originals.

## Scenes

| # | id | What it shows |
|---|---|---|
| 1 | `intro` | "Agentic CAD" over the portrait fridge clip |
| 2 | `inUse` | Counter footage with two captions |
| 3 | `simulation` | Live three.js replay of the v17 loading simulation, with the trial counter and chips |
| 4 | `failures` | Four failure replays that play, then freeze on the failure, with the fix from a later round |
| 5 | `tests` | Three test cards, the check count and four test categories |
| 6 | `screw` | Animated cross-section of the M4 joint with four checks and a failing counter-example |
| 7 | `outro` | Title and URL |

## Tweaking

Change only `src/edit.json` for routine edits:

- `scenes`: order, length in seconds and entry (`"fade"` or `"cut"`). Later scenes move to follow. The total length is the sum.
- Each scene block: all on-screen copy (`\n` breaks a line), clip in-points (`in`, source seconds) and playback rates, reveal times.
- `colors`, `transitionFrames`.

The proxies cover each whole raw clip, so a new in-point never needs a re-prep. Layout lives in `src/scenes/*.tsx`. Positions are in pixels on the 1920×1080 canvas, and text stays 96 px from the edges (`SAFE` in `src/theme.ts`).

### Simulation (3D)

`src/components/HeroReplay.tsx` ports the site's viewer (`studies/lineage/viewer.js`) to a perspective camera. It draws each frame from `useCurrentFrame`, so renders are deterministic. `simulation.replay` in `edit.json`:

- `clip`: which recorded clip in `motion.json` (0 = load four onto five, 1 = remove one from thirteen, 2 = remove two from eight). `inFrame` is the first motion frame (30 fps) and `rate` the playback speed. The last pose holds if the clip runs out.
- Camera: `fov` in degrees, `distance` in mm from `target` (assembly mm, Z up), `pitch` and a yaw that eases from `yawFrom` to `yawTo` (radians; 0 looks along +Y at the side of the rack, negative swings toward the front end).
- `viewShiftX`: shifts the image left by that fraction of the width without changing the perspective, which keeps the text column clear.
- `holderOpacity`, `edgeOpacity`: the ghosted holder.

WebGL needs a GL backend in headless Chrome. `remotion.config.ts` and `scripts/stills.mjs` default to `swangle` (software, works without a GPU). Set `REMOTION_GL=angle-egl` or `vulkan` to try the GPU. If the 3D area renders blank, that is the setting to check.

### Failure replays

Each entry of `failures.columns` is one column, left to right:

- `source`: a key in `sources` (the replays are 768×432 at 24 fps).
- `in` and `freeze`: source frames (24 fps) where playback starts and where it freezes on the failure. `rate` is the playback speed.
- `start`: scene seconds when the column starts playing. It freezes at `start + (freeze - in) / 24 / rate` seconds; keep the last freeze at least 0.8 s before the scene ends.
- `crop`: the column shows the full source height; `x` is the left edge of the visible window in source pixels. `toX` pans the window during playback. `zoom` below 1 shrinks the replay to show more width.
- `version`, `name`, `tag` (on the freeze), `fixedIn`, `fix`.
- `hudMask` covers the case/time readout burned into the replays.

To check a new in-point or freeze frame, make a contact sheet of the source, e.g.
`ffmpeg -i ../studies/lineage/media/v12.mp4 -vf "select='not(mod(n\,6))',scale=384:216,tile=5x4" -frames:v 1 out/tmp/sheet.png`.

### Screw test

`screw.checks` sets the copy and reveal time (scene seconds) of each check; `key` ties a check to its callout in `src/scenes/Screw.tsx` and should stay as is. `failAt` starts the counter-example and `tiltDegrees` is how far the shoulder is drawn tilted (negative leans it with the 30° seam, positive against it). The drawing exaggerates the tilt so it reads; the test itself uses 5°, and no tilt angle is shown on screen. The geometry is in millimetres at the top of `Screw.tsx` (`MM`), taken from `revision15/screw_gauges.py`: head seat at 0, flat shoulder at −16, 30° seam crossing the axis at −14, screw tip at −30, pilot end at −35.

### Tests

`tests.cards` lists the cards (from `studies/lineage/method/`), `count` the big number and `categories` the list on the right.

A new scene id in `scenes` also needs a component registered in `SCENES` in `src/Video.tsx`.

Remotion downloads Chrome Headless Shell on the first render. If that download is slow or blocked, set `REMOTION_BROWSER=/path/to/chrome-headless-shell` and the build and stills scripts use that instead.
