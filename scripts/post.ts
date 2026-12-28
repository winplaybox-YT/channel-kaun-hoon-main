import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { answer, CHANNELS, meta, quiz, resolve } from "../src/channel";
import { CHANNEL, channelId, dateOfPost, postNumber, SCHEDULE, slotTimeISO } from "../src/schedule";

const args = process.argv.slice(2);
const arg = (k: string) => { const i = args.indexOf(`--${k}`); return i >= 0 ? args[i + 1] : undefined; };
if ((process.env.PUBLISH_MODE || "dry") !== "dry") throw new Error("This migration supports only dry runs");
const channel = channelId(arg("channel") ?? CHANNEL);
const slot = Number(arg("slot") ?? 0);
const n = arg("n") ? Number(arg("n")) : postNumber(channel, arg("date")!, slot);
if (!Number.isInteger(n) || n < 1) throw new Error("pass --n N or --date YYYY-MM-DD --slot K");
const date = dateOfPost(channel, n);
const publishAt = slotTimeISO(date, SCHEDULE[channel].slots[slot]!);
const tag = `post-${String(n).padStart(3, "0")}`;
const dir = path.resolve("output", channel);
fs.mkdirSync(dir, { recursive: true });
const output = path.join(dir, tag);
const props = resolve(n);
const metadata = meta(n);
const narration = props.scenes.map((scene, i) => ({ file: `scene-${i + 1}.wav`, text: scene.narration }));
const write = (file: string, value: unknown) => fs.writeFileSync(file, JSON.stringify(value, null, 2));
write(`${output}.json`, props);
write(`${output}.meta.json`, { ...metadata, publishAt, channel, n });
write(`${output}.narration.json`, narration);
write(`${output}.answer.json`, { answer: answer(n), key: quiz.key(n) });

if (!args.includes("--prepare")) {
  execFileSync(process.env.PYTHON || "python3", [
    "scripts/render.py", "--channel", channel, "--n", String(n), "--composition", CHANNELS[channel].composition,
  ], { stdio: "inherit" });
}
console.log(`✓ ${channel} #${n} ${date} slot ${slot} → ${publishAt} (dry, not uploaded): ${metadata.title}`);
