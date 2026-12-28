import { CHANNEL, channelId, dateOfPost, dayNumber, dueSlots, postNumber, slotsOn } from "../src/schedule";

test("the first slot is 13:30 IST and repeats daily", () => {
  expect(slotsOn("2026-11-17")).toEqual([
    { channel: CHANNEL, date: "2026-11-17", n: 1, slot: 0, publishAt: "2026-11-17T08:00:00.000Z" },
  ]);
  expect(dateOfPost(CHANNEL, 2)).toBe("2026-11-18");
  expect(dueSlots(Date.parse("2026-11-18T08:00:00Z"))).toEqual(slotsOn("2026-11-18"));
});

test("days before launch and invalid slots fail closed", () => {
  expect(slotsOn("2026-11-16")).toEqual([]);
  expect(() => dayNumber(CHANNEL, "2026-11-16")).toThrow("before startDate");
  expect(() => postNumber(CHANNEL, "2026-11-17", 1)).toThrow("slot 1 out of range");
  expect(() => channelId("other")).toThrow("unknown channel");
});
