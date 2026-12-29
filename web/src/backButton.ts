// What the Back button brings back: the place on the page, and what the reader searched, sorted or opened there.
// The browser cannot do that here, because the content of a page arrives after its address.

import { useEffect, useRef, useState } from "react";

import type { Route } from "./router.ts";

const positions = new Map<number, number>();
const kept = new Map<string, unknown>();

/** The number of the open entry in the history of this tab. A link makes a new entry without a number, Back opens an old one. */
function openEntry(): number {
  const known: unknown = history.state?.entry;
  if (typeof known === "number") return known;
  const entry = Date.now();
  history.replaceState({ entry }, "");
  return entry;
}

/**
 * A new page starts at its top, an old one where the reader left it.
 * `shown` is the page on the screen. It can be a moment older than the address, while the data of the next page loads.
 */
export function usePagePosition(shown: Route) {
  const entry = useRef<number | null>(null);

  useEffect(() => {
    history.scrollRestoration = "manual";
    const remember = () => entry.current !== null && positions.set(entry.current, scrollY);
    addEventListener("hashchange", remember);
    return () => removeEventListener("hashchange", remember);
  }, []);

  useEffect(() => {
    const isFirst = entry.current === null;
    entry.current = openEntry();
    if (isFirst) return;
    const position = positions.get(entry.current);
    if (position !== undefined) scrollTo(0, position);
    else if (shown.page !== "method" || !shown.section) scrollTo(0, 0); // that page goes to its section itself
    // Screen readers go on in the new page, not on a link that no longer exists.
    document.querySelector<HTMLElement>("[role=main]")?.focus({ preventScroll: true });
  }, [shown]);
}

/** Like useState, but Back brings the value back. The name says which value of the page it is. */
export function useKeptState<T>(name: string, initial: T) {
  const [value, setValue] = useState(() => (kept.get(`${history.state?.entry} ${name}`) as T | undefined) ?? initial);
  const keep = (next: T) => {
    kept.set(`${openEntry()} ${name}`, next);
    setValue(next);
  };
  return [value, keep] as const;
}
