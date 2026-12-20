import React from "react";
import { AbsoluteFill, Easing, interpolate, Sequence, useCurrentFrame, useVideoConfig } from "remotion";
import { E, timeline } from "./config";
import { LoopBadge } from "./components/LoopBadge";
import { Carry } from "./components/WedgeFrame";
import { Check } from "./scenes/Check";
import { Design } from "./scenes/Design";
import { Forward } from "./scenes/Forward";
import { Fuzz } from "./scenes/Fuzz";
import { InUse } from "./scenes/InUse";
import { Intro } from "./scenes/Intro";
import { LoopCard } from "./scenes/LoopCard";
import { Outro } from "./scenes/Outro";

type Scene = React.FC<{ frames: number }>;

// The loop runs twice: pass 1 is v8, pass 2 is v9 with the steeper heel.
const SCENES: Record<string, Scene> = {
  intro: Intro,
  inUse: InUse,
  loop: LoopCard,
  design1: (p) => <Design {...p} pass={0} />,
  tests1: (p) => <Check {...p} heelDeg={E.design.lowerDeg} />,
  fuzz1: (p) => <Fuzz {...p} pass={0} />,
  design2: (p) => <Design {...p} pass={1} />,
  tests2: (p) => <Check {...p} heelDeg={E.design.heelDeg} />,
  fuzz2: (p) => <Fuzz {...p} pass={1} />,
  forward: Forward,
  outro: Outro,
};

// "push" slides the next step in from the right; "pushBack" from the left, for the return to design.
const DIR: Record<string, number> = { push: 1, pushBack: -1 };
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const ease = Easing.inOut(Easing.cubic);

/** Applies a scene's entry and, during its tail, the exit that matches the next scene's entry. */
const Slot: React.FC<{ enter: string; exit: string; frames: number; children: React.ReactNode }> = ({ enter, exit, frames, children }) => {
  const frame = useCurrentFrame();
  const { width } = useVideoConfig();
  const T = E.transitionFrames;
  const opacity = enter === "fade" ? interpolate(frame, [0, T], [0, 1], clamp) : 1;
  const x =
    (DIR[enter] ?? 0) * width * (1 - interpolate(frame, [0, T], [0, 1], { ...clamp, easing: ease })) -
    (DIR[exit] ?? 0) * width * interpolate(frame, [frames, frames + T], [0, 1], { ...clamp, easing: ease });
  // isolation keeps z-indexed children inside their own scene during transitions.
  return <AbsoluteFill style={{ opacity, transform: `translateX(${x}px)`, isolation: "isolate" }}>{children}</AbsoluteFill>;
};

/**
 * Scenes play back to back at the offsets derived from edit.json. A scene that
 * does not enter with "cut" overlaps the previous one, which keeps running for
 * the length of the transition, so the total length is exactly the sum of the durations.
 */
export const Video: React.FC = () => (
  <AbsoluteFill style={{ backgroundColor: "#000" }}>
    {timeline.map((scene, i) => {
      const next = timeline[i + 1];
      const exit = next && next.enter !== "cut" ? next.enter : "cut";
      const Body = SCENES[scene.id];
      return (
        <Sequence key={scene.id} name={scene.id} from={scene.from} durationInFrames={scene.frames + (exit === "cut" ? 0 : E.transitionFrames)}>
          <Slot enter={i > 0 ? scene.enter : "cut"} exit={exit} frames={scene.frames}>
            <Body frames={scene.frames} />
          </Slot>
        </Sequence>
      );
    })}
    <Carry />
    <LoopBadge />
  </AbsoluteFill>
);
