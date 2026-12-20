import React from "react";
import { AbsoluteFill } from "remotion";
import { C, E } from "../config";
import { Clip } from "../components/Clip";
import { Lines, Reveal } from "../components/Reveal";
import { mono, SAFE, sans } from "../theme";

const S = E.intro;
// Portrait footage at full height: 1080 * 9 / 16.
const CLIP_W = 608;

export const Intro: React.FC<{ frames: number }> = ({ frames }) => (
  <AbsoluteFill style={{ backgroundColor: C.darkTeal, fontFamily: sans }}>
    <div style={{ position: "absolute", top: 0, right: 0, width: CLIP_W, height: "100%" }}>
      <Clip clip={S.clip} frames={frames} pushIn={S.pushIn} origin="40% 55%" />
    </div>
    <div
      style={{
        position: "absolute",
        left: SAFE,
        right: CLIP_W + SAFE,
        top: 0,
        bottom: 0,
        display: "flex",
        flexDirection: "column",
        justifyContent: "center",
        color: C.cream,
      }}
    >
      <Reveal at={3}>
        <div style={{ fontSize: 150, fontWeight: 700, lineHeight: 1.0, letterSpacing: "-0.01em" }}>
          <Lines text={S.headline} />
        </div>
      </Reveal>
      <Reveal at={12}>
        <div style={{ fontSize: 64, fontWeight: 400, lineHeight: 1.3, marginTop: 36, color: C.orange }}>
          <Lines text={S.sub} />
        </div>
      </Reveal>
      <Reveal at={22}>
        <div style={{ fontSize: 44, lineHeight: 1.3, marginTop: 110, borderLeft: `6px solid ${C.teal}`, paddingLeft: 26 }}>
          <div style={{ fontWeight: 600 }}>{S.author}</div>
          <div style={{ fontFamily: mono, fontSize: 38, color: C.teal }}>{S.authorUrl}</div>
        </div>
      </Reveal>
    </div>
  </AbsoluteFill>
);
