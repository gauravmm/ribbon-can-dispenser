// Typed access to edit.json, the single place for copy, timings and colours.
import edit from "./edit.json";

export type SourceId = keyof typeof edit.sources;
export type ClipSpec = { source: string; in: number; rate: number };
export type SceneId = (typeof edit.scenes)[number]["id"];

export const E = edit;
export const C = edit.colors;
export const FPS = edit.fps;

/** Seconds to whole frames. */
export const f = (seconds: number) => Math.round(seconds * FPS);

/** Public path of a source after `npm run prep`. */
export const sourcePath = (id: string) => {
  const s = (edit.sources as Record<string, { to: string }>)[id];
  if (!s) throw new Error(`Unknown source "${id}" in edit.json`);
  return s.to;
};

/** Scene start frames and lengths derived from the durations, in order. */
export const timeline = (() => {
  let at = 0;
  return edit.scenes.map((s) => {
    const entry = { ...s, from: at, frames: f(s.seconds) };
    at += entry.frames;
    return entry;
  });
})();

export const totalFrames = timeline.reduce((n, s) => n + s.frames, 0);
