import { Layout, LayoutContent } from "@astryxdesign/core/Layout";
import { Skeleton } from "@astryxdesign/core/Skeleton";
import { VStack } from "@astryxdesign/core/Stack";

import { useIsPhone } from "../lib/useScreen.ts";

/** Grey shapes where the title, the text and the first chart will be. */
export function PageLoading() {
  return (
    <Layout height="auto" contentWidth={1200}>
      <LayoutContent padding={useIsPhone() ? 4 : 6} aria-busy="true" label="Loading">
        <VStack gap={6}>
          <Skeleton width="60%" height={32} />
          <Skeleton width="80%" height={20} index={1} />
          <Skeleton height={320} index={2} />
          <Skeleton height={320} index={3} />
        </VStack>
      </LayoutContent>
    </Layout>
  );
}
