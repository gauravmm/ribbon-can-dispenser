import React from "react";
import { AbsoluteFill, Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { C, E, f } from "../config";
import { Lines, Reveal } from "../components/Reveal";
import { mono, SAFE, sans } from "../theme";

const S = E.screw;
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

// Cross-section of the v15+ M4 frame joint (revision15/screw_gauges.py), in mm along
// the screw axis. x = 0 is the head seat, the screw tip is at -30 and the pilot ends
// 5 mm further at -35. The turnaround holds the head; the front is tapped.
const MM = {
  pilotEnd: -35,
  tip: -30,
  shoulder: -16, // flat shoulder, 2 mm into the front on axis
  seamOnAxis: -14, // 30° seam: x = -14 - tan(30°)·z
  seat: 0,
  headTop: 3.2,
  pilotR: 3.3 / 2,
  clearR: 4.5 / 2,
  headR: 9 / 2,
  block: 10, // drawn half-height of both parts (illustrative)
};
const TAN30 = Math.tan(Math.PI / 6);

// Pixel mapping: 28 px per mm, axis at Y0.
const K = 28;
const X0 = 150;
const Y0 = 662;
const px = (x: number) => X0 + (x - MM.pilotEnd) * K;
const py = (z: number) => Y0 - z * K;
const pt = (x: number, z: number) => `${px(x).toFixed(1)},${py(z).toFixed(1)}`;
const poly = (pts: [number, number][]) => pts.map(([x, z]) => pt(x, z)).join(" ");
const seam = (z: number) => MM.seamOnAxis - TAN30 * z;

const LIST_LEFT = 1300;

const useAt = (seconds: number, dur = 10) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return spring({ frame: frame - f(seconds), fps, config: { damping: 200 }, durationInFrames: dur });
};

/** Front (tapped) and turnaround (head) halves above and below the bore; `tilt` skews the shoulder. */
const Parts: React.FC<{ tilt: number }> = ({ tilt }) => {
  const sh = (z: number) => MM.shoulder + Math.tan(tilt) * z;
  const B = MM.block;
  const halves = [1, -1].map((s) => ({
    front: poly([
      [MM.pilotEnd, s * B],
      [seam(s * B), s * B],
      [seam(s * MM.clearR), s * MM.clearR],
      [sh(s * MM.clearR), s * MM.clearR],
      [sh(s * MM.pilotR), s * MM.pilotR],
      [MM.pilotEnd, s * MM.pilotR],
    ]),
    turn: poly([
      [seam(s * B), s * B],
      [MM.headTop, s * B],
      [MM.headTop, s * MM.headR],
      [MM.seat, s * MM.headR],
      [MM.seat, s * MM.clearR],
      [seam(s * MM.clearR), s * MM.clearR],
    ]),
  }));
  return (
    <g stroke={C.darkTeal} strokeWidth={4} strokeLinejoin="round">
      {halves.map((h, i) => (
        <React.Fragment key={i}>
          <polygon points={h.front} fill="url(#hatch)" />
          <polygon points={h.turn} fill={C.solid} />
        </React.Fragment>
      ))}
    </g>
  );
};

/** Stepped gauge: Ø3.3 pilot, Ø4.5 entry and shaft, Ø9 head. */
const gaugePath = poly([
  [MM.pilotEnd, MM.pilotR],
  [MM.shoulder, MM.pilotR],
  [MM.shoulder, MM.clearR],
  [MM.seat, MM.clearR],
  [MM.seat, MM.headR],
  [MM.headTop, MM.headR],
  [MM.headTop, -MM.headR],
  [MM.seat, -MM.headR],
  [MM.seat, -MM.clearR],
  [MM.shoulder, -MM.clearR],
  [MM.shoulder, -MM.pilotR],
  [MM.pilotEnd, -MM.pilotR],
]);

/** Label chip with a leader line from (x1,y1) on the diagram. */
const Chip: React.FC<{ x: number; y: number; text: string; p: number; color?: string; anchor?: "middle" | "start" }> = ({
  x,
  y,
  text,
  p,
  color = C.darkTeal,
  anchor = "middle",
}) => {
  const w = text.length * 25 + 32;
  const left = anchor === "middle" ? x - w / 2 : x;
  return (
    <g opacity={p} transform={`translate(0 ${(1 - p) * 10})`}>
      <rect x={left} y={y - 32} width={w} height={64} rx={8} fill={C.cream} stroke={color} strokeWidth={3} />
      <text x={left + w / 2} y={y + 14} fontFamily={mono} fontWeight={600} fontSize={40} fill={color} textAnchor="middle">
        {text}
      </text>
    </g>
  );
};

/** Vertical diameter dimension across a bore at axial position x. */
const Diameter: React.FC<{ x: number; r: number; p: number }> = ({ x, r, p }) => {
  const h = r * K * p;
  return (
    <g stroke={C.rust} strokeWidth={4} fill={C.rust}>
      <line x1={px(x)} y1={Y0 - h} x2={px(x)} y2={Y0 + h} />
      <polygon points={`${px(x)},${Y0 - h} ${px(x) - 9},${Y0 - h + 16} ${px(x) + 9},${Y0 - h + 16}`} stroke="none" />
      <polygon points={`${px(x)},${Y0 + h} ${px(x) - 9},${Y0 + h - 16} ${px(x) + 9},${Y0 + h - 16}`} stroke="none" />
    </g>
  );
};

const Check: React.FC<{ index: number }> = ({ index }) => {
  const c = S.checks[index];
  const show = useAt(c.at, 12);
  const tick = useAt(c.at + 0.35, 8);
  const fail = useAt(S.failAt, 8);
  // The shoulder check is the one the counter-example breaks.
  const broken = c.key === "shoulder" ? fail : 0;
  return (
    <div style={{ opacity: show, transform: `translateY(${(1 - show) * 18}px)`, display: "flex", gap: 22 }}>
      <div
        style={{
          flex: "none",
          width: 60,
          height: 60,
          marginTop: 2,
          border: `4px solid ${broken > 0.5 ? C.rust : C.darkTeal}`,
          backgroundColor: broken > 0.5 ? C.rust : tick > 0.5 ? C.darkTeal : "transparent",
          transform: `scale(${0.85 + 0.15 * Math.max(tick, broken)})`,
        }}
      >
        <svg width={52} height={52} viewBox="0 0 52 52" style={{ display: "block" }}>
          {broken > 0.5 ? (
            <path d="M14 14L38 38M38 14L14 38" stroke={C.cream} strokeWidth={7} strokeLinecap="round" />
          ) : (
            <path
              d="M11 27L22 38L41 15"
              fill="none"
              stroke={C.cream}
              strokeWidth={7}
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeDasharray={50}
              strokeDashoffset={50 * (1 - tick)}
            />
          )}
        </svg>
      </div>
      <div style={{ fontSize: 40, fontWeight: 600, lineHeight: 1.2, color: broken > 0.5 ? C.rust : C.darkTeal }}>
        <Lines text={c.text} />
      </div>
    </div>
  );
};

export const Screw: React.FC<{ frames: number }> = () => {
  const frame = useCurrentFrame();
  const at = (s: number, d = 10) => interpolate(frame, [f(s), f(s) + d], [0, 1], { ...clamp, easing: Easing.out(Easing.cubic) });
  const byKey = Object.fromEntries(S.checks.map((c) => [c.key, c.at]));
  const gauge = at(S.gaugeIn, 16);
  const fail = at(S.failAt, 10);
  const tilt = (S.tiltDegrees * Math.PI * fail) / 180;
  const pClear = at(byKey.clearance);
  const pPilot = at(byKey.pilot);
  const pDepth = at(byKey.depth);
  const pShoulder = at(byKey.shoulder);
  // Which segment of the gauge is being checked right now (outlined in rust).
  const active = S.checks.reduce((k, c) => (frame >= f(c.at) ? c.key : k), "");
  const hl = (key: string) => (active === key && fail === 0 ? 1 : 0);

  const shoulderLine = (z: number) => MM.shoulder + Math.tan(tilt) * z;
  const ext = 7.2; // dashed extension of the shoulder plane, mm either side of the axis

  return (
    <AbsoluteFill style={{ backgroundColor: C.cream, fontFamily: sans, color: C.darkTeal }}>
      <svg width={1920} height={1080} style={{ position: "absolute", inset: 0 }}>
        <defs>
          <pattern id="grid" width={28} height={28} patternUnits="userSpaceOnUse">
            <path d="M28 0H0V28" stroke={C.grid} fill="none" strokeWidth={1.5} />
          </pattern>
          <pattern id="hatch" patternUnits="userSpaceOnUse" width={22} height={22}>
            <rect width={22} height={22} fill={C.hatch} />
            <path d="M-2 2L2 -2M0 22L22 0M20 24L24 20" stroke={C.hatchLine} strokeWidth={3} />
          </pattern>
        </defs>
        <rect x={0} y={214} width={1920} height={866} fill="url(#grid)" opacity={at(0, 12)} />

        <g opacity={at(0.05, 12)}>
          <Parts tilt={tilt} />
        </g>

        {/* Stepped gauge slides in along the screw axis. */}
        <g transform={`translate(${(1 - gauge) * 640} 0)`} opacity={gauge}>
          <polygon points={gaugePath} fill="#ffab70" stroke={C.rust} strokeWidth={4} strokeLinejoin="round" />
          {/* Pilot section beyond the tip is the depth clearance. */}
          <rect x={px(MM.pilotEnd) + 2} y={py(MM.pilotR) + 2} width={(MM.tip - MM.pilotEnd) * K - 2} height={2 * MM.pilotR * K - 4} fill="#ffe4c4" />
          <line x1={px(MM.tip)} y1={py(MM.pilotR + 0.9)} x2={px(MM.tip)} y2={py(-MM.pilotR - 0.9)} stroke={C.rust} strokeWidth={4} strokeDasharray="10 7" />
          <line x1={px(MM.pilotEnd) - 20} y1={Y0} x2={px(MM.headTop) + 20} y2={Y0} stroke={C.rust} strokeWidth={2} strokeDasharray="26 8 4 8" opacity={0.7} />
        </g>

        {/* Active segment outline. */}
        <g fill="none" stroke={C.darkTeal} strokeWidth={7} strokeLinejoin="round">
          <rect opacity={hl("clearance")} x={px(MM.shoulder)} y={py(MM.clearR)} width={(MM.seat - MM.shoulder) * K} height={2 * MM.clearR * K} />
          <rect opacity={hl("pilot")} x={px(MM.pilotEnd)} y={py(MM.pilotR)} width={(MM.shoulder - MM.pilotEnd) * K} height={2 * MM.pilotR * K} />
          <rect opacity={hl("depth")} x={px(MM.pilotEnd)} y={py(MM.pilotR)} width={(MM.tip - MM.pilotEnd) * K} height={2 * MM.pilotR * K} />
        </g>

        {/* a. Clearance in the turnaround. */}
        <g opacity={pClear}>
          <Diameter x={-7} r={MM.clearR} p={pClear} />
          <line x1={px(-7)} y1={py(MM.clearR + 0.3)} x2={px(-7)} y2={py(6.1)} stroke={C.rust} strokeWidth={3} />
        </g>
        <Chip x={px(-7)} y={py(6.6)} text="Ø4.5" p={pClear} color={C.rust} />

        {/* b. Pilot in the front. */}
        <g opacity={pPilot}>
          <Diameter x={-25.5} r={MM.pilotR} p={pPilot} />
          <line x1={px(-25.5)} y1={py(MM.pilotR + 0.3)} x2={px(-25.5)} y2={py(6.1)} stroke={C.rust} strokeWidth={3} />
        </g>
        <Chip x={px(-25.5)} y={py(6.6)} text="Ø3.3" p={pPilot} color={C.rust} />

        {/* c. Pilot continues 5 mm past the tip. */}
        <g opacity={pDepth} stroke={C.rust} strokeWidth={4}>
          <line x1={px(MM.tip)} y1={py(-MM.pilotR - 0.9)} x2={px(MM.tip)} y2={py(-4.6)} strokeDasharray="10 7" />
          <line x1={px(MM.pilotEnd)} y1={py(-MM.pilotR)} x2={px(MM.pilotEnd)} y2={py(-4.6)} />
          <line x1={px(MM.pilotEnd)} y1={py(-4.1)} x2={px(MM.pilotEnd) + (MM.tip - MM.pilotEnd) * K * pDepth} y2={py(-4.1)} />
          <polygon points={`${px(MM.pilotEnd)},${py(-4.1)} ${px(MM.pilotEnd) + 16},${py(-4.1) - 9} ${px(MM.pilotEnd) + 16},${py(-4.1) + 9}`} fill={C.rust} stroke="none" />
          <polygon points={`${px(MM.tip)},${py(-4.1)} ${px(MM.tip) - 16},${py(-4.1) - 9} ${px(MM.tip) - 16},${py(-4.1) + 9}`} fill={C.rust} stroke="none" opacity={pDepth > 0.9 ? 1 : 0} />
        </g>
        <Chip x={px(MM.pilotEnd)} y={py(-6.3)} text="5 mm past tip" p={pDepth} color={C.rust} anchor="start" />
        <g opacity={pDepth}>
          <text x={px(MM.tip) + 14} y={py(MM.pilotR + 1.4)} fontFamily={mono} fontWeight={600} fontSize={32} fill={C.ink}>
            tip
          </text>
        </g>

        {/* d. Flat shoulder: plane extended, with a right-angle marker on the axis. */}
        <g opacity={pShoulder}>
          <line
            x1={px(shoulderLine(ext * pShoulder))}
            y1={py(ext * pShoulder)}
            x2={px(shoulderLine(-ext * pShoulder))}
            y2={py(-ext * pShoulder)}
            stroke={fail > 0 ? C.rust : C.darkTeal}
            strokeWidth={4}
            strokeDasharray="14 8"
          />
          <g opacity={1 - fail}>
            <path
              d={`M${px(MM.shoulder) - 40},${Y0} V${Y0 - 40} H${px(MM.shoulder)}`}
              fill="none"
              stroke={C.darkTeal}
              strokeWidth={4}
            />
          </g>
          <circle cx={px(MM.shoulder)} cy={Y0} r={7} fill={fail > 0 ? C.rust : C.darkTeal} />
        </g>
        <Chip x={px(MM.shoulder)} y={py(6.6)} text={fail > 0.5 ? "✗ tilted" : "90°"} p={pShoulder} color={fail > 0.5 ? C.rust : C.darkTeal} />

        {/* Part names above the section. */}
        <g opacity={at(0.1, 12)} fontFamily={sans} fill={C.darkTeal}>
          <text x={px(MM.pilotEnd)} y={py(MM.block) - 62} fontSize={44} fontWeight={700}>
            {S.tappedPart.name}
          </text>
          <text x={px(MM.pilotEnd)} y={py(MM.block) - 18} fontSize={36} fontWeight={400}>
            {S.tappedPart.role}
          </text>
          <text x={px(MM.headTop)} y={py(MM.block) - 62} fontSize={44} fontWeight={700} textAnchor="end">
            {S.headPart.name}
          </text>
          <text x={px(MM.headTop)} y={py(MM.block) - 18} fontSize={36} fontWeight={400} textAnchor="end">
            {S.headPart.role}
          </text>
        </g>
      </svg>

      <Reveal at={2} style={{ position: "absolute", left: SAFE, top: SAFE - 8 }}>
        <div style={{ fontSize: 80, fontWeight: 700, lineHeight: 1.1 }}>{S.title}</div>
      </Reveal>

      <div style={{ position: "absolute", left: LIST_LEFT, right: SAFE, top: 300, display: "flex", flexDirection: "column", gap: 34 }}>
        {S.checks.map((_, i) => (
          <Check key={i} index={i} />
        ))}
      </div>
      <div
        style={{
          position: "absolute",
          left: LIST_LEFT,
          right: SAFE,
          bottom: SAFE,
          opacity: fail,
          transform: `translateY(${(1 - fail) * 18}px)`,
          backgroundColor: C.rust,
          color: C.cream,
          fontSize: 42,
          fontWeight: 700,
          lineHeight: 1.2,
          padding: "16px 24px 18px",
        }}
      >
        ✗ {S.failText}
      </div>
    </AbsoluteFill>
  );
};
