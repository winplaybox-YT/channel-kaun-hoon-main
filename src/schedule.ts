export const CHANNEL_IDS = ["kaun-hoon-main"] as const;
export type ChannelId = (typeof CHANNEL_IDS)[number];
export const CHANNEL: ChannelId = "kaun-hoon-main";
export const START_DATE = "2026-11-17";
const DAY_MS = 86_400_000;
const addDays = (date: string, k: number) => new Date(Date.parse(`${date}T00:00:00Z`) + k * DAY_MS).toISOString().slice(0, 10);
export const SCHEDULE: Record<ChannelId, { startDate: string; slots: readonly string[] }> = {
  [CHANNEL]: { startDate: START_DATE, slots: ["13:30"] },
};

export function channelId(value: string): ChannelId {
  if (value === CHANNEL) return value;
  throw new Error(`unknown channel: ${value}`);
}

export function todayIST(now = new Date()): string {
  return new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Kolkata", year: "numeric", month: "2-digit", day: "2-digit" }).format(now);
}

export function startDateOf(channel: ChannelId): string {
  const key = `START_${channel.toUpperCase().replace(/-/g, "_")}`;
  if (process.env[key]) return process.env[key];
  try {
    const value: unknown = JSON.parse(process.env.REPO_VARS || "{}")?.[key];
    if (typeof value === "string" && value) return value;
  } catch { /* ignore invalid repo variables */ }
  return SCHEDULE[channel].startDate;
}

export function dayNumber(channel: ChannelId, date: string): number {
  const startDate = startDateOf(channel);
  const d = Math.round((Date.parse(`${date}T00:00:00Z`) - Date.parse(`${startDate}T00:00:00Z`)) / DAY_MS) + 1;
  if (d < 1) throw new Error(`${channel}: ${date} is before startDate ${startDate}`);
  return d;
}

export function postNumber(channel: ChannelId, date: string, slot: number): number {
  const slots = SCHEDULE[channel].slots.length;
  if (slot < 0 || slot >= slots) throw new Error(`${channel}: slot ${slot} out of range 0..${slots - 1}`);
  return (dayNumber(channel, date) - 1) * slots + slot + 1;
}

export function dateOfPost(channel: ChannelId, n: number): string {
  const day = Math.floor((n - 1) / SCHEDULE[channel].slots.length) + 1;
  return addDays(startDateOf(channel), day - 1);
}

export function slotTimeISO(date: string, hhmm: string): string {
  return new Date(`${date}T${hhmm}:00+05:30`).toISOString();
}

export interface Slot { channel: ChannelId; n: number; date: string; slot: number; publishAt: string }

export function slotsOn(date: string, channels: readonly ChannelId[] = CHANNEL_IDS): Slot[] {
  return channels.flatMap((channel) => {
    if (date < startDateOf(channel)) return [];
    return SCHEDULE[channel].slots.map((hhmm, slot) => ({
      channel, date, slot, n: postNumber(channel, date, slot), publishAt: slotTimeISO(date, hhmm),
    }));
  });
}

export function dueSlots(from: number, hours = 1, channels: readonly ChannelId[] = CHANNEL_IDS): Slot[] {
  return [-1, 0, 1].flatMap((k) => slotsOn(todayIST(new Date(from + k * DAY_MS)), channels))
    .filter(({ publishAt }) => {
      const time = Date.parse(publishAt);
      return time >= from && time < from + hours * 3_600_000;
    });
}
