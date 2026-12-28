import { spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import versions from "../versions.json";
import { slotsOn, todayIST } from "../src/schedule";
import { dayResult, type PostCheck } from "../src/shadow";

const ranOn = todayIST();
const date = process.env.DATE || ranOn;
if (date > ranOn || !/^\d{4}-\d{2}-\d{2}$/.test(date) || !Number.isFinite(Date.parse(`${date}T00:00:00Z`))) {
  throw new Error("DATE must be an IST date YYYY-MM-DD");
}
const slots = slotsOn(date);
if (!slots.length) {
  console.log(`No scheduled slots for ${date}`);
  process.exit(0);
}
const results = slots.map(({ channel, n, slot }) => {
  const result = path.join("output", "golden", channel, `post-${String(n).padStart(3, "0")}`, "result.json");
  fs.rmSync(result, { force: true });
  return { channel, n, slot, result };
});
const run = results.length ? spawnSync("bash", ["scripts/golden.sh", "--full", ...results.flatMap(({ channel, n }) => ["--case", `${channel}:${n}`])], {
  stdio: "inherit", env: { ...process.env, PUBLISH_MODE: "dry" },
}) : undefined;

const posts = results.map(({ channel, n, slot, result }): PostCheck & { channel: string } => {
  if (!fs.existsSync(result)) return { channel, n, slot, differs: ["no golden report for scheduled post"], ssim: [], pass: false };
  const report = JSON.parse(fs.readFileSync(result, "utf8")) as { errors: string[]; meanSsim: number; minSsim: number };
  return { channel, n, slot, differs: report.errors, ssim: [report.meanSsim, report.minSsim], pass: report.errors.length === 0 };
});
const summary = { ...dayResult(date, ranOn, versions["remotion-live"], posts), posts };
fs.mkdirSync(path.join("output", "shadow"), { recursive: true });
fs.writeFileSync(path.join("output", "shadow", "day.json"), JSON.stringify(summary, null, 2) + "\n");
if (!summary.pass || run?.status !== 0) process.exitCode = 1;
