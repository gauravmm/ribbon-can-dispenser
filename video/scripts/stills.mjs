// Renders one PNG per scene at its midpoint into out/stills/ (bundles once).
// Extra frames: `npm run stills -- 123 456` also renders those absolute frames.
import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";
import { mkdirSync, readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const videoDir = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const edit = JSON.parse(readFileSync(join(videoDir, "src/edit.json"), "utf8"));
const outDir = join(videoDir, "out/stills");
mkdirSync(outDir, { recursive: true });

const targets = [];
let at = 0;
for (const s of edit.scenes) {
  const frames = Math.round(s.seconds * edit.fps);
  targets.push({ name: `${String(targets.length + 1).padStart(2, "0")}-${s.id}`, frame: at + Math.floor(frames / 2) });
  at += frames;
}
for (const arg of process.argv.slice(2)) targets.push({ name: `frame-${arg}`, frame: Number(arg) });

const serveUrl = await bundle({ entryPoint: join(videoDir, "src/index.ts") });
const browserExecutable = process.env.REMOTION_BROWSER ?? null; // same overrides as remotion.config.ts
const chromiumOptions = { gl: process.env.REMOTION_GL ?? "swangle" };
const composition = await selectComposition({ serveUrl, id: "Ribbon", browserExecutable, chromiumOptions });
for (const t of targets) {
  const output = join(outDir, `${t.name}.png`);
  await renderStill({ serveUrl, composition, frame: t.frame, output, imageFormat: "png", browserExecutable, chromiumOptions });
  console.log(`stills: frame ${t.frame} -> out/stills/${t.name}.png`);
}
