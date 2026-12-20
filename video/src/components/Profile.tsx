// Side profile of the v8/v9 rack in assembly millimetres (X along the depth, Z up),
// from revision8/build.py. v8 and v9 differ only in the heel: v9 kinks the lower
// track at x = 356 mm into an 11.5° ramp. `heelDeg` between the two morphs it.
import React from "react";
import { E } from "../config";

const rad = (d: number) => (d * Math.PI) / 180;
const A = rad(E.design.lowerDeg);
const U = rad(E.design.upperDeg);

export const MM = {
  can: 29, // can radius
  front: 33, // centre of the pickup can
  ramp: 356, // where the v9 heel starts
  wall: 414, // inner face of the rear wall
  fillet: 32.5,
  nose: 350, // end of the upper track
  top: 123.03, // centre height of the upper can at the nose
};

/** Running surface of the lower track before the heel. */
export const lowerZ = (x: number) => 4 + MM.can - MM.can / Math.cos(A) + (x - MM.front) * Math.tan(A);
/** Running surface of the upper track. */
export const upperZ = (x: number) => MM.top - MM.can / Math.cos(U) + (MM.nose - x) * Math.tan(U);

/** Heel line from the ramp start to its tangent point with the swept rear fillet. */
export const heel = (heelDeg: number) => {
  const h = rad(heelDeg);
  const z0 = lowerZ(MM.ramp);
  const xc = MM.wall - MM.fillet;
  const zc = z0 + (xc - MM.ramp) * Math.tan(h) + MM.fillet / Math.cos(h);
  return { h, z0, tx: xc + MM.fillet * Math.sin(h), tz: zc - MM.fillet * Math.cos(h), zc };
};

const n = (v: number) => v.toFixed(2);

/** Lower track, heel and rear wall as one closed outline (y-up millimetres). */
export const bodyPath = (heelDeg: number) => {
  const k = heel(heelDeg);
  return `M0 0V25.5H4V4H34.1L${MM.ramp} ${n(k.z0)}L${n(k.tx)} ${n(k.tz)}A32.5 32.5 0 0 1 414 ${n(k.zc)}V130H418V50A50 50 0 0 0 368 0Z`;
};
/** Heel surface only, for the dashed ghost of the previous version. */
export const heelPath = (heelDeg: number) => {
  const k = heel(heelDeg);
  return `M${MM.ramp} ${n(k.z0)}L${n(k.tx)} ${n(k.tz)}A32.5 32.5 0 0 1 414 ${n(k.zc)}`;
};
const upperPath = "M34 106.54L350.8 94.1Q355.2 91.9 350.8 89.1L34 101.54Z";

/** Centres of the seven lower and six upper reference cans; the seventh sits on the heel. */
export const cans = (heelDeg: number): [number, number][] => {
  const k = heel(heelDeg);
  const lower = Array.from({ length: 7 }, (_, i): [number, number] => {
    const x = MM.front + i * 58 * Math.cos(A);
    if (i < 6) return [x, MM.front + i * 58 * Math.sin(A)];
    // Drawn 1.5 mm short of its pattern position so its outline clears the rear fillet.
    return [x - 1.5, k.z0 + (x - 1.5 - MM.ramp) * Math.tan(k.h) + MM.can / Math.cos(k.h)];
  });
  const upper = Array.from({ length: 6 }, (_, i): [number, number] => [
    MM.nose - i * 58 * Math.cos(U),
    MM.top + i * 58 * Math.sin(U),
  ]);
  return [...lower, ...upper];
};

/** Pixel placement shared by the design and test beats. */
export const VIEW = { k: 3.4, x0: 250, y0: 890 };
export const px = (x: number) => VIEW.x0 + x * VIEW.k;
export const py = (z: number) => VIEW.y0 - z * VIEW.k;

/** The rack profile. Children are drawn in the same y-up millimetre space. */
export const Profile: React.FC<{ heelDeg: number; children?: React.ReactNode }> = ({ heelDeg, children }) => (
  <g transform={`translate(${VIEW.x0} ${VIEW.y0}) scale(${VIEW.k} ${-VIEW.k})`}>
    <g fill="#337b74" stroke="#103b40" strokeWidth={1.1} strokeLinejoin="round">
      <path d={bodyPath(heelDeg)} />
      <path d={upperPath} />
    </g>
    {children}
  </g>
);
