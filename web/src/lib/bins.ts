// Counting metro areas for the chart. No page access: easy to test.

/** How wide a bar is, in percent of income. The limit of 30% is the edge of a bar, never inside one. */
export const BIN = 2.5;
/** The last bar also holds everything above it. */
export const END = 90;

export type Bin = { from: number; to: number; count: number };

/** The bar of a share. A share of exactly 30% belongs below the limit, so the upper edge is inside. */
export function binIndex(share: number): number {
  const index = Math.ceil(share / BIN) - 1;
  return Math.min(Math.max(index, 0), END / BIN - 1);
}

export function countBins(shares: number[]): Bin[] {
  const bins = Array.from({ length: END / BIN }, (_, i) => ({ from: i * BIN, to: (i + 1) * BIN, count: 0 }));
  for (const share of shares) bins[binIndex(share)]!.count += 1;
  return bins;
}
