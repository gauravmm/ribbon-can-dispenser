import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from "remotion";
import { C, E, f } from "../config";
import { Chip } from "../components/Chip";
import { heel, heelPath, lowerZ, MM, Profile, px, py, upperZ } from "../components/Profile";
import { Reveal } from "../components/Reveal";
import { CARRY_IN, FREEZE_AT, PLAY_AT, THUMB, WedgeFrame } from "../components/WedgeFrame";
import { mono, SAFE, sans } from "../theme";

const S = E.design;
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const NOTE_TOP = 218;

/** Mono line typed out behind a prompt mark. */
const Typed: React.FC<{ text: string; at: number }> = ({ text, at }) => {
  const frame = useCurrentFrame();
  const n = Math.round(interpolate(frame, [at, at + text.length * 0.8], [0, text.length], clamp));
  const caret = n < text.length || Math.floor(frame / 8) % 2 === 0;
  return (
    <div style={{ fontFamily: mono, fontWeight: 600, fontSize: 52, lineHeight: 1.1, whiteSpace: "pre" }}>
      <span style={{ color: C.rust }}>› </span>
      {text.slice(0, n)}
      <span style={{ opacity: caret ? 1 : 0, color: C.rust }}>▌</span>
    </div>
  );
};

/** Rust line along a track surface, drawn from (x1,z1) to (x2,z2) in mm, with its angle chip above. */
const Slope: React.FC<{ from: [number, number]; to: [number, number]; chip: [number, number]; text: string; at: number }> = ({ from, to, chip, text, at }) => {
  const frame = useCurrentFrame();
  const p = interpolate(frame, [f(at), f(at) + 12], [0, 1], { ...clamp, easing: Easing.out(Easing.cubic) });
  const [x1, y1, x2, y2] = [px(from[0]), py(from[1]), px(to[0]), py(to[1])];
  // Foot of the leader: the point of the line below the chip.
  const t = (chip[0] - from[0]) / (to[0] - from[0]);
  const foot = py(from[1] + (to[1] - from[1]) * t);
  return (
    <g>
      <line x1={x1} y1={y1} x2={x1 + (x2 - x1) * p} y2={y1 + (y2 - y1) * p} stroke={C.rust} strokeWidth={8} strokeLinecap="round" />
      <line x1={px(chip[0])} y1={py(chip[1]) + 32} x2={px(chip[0])} y2={foot} stroke={C.rust} strokeWidth={3} opacity={p} />
      <Chip x={px(chip[0])} y={py(chip[1])} text={text} p={p} />
    </g>
  );
};

export const Design: React.FC<{ frames: number; pass: number }> = ({ pass }) => {
  const frame = useCurrentFrame();
  const P = S.passes[pass];
  const morph = "morphAt" in P ? interpolate(frame, [f(P.morphAt as number), f(P.morphAt as number) + 22], [0, 1], { ...clamp, easing: Easing.inOut(Easing.cubic) }) : 0;
  const heelDeg = S.lowerDeg + (S.heelDeg - S.lowerDeg) * morph;
  const k = heel(heelDeg);
  const flat = heel(S.lowerDeg);

  return (
    <AbsoluteFill style={{ backgroundColor: C.cream, fontFamily: sans, color: C.darkTeal }}>
      <svg width={1920} height={1080} style={{ position: "absolute", inset: 0 }}>
        <defs>
          <pattern id="designGrid" width={28} height={28} patternUnits="userSpaceOnUse">
            <path d="M28 0H0V28" stroke={C.grid} fill="none" strokeWidth={1.5} />
          </pattern>
        </defs>
        <rect x={0} y={310} width={1920} height={770} fill="url(#designGrid)" />
        <Profile heelDeg={heelDeg}>
          {/* The previous heel stays as a dashed ghost once the new one lifts away. */}
          {pass > 0 && <path d={heelPath(S.lowerDeg)} fill="none" stroke={C.rust} strokeWidth={1.3} strokeDasharray="4 3" opacity={morph} />}
        </Profile>
        {pass === 0 ? (
          <>
            <Slope from={[34.1, 4]} to={[flat.tx, flat.tz]} chip={[200, lowerZ(200) + 24]} text={P.chips[0].text} at={P.chips[0].at} />
            <Slope from={[350, upperZ(350)]} to={[34, upperZ(34)]} chip={[200, upperZ(200) + 24]} text={P.chips[1].text} at={P.chips[1].at} />
          </>
        ) : (
          <g opacity={morph}>
            <line x1={px(MM.ramp)} y1={py(k.z0)} x2={px(k.tx)} y2={py(k.tz)} stroke={C.rust} strokeWidth={9} strokeLinecap="round" />
            <line x1={px(332)} y1={py(60) + 32} x2={px((MM.ramp + k.tx) / 2)} y2={py((k.z0 + k.tz) / 2) - 8} stroke={C.rust} strokeWidth={3} />
          </g>
        )}
        {pass > 0 && <Chip x={px(332)} y={py(60)} text={P.chips[0].text} p={interpolate(frame, [f(P.chips[0].at), f(P.chips[0].at) + 10], [0, 1], clamp)} />}
      </svg>

      {/* The failure that prompted this version; Carry lands it here. */}
      {pass > 0 && frame >= CARRY_IN && <WedgeFrame rect={THUMB} local={FREEZE_AT - PLAY_AT} tag={1} />}

      <Reveal at={2} style={{ position: "absolute", left: SAFE, top: SAFE - 8 }}>
        <div style={{ fontSize: 88, fontWeight: 700, lineHeight: 1.1 }}>{S.title}</div>
      </Reveal>
      <div style={{ position: "absolute", left: SAFE, top: NOTE_TOP }}>
        <Typed text={P.note} at={8} />
      </div>
    </AbsoluteFill>
  );
};
