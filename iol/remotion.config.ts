import { Config } from "@remotion/cli/config";

// ./assets is the static folder (character cutouts, sheets, sfx, music, voice copied by scripts/voice_timing.py)
Config.setPublicDir("./assets");
Config.setVideoImageFormat("jpeg");
Config.setJpegQuality(92);
Config.setCodec("h264");
Config.setCrf(18);
Config.setPixelFormat("yuv420p");
Config.setBrowserExecutable(process.env.REMOTION_BROWSER ?? null);
