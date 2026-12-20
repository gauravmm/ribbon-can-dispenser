// The loop ring. It introduces the three steps full-size in the "loop" scene, then
// shrinks into a corner badge that stays above every beat of both passes, with the
// active step lit and the version beside it. In "forward" it spins up to the last version.
import React from "react";
import { Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { C, E, f, timeline } from "../config";
import { mono, SAFE, sans } from "../theme";

const S = E.loop;
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const scene = (id: string) => timeline.find((s) => s.id === id)!;

const PILL = { w: 236, h: 104, left: 1920 - SAFE - 236, top: 76 };
const BIG = { cx: 960, cy: 600, r: 230, node: 32, stroke: 6, head: 18 };
const SMALL = { cx: PILL.left + 54, cy: PILL.top + PILL.h / 2 + 3, r: 27, node: 8, stroke: 4, head: 7 };
// Screen angles (clockwise from +x): design on top, tests lower right, fuzzer lower left.
const ANGLES = [-90, 30, 150].map((d) => (d * Math.PI) / 180);
const STEP: Record<string, number> = { design: 0, tests: 1, fuzz: 2 };

export const LoopBadge: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const loop = scene("loop");
  const second = scene("design2");
  const fwd = scene("forward");
  const end = fwd.from + fwd.frames;
  if (frame < loop.from || frame >= end) return null;

  const local = frame - loop.from;
  const loopEnd = loop.from + loop.frames;
  // 0 = full-size ring, 1 = corner badge.
  const m = interpolate(frame, [loopEnd - 10, loopEnd + 8], [0, 1], { ...clamp, easing: Easing.inOut(Easing.cubic) });
  const mix = (a: number, b: number) => a + (b - a) * m;
  const g = { cx: mix(BIG.cx, SMALL.cx), cy: mix(BIG.cy, SMALL.cy), r: mix(BIG.r, SMALL.r), node: mix(BIG.node, SMALL.node), stroke: mix(BIG.stroke, SMALL.stroke), head: mix(BIG.head, SMALL.head) };
  const opacity = interpolate(local, [0, 6], [0, 1], clamp) * interpolate(frame, [end - 10, end], [1, 0], clamp);
  const labels = 1 - interpolate(m, [0, 0.25], [0, 1], clamp);

  // Which step is lit, and the version shown.
  const current = timeline.find((s) => frame >= s.from && frame < s.from + s.frames)!;
  const spin = f(E.forward.spinSeconds);
  const fl = frame - fwd.from;
  let active = STEP[current.id.replace(/\d+$/, "")] ?? -1;
  let version = frame < second.from ? S.versions[0] : S.versions[1];
  let changed = second.from;
  if (frame < loopEnd) {
    active = S.nodeAt.reduce((k, at, i) => (local >= f(at) ? i : k), -1);
  } else if (fl >= 0) {
    // Eased spin: the lit step laps the ring faster and faster, then every step lights.
    const t = interpolate(fl, [0, spin], [0, 1], clamp);
    active = fl < spin ? Math.floor(t * t * 14) % 3 : 3;
    const v = Math.round(E.forward.fromVersion + (E.forward.toVersion - E.forward.fromVersion) * t * t);
    version = `v${v}`;
    changed = fwd.from + spin;
  }
  const shown = (i: number) => (frame < loopEnd ? spring({ frame: local - f(S.nodeAt[i]), fps, config: { damping: 200 }, durationInFrames: 10 }) : 1);
  const pop = spring({ frame: frame - changed, fps, config: { damping: 12 }, durationInFrames: 14 });

  const at = (a: number, r = g.r) => [g.cx + r * Math.cos(a), g.cy + r * Math.sin(a)] as const;
  const gap = (g.node * 1.45 + g.head) / g.r;

  return (
    <svg width={1920} height={1080} style={{ position: "absolute", inset: 0, opacity }}>
      <g opacity={m}>
        <rect x={PILL.left} y={PILL.top} width={PILL.w} height={PILL.h} rx={PILL.h / 2} fill="#0b2a2e" stroke="rgba(246,247,239,0.35)" strokeWidth={2} />
        <text
          x={PILL.left + 104}
          y={SMALL.cy + 17}
          fontFamily={mono}
          fontWeight={600}
          fontSize={50}
          fill={C.cream}
          transform={`translate(0 ${(1 - Math.min(pop, 1.2)) * 14})`}
        >
          {version}
        </text>
      </g>

      {/* Arrows from each step to the next; the third closes the loop. */}
      {ANGLES.map((a, i) => {
        const from = a + gap * 0.8;
        const to = a + (2 * Math.PI) / 3 - gap;
        const [x1, y1] = at(from);
        const [x2, y2] = at(to);
        const drawn = frame < loopEnd ? interpolate(local, [f(S.nodeAt[i]) + 4, f(S.nodeAt[i]) + 13], [0, 1], clamp) : 1;
        const len = g.r * (to - from);
        // Arrowhead along the tangent at the end of the arc.
        const [tx, ty] = [-Math.sin(to), Math.cos(to)];
        const h = g.head;
        const head = `${x2 + tx * h},${y2 + ty * h} ${x2 - ty * h * 0.6},${y2 + tx * h * 0.6} ${x2 + ty * h * 0.6},${y2 - tx * h * 0.6}`;
        return (
          <g key={i} stroke={C.teal} fill={C.teal} opacity={drawn > 0 ? 1 : 0}>
            <path d={`M${x1} ${y1}A${g.r} ${g.r} 0 0 1 ${x2} ${y2}`} fill="none" strokeWidth={g.stroke} strokeLinecap="round" strokeDasharray={len} strokeDashoffset={len * (1 - drawn)} />
            <polygon points={head} stroke="none" opacity={drawn > 0.95 ? 1 : 0} />
          </g>
        );
      })}

      {ANGLES.map((a, i) => {
        const [x, y] = at(a);
        const p = shown(i);
        const lit = active === i || active === 3;
        const r = g.node * (lit ? 1.3 : 1) * p;
        // Step names sit outside the ring: above the top node, beside the lower two.
        const side = i === 0 ? 0 : i === 1 ? 1 : -1;
        return (
          <g key={i} opacity={p}>
            <circle cx={x} cy={y} r={r} fill={lit ? C.orange : C.teal} />
            <text x={x} y={y + 13} fontFamily={mono} fontWeight={600} fontSize={38} fill={C.darkTeal} textAnchor="middle" opacity={labels}>
              {i + 1}
            </text>
            <text
              x={x + side * 66}
              y={side === 0 ? y - 70 : y + 22}
              fontFamily={sans}
              fontWeight={700}
              fontSize={64}
              fill={C.cream}
              textAnchor={side === 0 ? "middle" : side === 1 ? "start" : "end"}
              opacity={labels}
            >
              {S.steps[i]}
            </text>
          </g>
        );
      })}
    </svg>
  );
};
