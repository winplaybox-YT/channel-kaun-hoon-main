import { channelId, dueSlots, slotsOn } from "../src/schedule";

const args = process.argv.slice(2);
const arg = (k: string) => { const i = args.indexOf(`--${k}`); return i >= 0 ? args[i + 1] : undefined; };
if ((process.env.PUBLISH_MODE || "dry") !== "dry") throw new Error("This migration supports only dry runs");
const channels = arg("channel") ? [channelId(arg("channel")!)] : undefined;
const from = arg("from") ? Date.parse(arg("from")!) : Math.floor(Date.now() / 3_600_000) * 3_600_000;
const date = arg("date");
process.stdout.write(JSON.stringify({ include: date ? slotsOn(date, channels) : dueSlots(from, Number(arg("hours") ?? 1), channels) }));
