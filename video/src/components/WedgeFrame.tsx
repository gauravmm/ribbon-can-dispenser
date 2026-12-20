// The v8 failure replay, shown in three places: playing in the fuzz beat, shrinking
// across the cut back to "design" (Carry, drawn above both scenes) and resting as a
// thumbnail beside the profile. All three draw the same crop, so the hand-offs are seamless.
import React from "react";
import { AbsoluteFill, Easing, Freeze, interpolate, OffthreadVideo, staticFile, useCurrentFrame } from "remotion";
import { C, E, f, FPS, sourcePath, timeline } from "../config";
import { mono } from "../theme";

const R = E.fuzz.replay;
const SRC_FPS = 24;
const SRC_W = 768;
const SRC_H = 432;

export type Rect = { left: number; top: number; width: number; height: number };
/** Replay box in the fuzz beat and the thumbnail in the second design beat (canvas px). */
export const BOX: Rect = { left: 760, top: 300, width: 1064, height: 598 };
export const THUMB: Rect = { left: 880, top: 600, width: 320, height: 180 };
/** The carry starts this many frames before the fuzz beat ends and lands this many into the design beat. */
export const CARRY_OUT = 12;
export const CARRY_IN = 18;

/** Fuzz-beat frame at which playback starts, and at which it reaches the failure and freezes. */
export const PLAY_AT = f(R.start);
export const FREEZE_AT = PLAY_AT + Math.round(((R.freeze - R.in) / SRC_FPS / R.rate) * FPS);

/** `local` is the playback frame since PLAY_AT (clamped); `tag` fades the failure tag in. */
export const WedgeFrame: React.FC<{ rect: Rect; local: number; tag: number; dim?: number }> = ({ rect, local, tag, dim = 1 }) => {
  const [cx, cy, cw] = R.crop;
  const scale = rect.width / cw;
  const [mx, my, mw, mh] = R.hudMask;
  const frozen = local >= FREEZE_AT - PLAY_AT;
  const tagSize = Math.max(26, Math.min(34, rect.width / 18));
  return (
    <div
      style={{
        position: "absolute",
        ...rect,
        overflow: "hidden",
        backgroundColor: "#000",
        outline: `${frozen ? 5 : 2}px solid ${frozen ? C.orange : "rgba(246,247,239,0.3)"}`,
      }}
    >
      <div style={{ position: "absolute", left: -cx * scale, top: -cy * scale, width: SRC_W * scale, height: SRC_H * scale, opacity: dim }}>
        <Freeze frame={Math.min(Math.max(local, 0), FREEZE_AT - PLAY_AT)}>
          <OffthreadVideo
            src={staticFile(sourcePath(R.source))}
            trimBefore={Math.round((R.in / SRC_FPS) * FPS)}
            playbackRate={R.rate}
            muted
            style={{ width: "100%", height: "100%", display: "block" }}
          />
        </Freeze>
        {/* Hides the replay's own case/time readout. */}
        <div style={{ position: "absolute", left: mx * scale, top: my * scale, width: mw * scale, height: mh * scale, backgroundColor: "#000" }} />
      </div>
      <AbsoluteFill style={{ backgroundColor: C.rust, opacity: 0.12 * tag }} />
      <div
        style={{
          position: "absolute",
          left: tagSize / 2,
          top: tagSize / 2,
          opacity: tag,
          transform: `scale(${0.8 + 0.2 * tag})`,
          transformOrigin: "0% 0%",
          backgroundColor: C.rust,
          color: C.cream,
          fontFamily: mono,
          fontWeight: 600,
          fontSize: tagSize,
          letterSpacing: "0.06em",
          padding: "3px 14px 5px",
          whiteSpace: "nowrap",
        }}
      >
        ✗ {R.tag.toUpperCase()}
      </div>
    </div>
  );
};

const scene = (id: string) => timeline.find((s) => s.id === id)!;

/** The frozen failure travelling from the fuzz box to its place beside the next design. */
export const Carry: React.FC = () => {
  const frame = useCurrentFrame();
  const fuzz = scene("fuzz1");
  const from = fuzz.from + fuzz.frames - CARRY_OUT;
  const to = fuzz.from + fuzz.frames + CARRY_IN;
  if (frame < from || frame >= to) return null;
  const t = interpolate(frame, [from, to], [0, 1], { easing: Easing.inOut(Easing.cubic) });
  const mix = (a: number, b: number) => a + (b - a) * t;
  const rect = {
    left: mix(BOX.left, THUMB.left),
    top: mix(BOX.top, THUMB.top),
    width: mix(BOX.width, THUMB.width),
    height: mix(BOX.height, THUMB.height),
  };
  return <WedgeFrame rect={rect} local={FREEZE_AT - PLAY_AT} tag={1} />;
};
