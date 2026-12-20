import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { C, E, f } from "../config";
import { HeroReplay } from "../components/HeroReplay";
import { Lines, Reveal } from "../components/Reveal";
import { mono, SAFE, sans } from "../theme";

const S = E.forward;
const COL_W = 470;

const Counter: React.FC = () => {
  const frame = useCurrentFrame();
  const at = S.counter.startFrame;
  const t = interpolate(frame, [at, at + f(S.counter.countSeconds)], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });
  return <>{Math.round(S.counter.to * t).toLocaleString("en-US")}</>;
};

/** The loop run to its end: the live 3D replay of the final version and the trial total. */
export const Forward: React.FC<{ frames: number }> = ({ frames }) => {
  const { width, height } = useVideoConfig();
  return (
    <AbsoluteFill style={{ background: "radial-gradient(ellipse 70% 80% at 38% 58%, #15484d 0%, #0b2a2e 55%, #061719 100%)", fontFamily: sans, color: C.cream }}>
      <AbsoluteFill>
        <HeroReplay spec={S.replay} width={width} height={height} durationInFrames={frames} />
      </AbsoluteFill>
      <Reveal at={2} style={{ position: "absolute", left: SAFE, top: SAFE - 8 }}>
        <div style={{ fontSize: 88, fontWeight: 700, lineHeight: 1.1 }}>{S.title}</div>
      </Reveal>
      <div style={{ position: "absolute", right: SAFE, width: COL_W, top: 0, bottom: 0, display: "flex", flexDirection: "column", justifyContent: "center", paddingTop: 80 }}>
        <Reveal at={4}>
          <div style={{ fontFamily: mono, fontWeight: 600, fontSize: 150, lineHeight: 1, color: C.orange }}>
            <Counter />
          </div>
          <div style={{ fontSize: 60, fontWeight: 600, lineHeight: 1.2, marginTop: 24 }}>
            <Lines text={S.counter.label} />
          </div>
        </Reveal>
      </div>
    </AbsoluteFill>
  );
};
