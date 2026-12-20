// Where the loop is at a given frame: how many steps it has taken since the first
// design beat (fractional while the ring turns) and which version it is on. The
// header ring, its stage name and the fast-forward tally all read from this.
import { Easing, interpolate } from "remotion";
import { E, f, timeline } from "./config";

const scene = (id: string) => timeline.find((s) => s.id === id)!;
/** The six beats of the two passes, in order; each is one step round the ring. */
const BEATS = ["design1", "tests1", "fuzz1", "design2", "tests2", "fuzz2"].map(scene);
const TURN = 10; // frames the ring takes to turn to the next step
const F = E.forward;
/** Steps taken during the fast-forward: three per version after the first. */
export const EXTRA = 3 * (F.versions.length - 1);

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

/** Fractional steps taken inside the fast-forward at its local frame. */
export const forwardSteps = (local: number) =>
  EXTRA * interpolate(local, [f(F.spinAt), f(F.spinAt) + f(F.spinSeconds)], [0, 1], { ...clamp, easing: Easing.inOut(Easing.quad) });

/**
 * Fast-forward state after `extra` steps. A version begins when its design step
 * comes round, half a step after the previous fuzz step; `phase` is 0 to 1 through
 * that version's three steps.
 */
export const forwardVersion = (extra: number) => {
  const cycles = (extra + 2.5) / 3;
  const index = Math.min(F.versions.length - 1, Math.floor(cycles));
  return { index, phase: extra >= EXTRA ? 1 : cycles - Math.floor(cycles), ...F.versions[index] };
};

/** Steps since the first design beat at a global frame, easing through each turn. */
export const loopSteps = (frame: number) => {
  const fwd = scene("forward");
  if (frame >= fwd.from) return BEATS.length - 1 + forwardSteps(frame - fwd.from);
  let steps = 0;
  BEATS.forEach((b, i) => {
    if (i > 0) steps += interpolate(frame, [b.from, b.from + TURN], [0, 1], { ...clamp, easing: Easing.inOut(Easing.cubic) });
  });
  return steps;
};

/** Version label shown in the header at a global frame. */
export const loopVersion = (frame: number) => {
  const fwd = scene("forward");
  if (frame >= fwd.from) return forwardVersion(forwardSteps(frame - fwd.from)).label;
  return frame < scene("design2").from ? E.loop.versions[0] : E.loop.versions[1];
};
