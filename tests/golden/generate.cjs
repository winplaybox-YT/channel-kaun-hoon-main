const { execFileSync } = require("node:child_process");
const { writeFileSync } = require("node:fs");
const { createRequire } = require("node:module");
const path = require("node:path");
const sha = require("../../versions.json")["remotion-live"];
const repo = path.resolve(process.argv[2] ?? path.join(__dirname, "../../.private/remotion"));
const git = (...args) => execFileSync("git", ["-C", repo, ...args], { encoding: "utf8" }).trim();
if (git("rev-parse", "HEAD") !== sha || git("status", "--porcelain", "--untracked-files=no")) {
  throw new Error(`Expected unmodified tracked Remotion files at ${sha}`);
}
const legacy = createRequire(path.join(repo, "package.json"));
legacy("ts-node").register({ project: path.join(repo, "tsconfig.json"), transpileOnly: true });
const { CHANNELS, dateOfPost, postNumber, slotTimeISO, dayNumber } = legacy("./channels/channels.ts");
const result = (f) => {
  try { return { value: f() }; } catch (error) { return { error: error.message }; }
};
const fixture = ["kaun-hoon-main"].map((channel) => ({
  channel, posts: Array.from({ length: 60 }, (_, i) => {
    const n = i + 1;
    const date = result(() => dateOfPost(channel, n));
    return {
      n, date,
      dayNumber: result(() => dayNumber(channel, dateOfPost(channel, n))),
      postNumber: result(() => postNumber(channel, dateOfPost(channel, n), 0)),
      slotTimeISO: result(() => slotTimeISO(dateOfPost(channel, n), CHANNELS[channel].slots[0])),
      meta: result(() => CHANNELS[channel].meta(n)),
      answer: result(() => CHANNELS[channel].answer(n)),
      key: result(() => CHANNELS[channel].quiz.key(n)),
      look: result(() => CHANNELS[channel].resolve(n).style ?? null),
    };
  }),
}));
writeFileSync(path.join(__dirname, "posts.json"), JSON.stringify({ sha, answerInNextFrom: CHANNELS["kaun-hoon-main"].answerInNextFrom, fixture }, null, 2) + "\n");
