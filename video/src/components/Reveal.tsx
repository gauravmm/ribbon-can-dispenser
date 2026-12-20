import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";

/**
 * Slides and fades children in at frame `at` (relative to the enclosing
 * Sequence) and, if `until` is set, fades them out over `outFrames` ending there.
 */
export const Reveal: React.FC<{
  at?: number;
  until?: number;
  dy?: number;
  outFrames?: number;
  dur?: number;
  style?: React.CSSProperties;
  children: React.ReactNode;
}> = ({ at = 0, until, dy = 28, outFrames = 6, dur = 16, style, children }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = spring({ frame: frame - at, fps, config: { damping: 200 }, durationInFrames: dur });
  const out =
    until === undefined
      ? 1
      : interpolate(frame, [until - outFrames, until], [1, 0], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        });
  return (
    <div style={{ ...style, opacity: p * out, transform: `translateY(${(1 - p) * dy}px)` }}>
      {children}
    </div>
  );
};

/** Renders "\n" in copy strings as line breaks. */
export const Lines: React.FC<{ text: string }> = ({ text }) => (
  <>
    {text.split("\n").map((line, i) => (
      <React.Fragment key={i}>
        {i > 0 && <br />}
        {line}
      </React.Fragment>
    ))}
  </>
);
