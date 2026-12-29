import { VStack } from "@astryxdesign/core/Stack";
import { Text } from "@astryxdesign/core/Text";

/** One large number with its name and a line about it. */
export function Figure({ label, value, note }: { label: string; value: string; note?: string }) {
  return (
    <VStack gap={1}>
      <Text type="label" color="secondary">
        {label}
      </Text>
      <Text type="display-3" weight="semibold">
        {value}
      </Text>
      {note && <Text type="supporting">{note}</Text>}
    </VStack>
  );
}
