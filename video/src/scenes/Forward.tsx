import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { C, E } from "../config";
import { HeroReplay } from "../components/HeroReplay";
import { Reveal } from "../components/Reveal";
import { EXTRA, forwardSteps, forwardVersion } from "../progress";
import { mono, SAFE, sans } from "../theme";
import { failing, SUB_TOP, Tally, TALLY_TOP } from "./Fuzz";

const S = E.forward;
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

/**
 * The fuzzer beat fast-forwarded through the remaining versions: the tally
 * re-runs once per version with that version's result while the trial total
 * climbs, over the live 3D replay of the final version.
 */
export const Forward: React.FC<{ frames: number }> = ({ frames }) => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const extra = forwardSteps(frame);
  const v = forwardVersion(extra);
  // Each version's trials run during the middle of its turn round the ring.
  const run = interpolate(v.phase, [0.3, 0.8], [0, E.fuzz.total + 3], clamp);
  const total = Math.round((S.counter.to * extra) / EXTRA);
  return (
    <AbsoluteFill style={{ background: "radial-gradient(ellipse 70% 80% at 62% 58%, #15484d 0%, #0b2a2e 55%, #061719 100%)", fontFamily: sans, color: C.cream }}>
      <AbsoluteFill>
        <HeroReplay spec={S.replay} width={width} height={height} durationInFrames={frames} />
      </AbsoluteFill>
      <div style={{ position: "absolute", left: SAFE, top: SUB_TOP, fontSize: 42, fontWeight: 400, lineHeight: 1.2, color: C.teal }}>{E.fuzz.sub}</div>
      <Tally run={run} bad={failing(E.fuzz.total - v.passed)} left={SAFE} top={TALLY_TOP} settled={1} />
      <Reveal at={2} style={{ position: "absolute", right: SAFE, bottom: SAFE - 12, display: "flex", alignItems: "baseline", gap: 26 }}>
        <div style={{ fontFamily: mono, fontWeight: 600, fontSize: 130, lineHeight: 1, color: C.orange }}>{total.toLocaleString("en-US")}</div>
        <div style={{ fontSize: 52, fontWeight: 600, lineHeight: 1.1 }}>{S.counter.label}</div>
      </Reveal>
    </AbsoluteFill>
  );
};
