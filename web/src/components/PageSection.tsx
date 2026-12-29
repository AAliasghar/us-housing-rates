import { Card } from "@astryxdesign/core/Card";
import { Stack, StackItem, VStack } from "@astryxdesign/core/Stack";
import { Heading, Text } from "@astryxdesign/core/Text";
import type { ReactNode } from "react";

import { useIsPhone } from "../lib/useScreen.ts";

interface Props {
  title: string;
  description?: string;
  /** Controls at the right of the title. */
  actions?: ReactNode;
  children: ReactNode;
}

/** A card with a title: one chart or one table. */
export function PageSection({ title, description, actions, children }: Props) {
  const isPhone = useIsPhone();
  return (
    <Card padding={isPhone ? 4 : 5}>
      <VStack gap={4}>
        <Stack direction={isPhone ? "vertical" : "horizontal"} gap={3}>
          <StackItem size="fill">
            <VStack gap={1}>
              <Heading level={2}>{title}</Heading>
              {description && <Text color="secondary">{description}</Text>}
            </VStack>
          </StackItem>
          {actions}
        </Stack>
        {children}
      </VStack>
    </Card>
  );
}
