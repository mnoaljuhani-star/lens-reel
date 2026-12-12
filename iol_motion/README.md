# IOL types — motion graphic (1080×1920 · 30fps · 24 s)

Same visual identity as the iStent poster: navy pills, soft blue gradient with large white circles,
white rounded cards with a light blue border, flat navy icons, Tajawal, the doctor's logo in navy at the top.
Output: `out/iol_motion.mp4`. All content stays above y=1500 (Reels caption/UI area).

1. Intro: logo, «الماء الأبيض» pill, big **IOL**, «تعرف على أنواع عدسات العين الصناعية», six small lens icons.
2. Six beats (2.2 s each): a large card slides in with the lens icon animating (focus point, rings, ∞,
   toric axis locking, blue rays blocked by the yellow filter, light waves + sliders), number badge,
   name and benefit, progress dots.
3. Ending: «لكل عين عدسة تناسبها» grid of all six, then «الحل» – «اسأل طبيبك أي عدسة تناسبك».

Very soft music with light pops/whooshes. `npm run logo` rebuilds `assets/logo_navy.png` from the
grey-on-black logo; `npm run render` renders the video (set `REMOTION_BROWSER` if needed).
