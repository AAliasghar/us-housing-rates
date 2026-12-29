/** A house. The same drawing is in public/icon.svg. */
export function Logo() {
  const line = { fill: "none", stroke: "var(--color-on-accent)", strokeWidth: 2.5, strokeLinecap: "round", strokeLinejoin: "round" } as const;
  return (
    <svg viewBox="0 0 32 32" width={28} height={28} aria-hidden="true">
      <rect width="32" height="32" rx="7" fill="var(--color-accent)" />
      <path d="M7 16.5 16 8.5l9 8" {...line} />
      <path d="M10.5 17.5V24h11v-6.5" {...line} />
    </svg>
  );
}
