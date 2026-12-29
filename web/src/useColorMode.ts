// Light or dark: the reader's choice if they made one, else the setting of their computer.

import { useState } from "react";

export type ColorMode = "light" | "dark";

const KEY = "housing-theme";

function savedMode(): ColorMode | "system" {
  try {
    const saved = localStorage.getItem(KEY);
    return saved === "light" || saved === "dark" ? saved : "system";
  } catch {
    return "system"; // the browser blocks storage
  }
}

export function useColorMode() {
  const [mode, setMode] = useState(savedMode);
  const choose = (next: ColorMode) => {
    setMode(next);
    try {
      localStorage.setItem(KEY, next);
    } catch {
      // Storage is blocked: the choice lasts for this visit.
    }
  };
  return [mode, choose] as const;
}
