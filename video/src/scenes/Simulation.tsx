import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { C, E, f } from "../config";
import { HeroReplay } from "../components/HeroReplay";
import { Lines, Reveal } from "../components/Reveal";
import { mono, SAFE, sans } from "../theme";

const S = E.simulation;

// The 3D replay fills the frame; `viewShiftX` in edit.json pushes the model left
// so the text column on the right stays clear.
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

export const Simulation: React.FC<{ frames: number }> = ({ frames }) => {
  const { width, height } = useVideoConfig();
  return (
    <AbsoluteFill
      style={{
        background: `radial-gradient(ellipse 70% 80% at 38% 58%, #15484d 0%, #0b2a2e 55%, #061719 100%)`,
        fontFamily: sans,
        color: C.cream,
      }}
    >
      <AbsoluteFill>
        <HeroReplay spec={S.replay} width={width} height={height} durationInFrames={frames} />
      </AbsoluteFill>

      <Reveal at={2} style={{ position: "absolute", left: SAFE, top: SAFE - 8 }}>
        <div style={{ fontSize: 88, fontWeight: 700, lineHeight: 1.1 }}>{S.headline}</div>
      </Reveal>

      <div
        style={{
          position: "absolute",
          right: SAFE,
          width: COL_W,
          top: 0,
          bottom: 0,
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          paddingTop: 120,
        }}
      >
        <Reveal at={2}>
          <div style={{ fontFamily: mono, fontWeight: 600, fontSize: 150, lineHeight: 1, color: C.orange }}>
            <Counter />
          </div>
          <div style={{ fontSize: 56, fontWeight: 600, lineHeight: 1.2, marginTop: 24 }}>
            <Lines text={S.counter.label} />
          </div>
        </Reveal>
        <div style={{ marginTop: 56, display: "flex", flexDirection: "column", alignItems: "flex-start", gap: 22 }}>
          {S.chips.map((chip, i) => (
            <Reveal key={chip} at={14 + i * 6} dy={16}>
              <div
                style={{
                  border: `3px solid ${C.teal}`,
                  color: C.teal,
                  borderRadius: 999,
                  padding: "8px 30px 10px",
                  fontSize: 48,
                  fontWeight: 600,
                  backgroundColor: "rgba(6, 23, 25, 0.55)",
                }}
              >
                {chip}
              </div>
            </Reveal>
          ))}
        </div>
      </div>
    </AbsoluteFill>
  );
};
