import { continueRender, delayRender } from "remotion";
import arabic500 from "@fontsource/tajawal/files/tajawal-arabic-500-normal.woff2";
import latin500 from "@fontsource/tajawal/files/tajawal-latin-500-normal.woff2";
import arabic800 from "@fontsource/tajawal/files/tajawal-arabic-800-normal.woff2";
import latin800 from "@fontsource/tajawal/files/tajawal-latin-800-normal.woff2";

export const FONT = "Tajawal";

const AR =
  "U+0600-06FF, U+0750-077F, U+0870-088E, U+0890-0891, U+0898-08E1, U+08E3-08FF, U+200C-200E, U+2010-2011, U+204F, U+2E41, U+FB50-FDFF, U+FE70-FE74, U+FE76-FEFC";
const faces = [
  new FontFace(FONT, `url(${arabic800}) format('woff2')`, { weight: "800", unicodeRange: AR }),
  new FontFace(FONT, `url(${latin800}) format('woff2')`, { weight: "800" }),
  new FontFace(FONT, `url(${arabic500}) format('woff2')`, { weight: "500", unicodeRange: AR }),
  new FontFace(FONT, `url(${latin500}) format('woff2')`, { weight: "500" }),
];

const handle = delayRender("Loading Tajawal");
Promise.all(faces.map((f) => f.load()))
  .then((loaded) => {
    loaded.forEach((f) => (document.fonts as unknown as { add: (f: FontFace) => void }).add(f));
    continueRender(handle);
  })
  .catch((e) => {
    console.error(e);
    continueRender(handle);
  });
