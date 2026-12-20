import React from "react";
import { AbsoluteFill, OffthreadVideo, staticFile, useCurrentFrame } from "remotion";
import { ClipSpec, f, sourcePath } from "../config";

/**
 * A muted footage clip filling its parent. `in` is the source time in seconds,
 * `rate` the playback speed. `pushIn` is the extra scale reached after
 * `frames` frames (a slow push-in toward `origin`).
 */
export const Clip: React.FC<{
  clip: ClipSpec;
  frames: number;
  pushIn?: number;
  origin?: string;
  fit?: "cover" | "contain";
}> = ({ clip, frames, pushIn = 0, origin = "50% 50%", fit = "cover" }) => {
  const frame = useCurrentFrame();
  const scale = 1 + (pushIn * Math.min(frame, frames)) / frames;
  return (
    <AbsoluteFill style={{ overflow: "hidden" }}>
      <OffthreadVideo
        src={staticFile(sourcePath(clip.source))}
        trimBefore={f(clip.in)}
        playbackRate={clip.rate}
        muted
        style={{
          width: "100%",
          height: "100%",
          objectFit: fit,
          transform: `scale(${scale})`,
          transformOrigin: origin,
        }}
      />
    </AbsoluteFill>
  );
};
