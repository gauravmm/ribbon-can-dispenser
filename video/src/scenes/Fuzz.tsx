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
const TALLY_W = COLS * PITCH;
const GRID_TOP = 150;

const hash = (i: number) => (Math.imul(i + 17, 2654435761) >>> 0) % 9973;
/** Which trials fail: a fixed scatter, so every render picks the same dots. */
const failing = (count: number) => {
  const order = Array.from({ length: S.total }, (_, i) => i).sort((a, b) => hash(a) - hash(b));
  return new Set(order.slice(0, count));
};
const centre = (i: number) => [(i % COLS) * PITCH + PITCH / 2, GRID_TOP + Math.floor(i / COLS) * PITCH + PITCH / 2] as const;

export const Fuzz: React.FC<{ frames: number; pass: number }> = ({ frames, pass }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const passed = S.passes[pass].passed;
  const bad = failing(S.total - passed);
  const fillEnd = 4 + f(S.fillSeconds);
  const run = interpolate(frame, [4, fillEnd], [0, S.total + 3], clamp);
  const done = Math.min(S.total, Math.floor(run));
  const count = Array.from({ length: done }, (_, i) => i).filter((i) => !bad.has(i)).length;

  // With failures the tally sits on the left and one failing trial opens as a replay;
  // a clean run takes the middle of the frame.
  const clean = bad.size === 0;
  const scale = clean ? 1.05 : 1;
  const left = clean ? (1920 - TALLY_W * scale) / 2 : SAFE;
  const top = clean ? 272 : 300;
  const featured = [...bad].sort((a, b) => (b % COLS) - (a % COLS) || a - b)[0];
  const grow = clean ? 0 : spring({ frame: frame - f(S.replay.growAt), fps, config: { damping: 200 }, durationInFrames: 14 });
  const [fx, fy] = clean ? [0, 0] : centre(featured);
  const dot = { left: left + fx - 4, top: top + fy - 4, width: 8, height: 8 };
  const mix = (a: number, b: number) => a + (b - a) * grow;
  const rect = { left: mix(dot.left, BOX.left), top: mix(dot.top, BOX.top), width: mix(dot.width, BOX.width), height: mix(dot.height, BOX.height) };
  const tag = spring({ frame: frame - FREEZE_AT, fps, config: { damping: 200 }, durationInFrames: 10 });
  const lit = interpolate(frame, [PLAY_AT - 6, PLAY_AT], [0.45, 1], clamp);
  const settled = spring({ frame: frame - fillEnd - 2, fps, config: { damping: 200 }, durationInFrames: 12 });

  return (
    <AbsoluteFill style={{ backgroundColor: C.darkTeal, fontFamily: sans, color: C.cream }}>
      <Reveal at={2} style={{ position: "absolute", left: SAFE, top: SAFE - 8 }}>
        <div style={{ fontSize: 88, fontWeight: 700, lineHeight: 1.1 }}>{S.title}</div>
      </Reveal>
      <Reveal at={6} dy={14} style={{ position: "absolute", left: SAFE, top: 210 }}>
        <div style={{ fontSize: 42, fontWeight: 400, lineHeight: 1.2, color: C.teal }}>{S.sub}</div>
      </Reveal>

      <div style={{ position: "absolute", left, top, width: TALLY_W, transform: `scale(${scale})`, transformOrigin: "0% 0%" }}>
        <div style={{ display: "flex", alignItems: "baseline", gap: 22, height: 130 }}>
          <div style={{ fontFamily: mono, fontWeight: 600, fontSize: 116, lineHeight: 1, color: C.teal }}>
            {count}
            <span style={{ color: C.cream, opacity: 0.55 }}>/{S.total}</span>
          </div>
        </div>
        <svg width={TALLY_W} height={GRID_TOP + ROWS * PITCH} style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>
          {Array.from({ length: S.total }, (_, i) => {
            const [x, y] = centre(i);
            const p = interpolate(run - i, [0, 3], [0, 1], clamp);
            const fail = bad.has(i);
            // The failing trial that opens into the replay pulses once first.
            const pulse = i === featured && !clean ? interpolate(frame, [fillEnd - 4, fillEnd + 2, Math.max(fillEnd + 3, f(S.replay.growAt) + 6)], [0, 1, 0], clamp) : 0;
            return <circle key={i} cx={x} cy={y} r={DOT * (0.4 + 0.6 * p) + pulse * 8} fill={fail ? C.orange : C.teal} opacity={p * (fail ? 1 : 0.9)} />;
          })}
        </svg>
        <div style={{ position: "absolute", left: 0, top: GRID_TOP + ROWS * PITCH + 12, fontSize: 44, fontWeight: 600, lineHeight: 1.2, opacity: settled, whiteSpace: "nowrap" }}>
          {clean && <span style={{ color: C.teal }}>✓ </span>}
          {S.label}
        </div>
      </div>

      {!clean && grow > 0 && frame < frames - CARRY_OUT && <WedgeFrame rect={rect} local={frame - PLAY_AT} tag={tag} dim={lit} />}
    </AbsoluteFill>
  );
};
