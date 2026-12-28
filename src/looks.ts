export const LOOK = {
  from: "2026-11-22",
  rotation: ["pichwai-night", "tanjore-gold", "engraving-art", "pichwai-night", "temple-mural", "ukiyo-e", "golden-hour"],
} as const;

export function lookFor(n: number, date: string): string | undefined {
  if (date < LOOK.from || n < 1) return undefined;
  return LOOK.rotation[(n - 1) % LOOK.rotation.length];
}
