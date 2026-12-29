import { Divider } from "@astryxdesign/core/Divider";
import { Layout, LayoutContent } from "@astryxdesign/core/Layout";
import { Link } from "@astryxdesign/core/Link";
import { HStack, VStack } from "@astryxdesign/core/Stack";
import { Heading, Text } from "@astryxdesign/core/Text";
import type { ReactNode } from "react";

import { useIsPhone } from "../lib/useScreen.ts";

export const CODE_URL = "https://github.com/AAliasghar/us-housing-rates";

interface Props {
  /** The text of the browser tab. */
  tab: string;
  title: string;
  /** What stands above the title, such as the way back. */
  above?: ReactNode;
  /** The lines below the title. */
  intro: ReactNode;
  children: ReactNode;
}

/** Title, content and the source of the data, the same on every page. */
export function PageLayout({ tab, title, above, intro, children }: Props) {
  return (
    <Layout height="auto" contentWidth={1360}>
      <title>{tab}</title>
      <LayoutContent padding={useIsPhone() ? 4 : 6} isScrollable={false}>
        <VStack gap={6}>
          <VStack gap={2} maxWidth={760}>
            {above}
            <Heading level={1} type="display-3" weight="semibold" textWrap="balance">
              {title}
            </Heading>
            {intro}
          </VStack>
          {children}
          <Divider />
          <VStack gap={2} maxWidth={760}>
            <Text type="supporting">
              Sources: house price index of the Federal Housing Finance Agency, and American Community Survey of the US Census Bureau, both in the public
              domain. Neither agency has checked or endorsed this page. This is not financial or home-buying advice.
            </Text>
            <HStack gap={4}>
              <Link type="supporting" href="#/method">
                Method and limits
              </Link>
              <Link type="supporting" href={CODE_URL}>
                Code on GitHub
              </Link>
            </HStack>
          </VStack>
        </VStack>
      </LayoutContent>
    </Layout>
  );
}
