import { Button } from "@astryxdesign/core/Button";
import { Divider } from "@astryxdesign/core/Divider";
import { Grid } from "@astryxdesign/core/Grid";
import { Heading } from "@astryxdesign/core/Heading";
import { Link } from "@astryxdesign/core/Link";
import { HStack, StackItem, VStack } from "@astryxdesign/core/Stack";
import { Text } from "@astryxdesign/core/Text";
import { useState } from "react";

import { formatCount, formatShare } from "../lib/format.ts";
import type { Place } from "../lib/places.ts";
import { useIsPhone } from "../lib/useScreen.ts";

interface Props {
  title: string;
  places: Place[];
  /** The code of the metro area whose page this is. */
  here?: string;
  onClose: () => void;
}

/** The metro areas of one bar, highest share first. */
export function BarPlaces({ title, places, here, onClose }: Props) {
  const limit = useIsPhone() ? 12 : 30;
  const [isLong, setIsLong] = useState(false);
  const sorted = places.toSorted((a, b) => b.share - a.share);
  const shown = isLong ? sorted : sorted.slice(0, limit);
  return (
    <VStack gap={4}>
      <Divider />
      <HStack gap={3} vAlign="center">
        <StackItem size="fill">
          <Heading level={3} aria-live="polite">
            {title}
          </Heading>
        </StackItem>
        <Button label="Close" size="sm" variant="secondary" onClick={onClose} style={{ flexShrink: 0 }} />
      </HStack>
      <Grid columns={{ minWidth: 260 }} columnGap={8} rowGap={2} role="list" aria-label={title}>
        {shown.map(({ code, title: name, href, share }) => (
          <HStack key={code} gap={3} role="listitem">
            <StackItem size="fill">
              {code === here ? (
                <Text weight="semibold">{name} (this page)</Text>
              ) : (
                <Link href={href!}>{name}</Link>
              )}
            </StackItem>
            <Text color="secondary" hasTabularNumbers>
              {formatShare(share)}
            </Text>
          </HStack>
        ))}
      </Grid>
      {shown.length < sorted.length && (
        <HStack>
          <Button label={`Show all ${formatCount(sorted.length)}`} size="sm" variant="secondary" onClick={() => setIsLong(true)} />
        </HStack>
      )}
    </VStack>
  );
}
