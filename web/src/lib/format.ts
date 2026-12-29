// Turning values and names into text. No page access: easy to test.

const NO_BREAK = "\u00a0"; // a space where a line never ends
const MINUS = "\u2212"; // as wide as a plus sign
const DIVISION = " (MSAD)"; // how FHFA marks a part of a very large metro area

export const formatCount = (count: number) => count.toLocaleString("en-US");

/** "$1,331" */
export const formatDollars = (amount: number) => `$${Math.round(amount).toLocaleString("en-US")}`;

/** An estimate, not an exact amount: "$245,000", not "$244,724". */
export const formatPrice = (amount: number) => formatDollars(Math.round(amount / 1000) * 1000);

/** "$218,400 ± $16,177", or without a margin when Census published none. */
export const formatEstimate = (value: number, margin: number | null) =>
  margin === null ? formatDollars(value) : `${formatDollars(value)}${NO_BREAK}± ${formatDollars(margin)}`;

/** "27.0%" */
export const formatShare = (share: number) => `${share.toFixed(1)}%`;

/** "7%", "6.75%" */
export const formatRate = (rate: number) => `${Number(rate.toFixed(2))}%`;

/** 1.052 -> "+5.2%" */
export function formatGrowth(growth: number): string {
  const percent = Math.abs(growth - 1) * 100;
  const text = percent.toFixed(1);
  const sign = text === "0.0" ? "" : growth > 1 ? "+" : MINUS;
  return `${sign}${text}%`;
}

/** "December 2026" */
export const formatMonth = (year: number, month: number) => new Date(year, month - 1).toLocaleString("en-US", { month: "long", year: "numeric" });

export const formatQuarter = (year: number, quarter: number) => `${["first", "second", "third", "fourth"][quarter - 1]} quarter of ${year}`;

/** How exact a share is: "± 3.9 points" */
export const formatPoints = (points: number) => `±${NO_BREAK}${points.toFixed(1)}${NO_BREAK}points`;

/** "Chicago City (North)--Lake View & Lincoln Park" -> the neighbourhoods, and what they are a part of. A name has one to three parts. */
export function splitDistrict(name: string): { title: string; within?: string } {
  const [title, ...within] = name.split("--").reverse();
  return within.length > 0 ? { title: title!, within: within.join(", ") } : { title: name };
}

export const isDivision = (name: string) => name.endsWith(DIVISION);

/** "Boston, MA (MSAD)" -> "Boston, MA" */
export const formatMetro = (name: string) => name.replace(DIVISION, "");
