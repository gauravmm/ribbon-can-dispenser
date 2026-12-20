import React from "react";
import { AbsoluteFill, interpolate, Sequence, useCurrentFrame } from "remotion";
import { E, SceneId, timeline } from "./config";
import { Failures } from "./scenes/Failures";
import { InUse } from "./scenes/InUse";
import { Intro } from "./scenes/Intro";
import { Outro } from "./scenes/Outro";
import { Screw } from "./scenes/Screw";
import { Simulation } from "./scenes/Simulation";
import { Tests } from "./scenes/Tests";

const SCENES: Record<SceneId, React.FC<{ frames: number }>> = {
  intro: Intro,
  inUse: InUse,
  simulation: Simulation,
  failures: Failures,
  tests: Tests,
  screw: Screw,
  outro: Outro,
};

/** Fades a scene in over its first `frames` frames (0 = hard cut). */
const Enter: React.FC<{ frames: number; children: React.ReactNode }> = ({ frames, children }) => {
  const frame = useCurrentFrame();
  const opacity = frames > 0 ? interpolate(frame, [0, frames], [0, 1], { extrapolateRight: "clamp" }) : 1;
  // isolation keeps z-indexed children inside their own scene during cross-fades.
  return <AbsoluteFill style={{ opacity, isolation: "isolate" }}>{children}</AbsoluteFill>;
};

/**
 * Scenes play back to back at the offsets derived from edit.json. A scene that
 * enters with "fade" is drawn over the previous one, which keeps running for the
 * length of the fade, so the total length is exactly the sum of the durations.
 */
export const Video: React.FC = () => (
  <AbsoluteFill style={{ backgroundColor: "#000" }}>
    {timeline.map((scene, i) => {
      const next = timeline[i + 1];
      const tail = next?.enter === "fade" ? E.transitionFrames : 0;
      const Scene = SCENES[scene.id];
      return (
        <Sequence key={scene.id} name={scene.id} from={scene.from} durationInFrames={scene.frames + tail}>
          <Enter frames={scene.enter === "fade" && i > 0 ? E.transitionFrames : 0}>
            <Scene frames={scene.frames} />
          </Enter>
        </Sequence>
      );
    })}
  </AbsoluteFill>
);
