// Render settings used by `npm run build` and `npm run studio`.
import { Config } from "@remotion/cli/config";

Config.setVideoImageFormat("jpeg");
Config.setJpegQuality(95);
Config.setCodec("h264");
Config.setPixelFormat("yuv420p");
Config.setCrf(18);
Config.setMuted(true);
Config.setOverwriteOutput(true);

// Optional: point at a local Chrome Headless Shell instead of Remotion's download.
if (process.env.REMOTION_BROWSER) Config.setBrowserExecutable(process.env.REMOTION_BROWSER);

// The simulation scene draws live WebGL (three.js). "swangle" (SwiftShader via
// ANGLE) renders in software, so it works without a GPU and is deterministic.
// REMOTION_GL=angle-egl or vulkan may be faster where a GPU is reachable.
Config.setChromiumOpenGlRenderer((process.env.REMOTION_GL as Parameters<typeof Config.setChromiumOpenGlRenderer>[0] | undefined) ?? "swangle");
