import React from "react";
import { AbsoluteFill, Img, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { C, E, f, sourcePath } from "../config";
import { Reveal } from "../components/Reveal";
import { mono, SAFE, sans } from "../theme";

const S = E.tests;

// Left ~60%: a 2x2 grid of the 640x360 test cards, the last cell holding the check count.
// Right: the test categories.
const CARD_W = 540;
const CARD_H = Math.round((CARD_W * 360) / 640);
const GAP = 28;
const GRID_TOP = 248;
const LIST_LEFT = SAFE + 2 * CARD_W + GAP + 60;

const cell = (i: number) => ({
  left: SAFE + (i % 2) * (CARD_W + GAP),
  top: GRID_TOP + Math.floor(i / 2) * (CARD_H + GAP),
  width: CARD_W,
  height: CARD_H,
});

const Card: React.FC<{ id: string; index: number }> = ({ id, index }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = spring({ frame: frame - 4 - index * S.staggerFrames, fps, config: { damping: 200 }, durationInFrames: 18 });
  return (
    <div
      style={{
        position: "absolute",
        ...cell(index),
        opacity: p,
        transform: `translateY(${(1 - p) * 30}px)`,
        outline: `2px solid ${C.darkTeal}`,
        backgroundColor: C.cream,
      }}
    >
      <Img src={staticFile(sourcePath(id))} style={{ width: "100%", height: "100%", display: "block" }} />
    </div>
  );
};

export const Tests: React.FC<{ frames: number }> = () => (
  <AbsoluteFill style={{ backgroundColor: C.cream, fontFamily: sans, color: C.darkTeal }}>
    <Reveal at={2} style={{ position: "absolute", left: SAFE, top: SAFE - 8 }}>
      <div style={{ fontSize: 88, fontWeight: 700, lineHeight: 1.1 }}>{S.headline}</div>
    </Reveal>
    {S.cards.map((id, i) => (
      <Card key={id} id={id} index={i} />
    ))}
    <Reveal at={4 + S.cards.length * S.staggerFrames} style={{ position: "absolute", ...cell(S.cards.length) }}>
      <div
        style={{
          height: "100%",
          backgroundColor: C.darkTeal,
          color: C.cream,
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          alignItems: "center",
        }}
      >
        <div style={{ fontFamily: mono, fontWeight: 600, fontSize: 180, lineHeight: 1, color: C.orange }}>{S.count}</div>
        <div style={{ fontSize: 60, fontWeight: 700, lineHeight: 1.1, marginTop: 8 }}>{S.countLabel}</div>
      </div>
    </Reveal>
    <div
      style={{
        position: "absolute",
        left: LIST_LEFT,
        right: SAFE,
        top: GRID_TOP - 6,
        display: "flex",
        flexDirection: "column",
        gap: 20,
      }}
    >
      {S.categories.map((c, i) => (
        <Reveal key={c.word} at={f(S.categoriesAt) + i * S.categoryStaggerFrames} dy={18}>
          <div style={{ borderTop: `3px solid ${C.darkTeal}`, paddingTop: 8 }}>
            <div style={{ fontSize: 46, fontWeight: 700, lineHeight: 1.1 }}>{c.word}</div>
            <div style={{ fontSize: 40, fontWeight: 400, lineHeight: 1.18, marginTop: 4 }}>{c.text}</div>
          </div>
        </Reveal>
      ))}
    </div>
  </AbsoluteFill>
);
