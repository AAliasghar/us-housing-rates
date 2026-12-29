import { VStack } from "@astryxdesign/core/Stack";

import { BURDEN_LIMIT } from "../lib/affordability.ts";
import { shareColor } from "./colors.ts";

/** A share of the income as a bar, with a line at 30%. `full` is the share that fills the room. */
export function ShareBar({ share, full }: { share: number; full: number }) {
  const place = (percent: number) => `${Math.min(100, (percent / full) * 100)}%`;
  return (
    <VStack height={18} width="100%" style={{ position: "relative", justifyContent: "center" }} aria-hidden="true">
      <VStack
        height={8}
        width={place(share)}
        style={{ backgroundColor: shareColor(share), borderStartEndRadius: "var(--radius-inner)", borderEndEndRadius: "var(--radius-inner)" }}
      />
      <VStack width={2} height={18} style={{ position: "absolute", insetInlineStart: place(BURDEN_LIMIT), backgroundColor: "var(--color-text-secondary)" }} />
    </VStack>
  );
}
