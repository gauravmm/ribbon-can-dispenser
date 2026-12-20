import React from "react";
import { AbsoluteFill } from "remotion";
import { C, E, f } from "../config";
import { Clip } from "../components/Clip";
import { Lines, Reveal } from "../components/Reveal";
import { SAFE, sans } from "../theme";

const S = E.inUse;

export const InUse: React.FC<{ frames: number }> = ({ frames }) => (
  <AbsoluteFill style={{ fontFamily: sans }}>
    <Clip clip={S.clip} frames={frames} pushIn={S.pushIn} origin="35% 45%" />
    {(S.captions as { at: number; until?: number; text: string }[]).map((c, i) => (
      <Reveal
        key={i}
        at={f(c.at)}
        // A caption without `until` stays to the end of the scene.
        until={c.until === undefined ? undefined : f(c.until)}
        dy={16}
        style={{ position: "absolute", left: SAFE, bottom: SAFE }}
      >
        <div
          style={{
            backgroundColor: C.darkTeal,
            color: C.cream,
            borderLeft: `8px solid ${C.orange}`,
            padding: "18px 34px 20px 28px",
            fontSize: 56,
            fontWeight: 600,
            lineHeight: 1.2,
          }}
        >
          <Lines text={c.text} />
        </div>
      </Reveal>
    ))}
  </AbsoluteFill>
);
