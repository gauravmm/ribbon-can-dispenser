import React from "react";
import { Composition } from "remotion";
import { E, totalFrames } from "./config";
import { Video } from "./Video";

export const Root: React.FC = () => (
  <Composition
    id="Ribbon"
    component={Video}
    durationInFrames={totalFrames}
    fps={E.fps}
    width={E.width}
    height={E.height}
  />
);
