// The loop ring. It introduces the three steps full-size in the "loop" scene, then
// shrinks into a header that stays above every beat: the ring turns one step per
// beat so the current step sits on top, its name is spelled out beside it and the
// version is at the right. In "forward" it spins through the remaining versions.
import React from "react";
import { Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { C, E, f, timeline } from "../config";
import { forwardSteps, EXTRA, loopSteps, loopVersion } from "../progress";
import { mono, sans } from "../theme";

const S = E.loop;
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const scene = (id: string) => timeline.find((s) => s.id === id)!;

const PILL = { left: 72, top: 58, w: 1140, h: 152 };
const BIG = { cx: 960, cy: 600, r: 230, node: 32, stroke: 6, head: 18 };
const SMALL = { cx: PILL.left + 78, cy: PILL.top + PILL.h / 2, r: 48, node: 10, stroke: 5, head: 9 };
const THIRD = (2 * Math.PI) / 3;

export const LoopBadge: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const loop = scene("loop");
  const fwd = scene("forward");
  const end = fwd.from + fwd.frames;
  if (frame < loop.from || frame >= end) return null;

  const local = frame - loop.from;
  const loopEnd = loop.from + loop.frames;
  const intro = frame < loopEnd;
  // 0 = full-size ring, 1 = header.
  const m = interpolate(frame, [loopEnd - 6, loopEnd + 6], [0, 1], { ...clamp, easing: Easing.inOut(Easing.cubic) });
  const mix = (a: number, b: number) => a + (b - a) * m;
  const g = { cx: mix(BIG.cx, SMALL.cx), cy: mix(BIG.cy, SMALL.cy), r: mix(BIG.r, SMALL.r), node: mix(BIG.node, SMALL.node), stroke: mix(BIG.stroke, SMALL.stroke), head: mix(BIG.head, SMALL.head) };
  const opacity = interpolate(local, [0, 6], [0, 1], clamp) * interpolate(frame, [end - E.transitionFrames, end], [1, 0], clamp);
  const labels = 1 - interpolate(m, [0, 0.25], [0, 1], clamp);

  // The ring turns back one third per step, which brings the next node to the top.
  const steps = intro ? 0 : loopSteps(frame);
  const nearest = Math.round(steps);
  const drift = steps - nearest; // -0.5 to 0.5 while the ring is between steps
  const stage = ((nearest % 3) + 3) % 3;
  const active = intro ? S.nodeAt.reduce((k, at, i) => (local >= f(at) ? i : k), -1) : stage;
  const version = loopVersion(frame);
  const fl = frame - fwd.from;
  const spinning = fl >= 0 && forwardSteps(fl) > 0 && forwardSteps(fl) < EXTRA;
  const changed = [scene("design2").from, fwd.from + f(E.forward.spinAt) + f(E.forward.spinSeconds)].filter((c) => frame >= c).pop() ?? -100;
  const pop = spring({ frame: frame - changed, fps, config: { damping: 12 }, durationInFrames: 14 });

  const shown = (i: number) => (intro ? spring({ frame: local - f(S.nodeAt[i]), fps, config: { damping: 200 }, durationInFrames: 10 }) : 1);
  const angle = (i: number) => -Math.PI / 2 + (i - steps) * THIRD;
  const at = (a: number) => [g.cx + g.r * Math.cos(a), g.cy + g.r * Math.sin(a)] as const;
  const gap = (g.node * 1.45 + g.head) / g.r;
  // The stage name and number slide up and out as the ring leaves a step, and the next slide in.
  const textOpacity = m ** 3 * (1 - (2 * Math.abs(drift)) ** 3);
  const textY = -drift * 60;

  return (
    <svg width={1920} height={1080} style={{ position: "absolute", inset: 0, opacity }}>
      <g opacity={m}>
        <rect x={PILL.left} y={PILL.top} width={PILL.w} height={PILL.h} rx={PILL.h / 2} fill="#0b2a2e" stroke="rgba(246,247,239,0.35)" strokeWidth={2} />
        <text x={PILL.left + PILL.w - 48} y={SMALL.cy + 23} fontFamily={mono} fontWeight={600} fontSize={66} fill={C.orange} textAnchor="end" transform={`translate(0 ${(1 - Math.min(pop, 1.2)) * 14})`}>
          {version}
        </text>
        {/* Fast-forward mark while the ring spins through the later versions. */}
        <path d="M0 -17L22 0L0 17ZM24 -17L46 0L24 17Z" fill={C.teal} transform={`translate(${PILL.left + PILL.w - 250} ${SMALL.cy})`} opacity={spinning ? 1 : 0} />
      </g>
      <g opacity={textOpacity} transform={`translate(0 ${textY})`}>
        <text x={SMALL.cx} y={SMALL.cy + 15} fontFamily={mono} fontWeight={600} fontSize={44} fill={C.cream} textAnchor="middle">
          {stage + 1}
        </text>
        <text x={PILL.left + 166} y={SMALL.cy + 27} fontFamily={sans} fontWeight={700} fontSize={76} fill={C.cream}>
          {S.steps[stage]}
        </text>
      </g>

      {/* Arrows from each step to the next; the third closes the loop. */}
      {[0, 1, 2].map((i) => {
        const from = angle(i) + gap * 0.8;
        const to = angle(i) + THIRD - gap;
        const [x1, y1] = at(from);
        const [x2, y2] = at(to);
        const drawn = intro ? interpolate(local, [f(S.nodeAt[i]) + 4, f(S.nodeAt[i]) + 13], [0, 1], clamp) : 1;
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

      {[0, 1, 2].map((i) => {
        const [x, y] = at(angle(i));
        const p = shown(i);
        const lit = active === i;
        // Step names sit outside the full-size ring: above the top node, beside the lower two.
        const side = i === 0 ? 0 : i === 1 ? 1 : -1;
        return (
          <g key={i} opacity={p}>
            <circle cx={x} cy={y} r={g.node * (lit ? 1.5 - 0.2 * (1 - m) : 1) * p} fill={lit ? C.orange : C.teal} />
            <text x={x} y={y + 13} fontFamily={mono} fontWeight={600} fontSize={38} fill={C.darkTeal} textAnchor="middle" opacity={labels}>
              {i + 1}
            </text>
            <text x={x + side * 66} y={side === 0 ? y - 70 : y + 22} fontFamily={sans} fontWeight={700} fontSize={64} fill={C.cream} textAnchor={side === 0 ? "middle" : side === 1 ? "start" : "end"} opacity={labels}>
              {S.steps[i]}
            </text>
          </g>
        );
      })}
    </svg>
  );
};
