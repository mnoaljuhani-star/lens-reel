// Voice lines (voice/00.mp3 … 07.mp3). 00 = host intro, 01–06 = each lens speaks about itself,
// 07 = host outro. Write them exactly as spoken: on-screen words pop when they are heard.
export const VOICE_LINES = [
  "هذي عائلة عدسات العين الصناعية… تعرّف عليها في دقيقة!",
  "أنا أحادية البؤرة… أعطيك رؤية واضحة لمسافة وحدة، وغالباً تحتاج نظارة للقراءة.",
  "أنا متعددة البؤر… أوضّح لك القريب والمتوسط والبعيد، وأقلل اعتمادك على النظارة.",
  "أنا ممتدة البؤرة EDOF… أعطيك مدى رؤية متصل وسلس، طبيعي ومريح.",
  "أنا التوريك Toric… أصحّح الاستجماتيزم مع علاج الموية البيضاء.",
  "أنا العدسة بفلتر الضوء الأزرق… أخفف الوهج وأريّح عينك.",
  "أنا العدسة القابلة للتعديل بالضوء… طبيبك يضبط قوتي بعد العملية.",
  "الاختيار يعتمد على فحص عينك واحتياجك… استشر طبيبك، واحفظ الفيديو وشاركه!",
];

export type CharKey = "monofocal" | "multifocal" | "edof" | "toric" | "bluelight" | "lal";

/** One lens character per scene 2–7: cutout, name tag and first-person cards. */
export const CHAR_SCENES: {
  key: CharKey;
  badge: string;
  title: string;
  line: string;
  small?: string;
  tag: string;
}[] = [
  { key: "monofocal", badge: "١", title: "أنا أحادية البؤرة", line: "أعطيك رؤية واضحة لمسافة وحدة", small: "وغالباً تحتاج نظارة للقراءة", tag: "أحادية البؤرة" },
  { key: "multifocal", badge: "٢", title: "أنا متعددة البؤر", line: "أوضّح لك القريب والمتوسط والبعيد", small: "وأقلل اعتمادك على النظارة", tag: "متعددة البؤر" },
  { key: "edof", badge: "٣", title: "أنا ممتدة البؤرة EDOF", line: "أعطيك مدى رؤية متصل وسلس", small: "طبيعي ومريح", tag: "ممتدة البؤرة" },
  { key: "toric", badge: "٤", title: "أنا التوريك Toric", line: "أصحّح الاستجماتيزم", small: "مع علاج الموية البيضاء", tag: "التوريك" },
  { key: "bluelight", badge: "٥", title: "أنا العدسة بفلتر الضوء الأزرق", line: "أخفف الوهج وأريّح عينك", tag: "فلتر الضوء الأزرق" },
  { key: "lal", badge: "٦", title: "أنا العدسة القابلة للتعديل بالضوء", line: "طبيبك يضبط قوتي بعد العملية", tag: "القابلة للتعديل بالضوء" },
];
