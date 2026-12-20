import React from "react";
import { AbsoluteFill } from "remotion";
import { C } from "../config";

/** Backdrop for the full-size loop ring, which LoopBadge draws above the scenes. */
export const LoopCard: React.FC<{ frames: number }> = () => <AbsoluteFill style={{ backgroundColor: C.darkTeal }} />;
