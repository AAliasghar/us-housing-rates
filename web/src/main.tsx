import "@astryxdesign/core/reset.css";
import "@astryxdesign/core/astryx.css";
import "@astryxdesign/theme-neutral/fonts.css";
import "./theme/housing.css";

import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import { App } from "./App.tsx";
import { loadRate } from "./data.ts";

// The slider starts at this rate, so it has to be here before the first page.
const latestRate = await loadRate();

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App latestRate={latestRate} />
  </StrictMode>,
);
