import React from "react";
import { AbsoluteFill, Freeze, interpolate, OffthreadVideo, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { C, E, f, FPS, sourcePath } from "../config";
import { Lines, Reveal } from "../components/Reveal";
import { mono, SAFE, sans } from "../theme";

const S = E.failures;

// Failure replays from studies/lineage/media are 768x432 at 24 fps. Each column
// shows the full source height, so the crop is a window `cropW` source pixels wide
// starting at crop.x (panning to crop.toX during playback, if given); crop.zoom < 1
// shrinks the replay to show more of it.
const SRC_FPS = 24;
const SRC_W = 768;
const SRC_H = 432;
const N = S.columns.length;
const GAP = 40;
const COL_W = (1920 - 2 * SAFE - (N - 1) * GAP) / N;
const BOX_TOP = 186;
const BOX_H = 470;
const SCALE = BOX_H / SRC_H;
const TEXT_TOP = BOX_TOP + BOX_H + 28;

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

type Column = (typeof S.columns)[number];

/** Scene frame at which a column reaches its failure frame and freezes. */
export const freezeAt = (c: Column) => f(c.start) + Math.round(((c.freeze - c.in) / SRC_FPS / c.rate) * FPS);

const Panel: React.FC<{ c: Column; index: number }> = ({ c, index }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const start = f(c.start);
  const stop = freezeAt(c);
  // Local playback frame, clamped to [0, freeze]: before start it shows the in-point, after stop it holds.
  const local = Math.min(Math.max(frame - start, 0), stop - start);
  const frozen = frame >= stop;
  const k = spring({ frame: frame - stop, fps, config: { damping: 200 }, durationInFrames: 10 });

  // Optional zoom < 1 shows more context; the replays have black backgrounds, so the
  // letterbox inside the black box is invisible.
  const zoom = "zoom" in c.crop ? (c.crop as { zoom: number }).zoom : 1;
  const scale = SCALE * zoom;
  const pan = interpolate(local, [0, stop - start], [0, 1], clamp);
  const toX = "toX" in c.crop ? (c.crop as { toX: number }).toX : c.crop.x;
  const x = c.crop.x + (toX - c.crop.x) * pan * pan * (3 - 2 * pan);
  const lit = interpolate(frame, [start - 6, start], [S.dimBeforeStart, 1], clamp);
  const [mx, my, mw, mh] = S.hudMask;

  return (
    <div style={{ position: "absolute", left: SAFE + index * (COL_W + GAP), top: 0, width: COL_W, height: 1080 }}>
      <div
        style={{
          position: "absolute",
          top: BOX_TOP,
          width: COL_W,
          height: BOX_H,
          overflow: "hidden",
          backgroundColor: "#000",
          outline: `${2 + 4 * k}px solid ${frozen ? C.orange : "rgba(246,247,239,0.25)"}`,
        }}
      >
        <div
          style={{
            position: "absolute",
            left: -x * scale,
            top: (BOX_H - SRC_H * scale) / 2,
            width: SRC_W * scale,
            height: SRC_H * scale,
            opacity: lit,
            // A zoomed-out replay ends in a hard line where the rack leaves the source frame; fade it.
            maskImage: zoom < 1 ? "linear-gradient(to bottom, black 0%, black 72%, transparent 98%)" : undefined,
          }}
        >
          <Freeze frame={local}>
            <OffthreadVideo
              src={staticFile(sourcePath(c.source))}
              trimBefore={Math.round((c.in / SRC_FPS) * FPS)}
              playbackRate={c.rate}
              muted
              style={{ width: "100%", height: "100%", display: "block" }}
            />
          </Freeze>
          {/* Hides the replay's own case/time readout. */}
          <div style={{ position: "absolute", left: mx * scale, top: my * scale, width: mw * scale, height: mh * scale, backgroundColor: "#000" }} />
        </div>
        {/* On freeze: a light rust wash and a failure tag, so the hold reads as intentional. */}
        <AbsoluteFill style={{ backgroundColor: C.rust, opacity: 0.12 * k }} />
        <div
          style={{
            position: "absolute",
            left: 16,
            top: 16,
            opacity: k,
            transform: `scale(${0.8 + 0.2 * k})`,
            transformOrigin: "0% 0%",
            backgroundColor: C.rust,
            color: C.cream,
            fontFamily: mono,
            fontWeight: 600,
            fontSize: 32,
            letterSpacing: "0.06em",
            padding: "4px 16px 6px",
          }}
        >
          ✗ {c.tag.toUpperCase()}
        </div>
      </div>
      <Reveal at={start} style={{ position: "absolute", top: TEXT_TOP, left: 0, right: 0 }}>
        <div style={{ fontFamily: mono, fontWeight: 600, fontSize: 40, color: C.orange, lineHeight: 1.1 }}>{c.version}</div>
        <div style={{ fontSize: 52, fontWeight: 700, color: C.cream, lineHeight: 1.1, marginTop: 4 }}>{c.name}</div>
      </Reveal>
      <Reveal at={stop} style={{ position: "absolute", top: TEXT_TOP + 128, left: 0, right: 0 }}>
        <div style={{ borderTop: `3px solid ${C.teal}`, paddingTop: 14 }}>
          <div style={{ fontFamily: mono, fontWeight: 600, fontSize: 30, color: C.teal, letterSpacing: "0.04em" }}>
            FIXED IN {c.fixedIn}
          </div>
          <div style={{ fontSize: 38, fontWeight: 600, color: C.cream, lineHeight: 1.22, marginTop: 6 }}>
            <Lines text={c.fix} />
          </div>
        </div>
      </Reveal>
    </div>
  );
};

export const Failures: React.FC<{ frames: number }> = () => (
  <AbsoluteFill style={{ backgroundColor: C.darkTeal, fontFamily: sans, color: C.cream }}>
    <Reveal at={2} style={{ position: "absolute", left: SAFE, top: SAFE - 14 }}>
      <div style={{ fontSize: 46, fontWeight: 700, lineHeight: 1.1 }}>{S.title}</div>
    </Reveal>
    {S.columns.map((c, i) => (
      <Panel key={c.source} c={c} index={i} />
    ))}
  </AbsoluteFill>
);
