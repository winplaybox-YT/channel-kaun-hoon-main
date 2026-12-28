import { kaunHoonMainCharacter, kaunHoonMainForDay, kaunHoonMainMeta, kaunHoonMainOptions, KHM_LETTERS, parseKhmLetter } from "../content/characters";
import { lookFor } from "./looks";
import { CHANNEL, dateOfPost, SCHEDULE } from "./schedule";

export function resolve(n: number) {
  const props = kaunHoonMainForDay(n);
  const style = lookFor(n, dateOfPost(CHANNEL, n));
  return style ? { ...props, style } : props;
}

export const meta = kaunHoonMainMeta;

export function answer(n: number): string {
  const { answer } = kaunHoonMainOptions(n);
  const { name, sources } = kaunHoonMainCharacter(n);
  return `✅ JAWAB: ${KHM_LETTERS[answer]} — ${name}\nSource: ${sources}\nAapne pehchana? Reply mein batao 👇 Kal naya sawaal — follow karo!`;
}

export const quiz = {
  key: (n: number) => [kaunHoonMainOptions(n).answer + 1],
  parse: parseKhmLetter,
  label: ([k]: readonly number[]) => KHM_LETTERS[(k ?? 1) - 1] ?? "?",
  how: "A, B, C ya D likho (ya naam)",
};

export const CHANNELS = {
  [CHANNEL]: {
    ...SCHEDULE[CHANNEL],
    name: "Kaun Hoon Main? (Digital Immortals)",
    composition: "EpicBharatSaga",
    narrated: true,
    autoPublish: false,
    youtubeTokenSecret: "YT_TOKEN_DIGITAL_IMMORTALS",
    metaSecretPrefix: "META_DI",
    youtubeHandle: "@DigitalImmortals",
    pinterestSecretPrefix: "PINTEREST_DI",
    resolve,
    meta,
    answerInNextFrom: 1,
    answer,
    quiz,
  },
} as const;
