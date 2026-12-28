import golden from "./golden/posts.json";
import { answer, CHANNELS, meta, quiz, resolve } from "../src/channel";
import { channelId, dateOfPost, dayNumber, postNumber, SCHEDULE, slotTimeISO } from "../src/schedule";
import versions from "../versions.json";

const result = (f: () => unknown) => {
  try { return { value: f() }; } catch (error) { return { error: (error as Error).message }; }
};

test("fixture source and reveal start stay pinned", () => {
  expect(golden.sha).toBe(versions["remotion-live"]);
  expect(CHANNELS["kaun-hoon-main"].answerInNextFrom).toBe(golden.answerInNextFrom);
});

describe.each(golden.fixture)("$channel legacy parity", ({ channel, posts }) => {
  const id = channelId(channel);
  it.each<(typeof posts)[number]>(posts)("post $n", (expected) => {
    const n = expected.n;
    const date = () => dateOfPost(id, n);
    expect(result(date)).toEqual(expected.date);
    expect(result(() => dayNumber(id, date()))).toEqual(expected.dayNumber);
    expect(result(() => postNumber(id, date(), 0))).toEqual(expected.postNumber);
    expect(result(() => slotTimeISO(date(), SCHEDULE[id].slots[0]!))).toEqual(expected.slotTimeISO);
    expect(result(() => meta(n))).toEqual(expected.meta);
    expect(result(() => answer(n))).toEqual(expected.answer);
    expect(result(() => quiz.key(n))).toEqual(expected.key);
    expect(result(() => resolve(n).style ?? null)).toEqual(expected.look);
  });
});

test("the first quiz has one A–D answer and reveals it in the next post", () => {
  const first = resolve(1);
  const [key] = quiz.key(1);
  expect(quiz.key(1)).toHaveLength(1);
  expect(first.ask?.options).toHaveLength(4);
  expect(first.scenes.some(({ id }) => id === "prev")).toBe(false);
  expect(resolve(2).scenes[0]).toMatchObject({
    id: "prev",
    caption: `Pichhla jawab: ${first.ask?.options[key! - 1]?.replace(": ", " — ")}`,
  });
  expect(quiz.parse("Ans: D")).toEqual([4]);
  expect(quiz.parse("Not sure")).toBeNull();
});
