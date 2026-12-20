import React from "react";
import { AbsoluteFill } from "remotion";
import { C, E } from "../config";
import { Clip } from "../components/Clip";
import { Reveal } from "../components/Reveal";
import { mono, sans } from "../theme";

const S = E.outro;

export const Outro: React.FC<{ frames: number }> = ({ frames }) => (
  <AbsoluteFill style={{ fontFamily: sans }}>
    <Clip clip={S.clip} frames={frames} pushIn={0.03} />
    <AbsoluteFill style={{ backgroundColor: C.darkTeal, opacity: S.scrim }} />
    <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", textAlign: "center" }}>
      <Reveal at={2}>
        <div style={{ color: C.cream, fontSize: 140, fontWeight: 700, lineHeight: 1.05 }}>{S.headline}</div>
      </Reveal>
      <Reveal at={6}>
        <div style={{ color: C.orange, fontSize: 56, fontWeight: 600, marginTop: 24 }}>{S.sub}</div>
      </Reveal>
      <Reveal at={10}>
        <div style={{ color: C.teal, fontFamily: mono, fontWeight: 500, fontSize: 46, marginTop: 30 }}>{S.url}</div>
      </Reveal>
    </AbsoluteFill>
  </AbsoluteFill>
);
