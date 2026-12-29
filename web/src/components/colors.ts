import { BURDEN_LIMIT } from "../lib/affordability.ts";

export const BELOW = "var(--color-accent)";
export const ABOVE = "var(--color-data-categorical-orange)";

export const shareColor = (share: number) => (share > BURDEN_LIMIT ? ABOVE : BELOW);

const token = (name: string) => `var(--color-data-${name})`;
const pair = (light: string, dark: string) => `light-dark(${light}, ${dark})`;

/** The map: the further from 30% of income, the stronger the color. On a dark page strong means bright. */
export const STEP_COLORS = [
  pair(token("blue-4"), token("blue-2")),
  pair(token("blue-3"), token("blue-3")),
  pair("#7fb6ff", token("blue-4")), // a little darker than blue-2, which is too pale on white
  pair(token("orange-2"), token("orange-4")),
  pair(token("orange-3"), token("orange-3")),
  pair(token("orange-4"), token("orange-2")),
];
