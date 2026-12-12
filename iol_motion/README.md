# IOL types — motion graphic (1080×1920 · 30fps · voiced, 52.6 s)

Same visual identity as the iStent poster: navy pills, soft blue gradient with large white circles,
white rounded cards with a light blue border, flat navy icons, Tajawal, the doctor's logo in navy in the top-right corner.
Output: `out/iol_motion.mp4`. All content stays above y=1500 (Reels caption/UI area).

Voiced with the IOL reel's lines (`assets/voice/00–07.mp3`, loudness-normalised copies; timing in
`src/voice-timing.json`, text in `src/script.ts`): every scene lasts its line + 0.4 s and words pop with the speech.

1. Intro (host): «الماء الأبيض» pill, big **IOL**, «عائلة عدسات العين الصناعية / تعرّف عليها في دقيقة»;
   the six characters bounce along with the narration.
2. Six beats, one per lens, each speaking about itself: the speaker glows and moves with its own voice;
   a row of the six avatars shows whose turn it is (the speaker grows, the next one hops before its turn).
3. Ending (host): «الاختيار يعتمد على فحص عينك واحتياجك» over the whole family (reacting to the voice),
   «الحل – استشر طبيبك» and the «احفظ الفيديو وشاركه» button.

One type scale throughout (display 220, headings 52, body 42, labels 34, pills 36) and one size for the
family-row characters. In the characters version the characters stand free on the background (no card or circle around them).
Music is very soft (6%, 3% under the voices) with light pops/whooshes. `npm run logo` rebuilds `assets/logo_navy.png` from the
grey-on-black logo. Two versions: `IolMotion` (flat icons) → `out/iol_motion.mp4` and
`IolMotionCharacters` (the original lens characters in the cards) → `out/iol_motion_characters.mp4`;
`npm run cover` renders the Reels cover `out/cover.png` (1080×1920; title and characters inside the 4:5 grid crop).
`npm run render` renders the video (set `REMOTION_BROWSER` if needed).
