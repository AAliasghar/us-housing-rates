// The interest rate, down payment and years that the reader chose. They stay the same from page to page.

import { createContext, useContext } from "react";

import type { MonthlyRate } from "./data.ts";
import { DEFAULTS, type Settings } from "./lib/affordability.ts";

type Shared = {
  settings: Settings;
  change: (next: Partial<Settings>) => void;
  /** Where the interest rate starts, or null when it starts at the round example. */
  latestRate: MonthlyRate | null;
};

export const SettingsContext = createContext<Shared>({ settings: DEFAULTS, change: () => {}, latestRate: null });

export const useSettings = () => useContext(SettingsContext);
