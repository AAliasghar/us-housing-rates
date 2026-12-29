import { Card } from "@astryxdesign/core/Card";
import { Grid } from "@astryxdesign/core/Grid";
import type { ComponentProps } from "react";

import { Figure } from "./Figure.tsx";

/** A row of large numbers; two beside each other on a phone. */
export function FigureCards({ figures }: { figures: ComponentProps<typeof Figure>[] }) {
  return (
    <Grid columns={{ minWidth: 150, max: 4, repeat: "fit" }} gap={3}>
      {figures.map((figure) => (
        <Card key={figure.label} padding={4}>
          <Figure {...figure} />
        </Card>
      ))}
    </Grid>
  );
}
