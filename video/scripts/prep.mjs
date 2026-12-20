// Copies or transcodes every source listed in src/edit.json into public/.
// Phone footage is HEVC with a rotation flag, which Chrome cannot decode, so it
// becomes an upright H.264 yuv420p 30 fps proxy. Proxies cover the whole raw
// clip, so changing an in-point or a duration in edit.json never needs a re-prep.
// Everything else (sim replays, the 3D hero meshes and motion, test cards) is copied.
// Outputs newer than their source are skipped; pass --force to redo them.
import { execFileSync } from "node:child_process";
import { copyFileSync, existsSync, mkdirSync, readFileSync, statSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const videoDir = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const repoDir = resolve(videoDir, "..");
const edit = JSON.parse(readFileSync(join(videoDir, "src/edit.json"), "utf8"));
const force = process.argv.includes("--force");

const upToDate = (src, dst) =>
  !force && existsSync(dst) && statSync(dst).mtimeMs >= statSync(src).mtimeMs;

for (const [name, { from, to, transcode }] of Object.entries(edit.sources)) {
  const src = join(repoDir, from);
  const dst = join(videoDir, "public", to);
  if (!existsSync(src)) {
    if (transcode && existsSync(dst)) {
      console.log(`prep: using existing proxy public/${to}`);
      continue;
    }
    throw new Error(`Missing source for ${name}: ${src}`);
  }
  if (upToDate(src, dst)) continue;
  mkdirSync(dirname(dst), { recursive: true });
  if (transcode) {
    console.log(`prep: transcoding ${from} -> public/${to}`);
    // ffmpeg applies the display-matrix rotation by default (autorotate).
    execFileSync(
      "ffmpeg",
      [
        "-v", "error", "-y", "-i", src,
        "-an",
        "-vf", `fps=${edit.fps},scale=w='if(gt(iw,ih),1920,-2)':h='if(gt(iw,ih),-2,1920)'`,
        "-c:v", "libx264", "-preset", "medium", "-crf", "16",
        "-pix_fmt", "yuv420p", "-g", String(edit.fps), "-movflags", "+faststart",
        dst,
      ],
      { stdio: "inherit" },
    );
  } else {
    console.log(`prep: copying ${from} -> public/${to}`);
    copyFileSync(src, dst);
  }
}
console.log("prep: assets ready");
