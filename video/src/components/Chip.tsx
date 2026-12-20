import React from "react";
import { C } from "../config";
import { mono } from "../theme";

/** Mono label chip centred on (x, y); `p` is its reveal progress. */
export const Chip: React.FC<{ x: number; y: number; text: string; p: number; color?: string }> = ({ x, y, text, p, color = C.rust }) => {
  const w = text.length * 25 + 32;
  return (
    <g opacity={p} transform={`translate(0 ${(1 - p) * 10})`}>
      <rect x={x - w / 2} y={y - 32} width={w} height={64} rx={8} fill={C.cream} stroke={color} strokeWidth={3} />
      <text x={x} y={y + 14} fontFamily={mono} fontWeight={600} fontSize={40} fill={color} textAnchor="middle">
        {text}
      </text>
    </g>
  );
};
