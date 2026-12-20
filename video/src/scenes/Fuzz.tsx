import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { C, E, f } from "../config";
import { Reveal } from "../components/Reveal";
import { BOX, CARRY_OUT, FREEZE_AT, PLAY_AT, WedgeFrame } from "../components/WedgeFrame";
import { mono, SAFE, sans } from "../theme";

const S = E.fuzz;
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

// One dot per trial, twelve to a row.
const COLS = 12;
const PITCH = 46;
const DOT = 15;
const ROWS = Math.ceil(S.total / COLS);
export const TALLY_W = COLS * PITCH;
const GRID_TOP = 150;
/** Top of the tally and of the line above it, below the loop header. */
export const TALLY_TOP = 310;
export const SUB_TOP = 234;

const hash = (i: number) => (Math.imul(i + 17, 2654435761) >>> 0) % 9973;
/** Which trials fail: a fixed scatter, so every render picks the same dots. */
export const failing = (count: number) => {
  const order = Array.from({ length: S.total }, (_, i) => i).sort((a, b) => hash(a) - hash(b));
  return new Set(order.slice(0, count));
};
const centre = (i: number) => [(i % COLS) * PITCH + PITCH / 2, GRID_TOP + Math.floor(i / COLS) * PITCH + PITCH / 2] as const;

/**
 * The pass count over a grid of trial dots. `run` is how many trials have been
 * simulated so far (it may overshoot the total by 3 so the last dots finish growing).
 * `pulse` swells one dot; `settled` fades the label in.
 */
export const Tally: React.FC<{ run: number; bad: Set<number>; left: number; top: number; scale?: number; settled: number; pulse?: [number, number] }> = ({ run, bad, left, top, scale = 1, settled, pulse }) => {
  const done = Math.min(S.total, Math.floor(run));
  const count = Array.from({ length: done }, (_, i) => i).filter((i) => !bad.has(i)).length;
  return (
    <div style={{ position: "absolute", left, top, width: TALLY_W, transform: `scale(${scale})`, transformOrigin: "0% 0%" }}>
      <div style={{ fontFamily: mono, fontWeight: 600, fontSize: 116, lineHeight: 1, color: C.teal, height: 130 }}>
        {count}
        <span style={{ color: C.cream, opacity: 0.55 }}>/{S.total}</span>
      </div>
      <svg width={TALLY_W} height={GRID_TOP + ROWS * PITCH} style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>
        {Array.from({ length: S.total }, (_, i) => {
          const [x, y] = centre(i);
          const p = interpolate(run - i, [0, 3], [0, 1], clamp);
          const fail = bad.has(i);
          const swell = pulse && pulse[0] === i ? pulse[1] * 8 : 0;
          return <circle key={i} cx={x} cy={y} r={DOT * (0.4 + 0.6 * p) + swell} fill={fail ? C.orange : C.teal} opacity={p * (fail ? 1 : 0.9)} />;
        })}
      </svg>
      <div style={{ position: "absolute", left: 0, top: GRID_TOP + ROWS * PITCH + 12, fontSize: 44, fontWeight: 600, lineHeight: 1.2, opacity: settled, whiteSpace: "nowrap" }}>
        {bad.size === 0 && done === S.total && <span style={{ color: C.teal }}>✓ </span>}
        {S.label}
      </div>
    </div>
  );
};

export const Fuzz: React.FC<{ frames: number; pass: number }> = ({ frames, pass }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const bad = failing(S.total - S.passes[pass].passed);
  const fillEnd = 4 + f(S.fillSeconds);
  const run = interpolate(frame, [4, fillEnd], [0, S.total + 3], clamp);

  // With failures the tally sits on the left and one failing trial opens as a replay;
  // a clean run takes the middle of the frame.
  const clean = bad.size === 0;
  const scale = clean ? 1.04 : 1;
  const left = clean ? (1920 - TALLY_W * scale) / 2 : SAFE;
  const top = clean ? 286 : TALLY_TOP;
  const featured = [...bad].sort((a, b) => (b % COLS) - (a % COLS) || a - b)[0];
  const grow = clean ? 0 : spring({ frame: frame - f(S.replay.growAt), fps, config: { damping: 200 }, durationInFrames: 14 });
  const [fx, fy] = clean ? [0, 0] : centre(featured);
  const dot = { left: left + fx - 4, top: top + fy - 4, width: 8, height: 8 };
  const mix = (a: number, b: number) => a + (b - a) * grow;
  const rect = { left: mix(dot.left, BOX.left), top: mix(dot.top, BOX.top), width: mix(dot.width, BOX.width), height: mix(dot.height, BOX.height) };
  const tag = spring({ frame: frame - FREEZE_AT, fps, config: { damping: 200 }, durationInFrames: 10 });
  const lit = interpolate(frame, [PLAY_AT - 6, PLAY_AT], [0.45, 1], clamp);
  const settled = spring({ frame: frame - fillEnd - 2, fps, config: { damping: 200 }, durationInFrames: 12 });
  // The failing trial that opens into the replay pulses once first.
  const pulse = interpolate(frame, [fillEnd - 4, fillEnd + 2, Math.max(fillEnd + 3, f(S.replay.growAt) + 6)], [0, 1, 0], clamp);

  return (
    <AbsoluteFill style={{ backgroundColor: C.darkTeal, fontFamily: sans, color: C.cream }}>
      <Reveal at={6} dy={14} style={{ position: "absolute", left: SAFE, top: SUB_TOP }}>
        <div style={{ fontSize: 42, fontWeight: 400, lineHeight: 1.2, color: C.teal }}>{S.sub}</div>
      </Reveal>
      <Tally run={run} bad={bad} left={left} top={top} scale={scale} settled={settled} pulse={clean ? undefined : [featured, pulse]} />
      {!clean && grow > 0 && frame < frames - CARRY_OUT && <WedgeFrame rect={rect} local={frame - PLAY_AT} tag={tag} dim={lit} />}
    </AbsoluteFill>
  );
};
