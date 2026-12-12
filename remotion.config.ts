import { Config } from "@remotion/cli/config";

// Serve ./assets as the static folder (character PNGs, sfx, optional music.mp3)
Config.setPublicDir("./assets");
Config.setVideoImageFormat("jpeg");
Config.setJpegQuality(92);
Config.setCodec("h264");
Config.setCrf(18);
Config.setPixelFormat("yuv420p");
Config.setBrowserExecutable(process.env.REMOTION_BROWSER ?? null);
