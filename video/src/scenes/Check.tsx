import React from "react";
import { AbsoluteFill, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { C, E } from "../config";
import { cans, MM, Profile } from "../components/Profile";
import { Reveal } from "../components/Reveal";
import { SAFE, sans } from "../theme";

const S = E.tests;

/**
 * The geometry check these versions ran: thirteen reference cans are placed on
 * the tracks and the model is inspected for interference. The cans drop into
 * place in order, then the checks tick. `heelDeg` is the version's heel.
 */
export const Check: React.FC<{ frames: number; heelDeg: number }> = ({ frames, heelDeg }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const all = cans(heelDeg);
  // Cans fill the first 45% of the beat; the ticks follow.
  const fill = frames * 0.45;
  const tickAt = (i: number) => Math.round(fill + 2 + i * 4);

  return (
    <AbsoluteFill style={{ backgroundColor: C.cream, fontFamily: sans, color: C.darkTeal }}>
      <svg width={1920} height={1080} style={{ position: "absolute", inset: 0 }}>
        <defs>
          <pattern id="checkGrid" width={28} height={28} patternUnits="userSpaceOnUse">
            <path d="M28 0H0V28" stroke={C.grid} fill="none" strokeWidth={1.5} />
          </pattern>
        </defs>
        <rect x={0} y={310} width={1920} height={770} fill="url(#checkGrid)" />
        <Profile heelDeg={heelDeg}>
          {all.map(([x, z], i) => {
            const p = spring({ frame: frame - 3 - (i / all.length) * fill, fps, config: { damping: 200 }, durationInFrames: 8 });
            return (
              <g key={i} transform={`translate(${x} ${z + (1 - p) * 10})`} opacity={p} stroke="#34776e" strokeWidth={1.2}>
                <circle r={MM.can} fill="#d6ebe0" />
                <circle r={24.5} strokeWidth={0.7} fill="none" />
              </g>
            );
          })}
        </Profile>
      </svg>

      <Reveal at={2} style={{ position: "absolute", left: SAFE, top: SAFE - 8 }}>
        <div style={{ fontSize: 88, fontWeight: 700, lineHeight: 1.1 }}>{S.title}</div>
      </Reveal>
      <div style={{ position: "absolute", left: SAFE, top: 214, display: "flex", gap: 64 }}>
        {S.checks.map((text, i) => {
          const tick = spring({ frame: frame - tickAt(i), fps, config: { damping: 200 }, durationInFrames: 8 });
          return (
            <div key={text} style={{ display: "flex", alignItems: "center", gap: 20, opacity: 0.35 + 0.65 * tick }}>
              <div style={{ width: 56, height: 56, border: `4px solid ${C.darkTeal}`, backgroundColor: tick > 0.5 ? C.darkTeal : "transparent", transform: `scale(${0.85 + 0.15 * tick})` }}>
                <svg width={48} height={48} viewBox="0 0 52 52" style={{ display: "block" }}>
                  <path d="M11 27L22 38L41 15" fill="none" stroke={C.cream} strokeWidth={7} strokeLinecap="round" strokeLinejoin="round" strokeDasharray={50} strokeDashoffset={50 * (1 - tick)} />
                </svg>
              </div>
              <div style={{ fontSize: 48, fontWeight: 600, lineHeight: 1.1 }}>{text}</div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
