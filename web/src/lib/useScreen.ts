// How much room there is. Everything that changes with the width of the window asks here.

import { useMediaQuery } from "@astryxdesign/core/hooks";

/** One column, less padding, and only the most important numbers in the tables. */
export const useIsPhone = () => useMediaQuery("(max-width: 640px)");

/** Room for every column of the tables. */
export const useIsWide = () => useMediaQuery("(min-width: 1100px)");
