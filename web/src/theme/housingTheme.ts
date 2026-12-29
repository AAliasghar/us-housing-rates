// The look of the website: Astryx's neutral theme with the project's own colours.
// Each pair is [light mode, dark mode]. After a change here, run `npm run theme`.

import { defineTheme } from "@astryxdesign/core/theme";
import { neutralTheme } from "@astryxdesign/theme-neutral";

export const housingTheme = defineTheme({
  name: "housing",
  extends: neutralTheme,
  tokens: {
    // Links, the selected page and focus rings.
    "--color-accent": ["#1f5fbf", "#7aa7ff"],
    "--color-on-accent": ["#ffffff", "#0c1a33"],
    "--color-text-accent": ["#1f5fbf", "#7aa7ff"],
    "--color-icon-accent": ["#1f5fbf", "#7aa7ff"],
    // Charts: up to 30% of income is blue, above it is orange. Colour-blind readers can tell them apart.
    "--color-data-categorical-orange": ["#d97000", "#d1762b"],
  },
});
