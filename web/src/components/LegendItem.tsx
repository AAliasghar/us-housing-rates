import { HStack } from "@astryxdesign/core/Stack";
import { Text } from "@astryxdesign/core/Text";

/** A color of a chart or of the map, and what it means. */
export function LegendItem({ color, label }: { color: string; label: string }) {
  return (
    <HStack gap={1.5} vAlign="center">
      <svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true">
        <rect width="12" height="12" rx="2" fill={color} />
      </svg>
      <Text type="supporting">{label}</Text>
    </HStack>
  );
}
