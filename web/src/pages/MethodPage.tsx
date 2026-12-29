import { CodeBlock } from "@astryxdesign/core/CodeBlock";
import { Link } from "@astryxdesign/core/Link";
import { List, ListItem } from "@astryxdesign/core/List";
import { Outline } from "@astryxdesign/core/Outline";
import { HStack, StackItem, VStack } from "@astryxdesign/core/Stack";
import { Heading, Text } from "@astryxdesign/core/Text";
import { type ReactNode, useEffect } from "react";

import { PageLayout } from "../components/PageLayout.tsx";
import { useIsWide } from "../lib/useScreen.ts";

const EXAMPLE = `price         250,000 dollars
down payment  20%, so the loan is 200,000 dollars
rate          7% a year, so 0.5833% a month
payments      30 years x 12 = 360

payment = loan x r / (1 - (1 + r) ^ -360) = 1,331 dollars a month

income        80,000 dollars a year, so 6,667 dollars a month
share         1,331 / 6,667 = 20.0%`;

const SECTIONS: { id: string; title: string; content: ReactNode }[] = [
  {
    id: "calculation",
    title: "The calculation",
    content: (
      <>
        <Text as="p">Plain arithmetic, no model and no forecast. The payment is the same every month until the loan is paid off:</Text>
        <CodeBlock code={EXAMPLE} language="text" width="100%" hasLanguageLabel={false} />
        <Text as="p">“Typical” always means the median: half of the homes cost less, and half of the households earn less.</Text>
      </>
    ),
  },
  {
    id: "price",
    title: "The home price",
    content: (
      <>
        <Text as="p">We found no free official source with current home prices in dollars for every metro area. This page puts two sources together:</Text>
        <Points
          isOrdered
          items={[
            <>
              The{" "}
              <Link href="https://www.census.gov/programs-surveys/acs" hasUnderline>
                American Community Survey
              </Link>{" "}
              of the Census Bureau gives the median home value in dollars. It appears once a year, and owners estimate the value of their home themselves.
            </>,
            <>
              The{" "}
              <Link href="https://www.fhfa.gov/data/hpi" hasUnderline>
                house price index
              </Link>{" "}
              of the Federal Housing Finance Agency (FHFA) appears every quarter. It is not in dollars, but it shows how much prices have changed.
            </>,
          ]}
        />
        <Text as="p">
          The home value of the survey year is multiplied by the change of the index since then. Example: 250,000 dollars in 2025, and an index 2% above its
          2025 average, give 255,000 dollars. The survey runs all year, so the starting point is the average of the four quarters.
        </Text>
      </>
    ),
  },
  {
    id: "income",
    title: "The income",
    content: (
      <Text as="p">
        The median income of all households in the metro area, before tax, from the same Census survey. It counts owners and renters. It is not moved forward to
        the current quarter, because no official source says how incomes changed in every metro area since then. If incomes rose, the true share is a little
        lower.
      </Text>
    ),
  },
  {
    id: "rate",
    title: "The mortgage rate",
    content: (
      <Text as="p">
        You choose it. On the author’s computer the slider starts at the newest monthly average: the weekly rates of that month from{" "}
        <Link href="https://fred.stlouisfed.org/series/MORTGAGE30US" isExternalLink hasUnderline>
          FRED
        </Link>
        , averaged by the pipeline. They come from a survey by{" "}
        <Link href="https://www.freddiemac.com/pmms" isExternalLink hasUnderline>
          Freddie Mac
        </Link>
        , which owns the copyright, so the rate is not part of the public files. Without it, the slider starts at 7% as a round example. The average is for 30-year
        loans; 15-year loans usually have a lower rate. There is no free official rate per metro area, and the rate of a real loan also depends on the buyer.
      </Text>
    ),
  },
  {
    id: "limit",
    title: "The line at 30%",
    content: (
      <Text as="p">
        The US Department of Housing and Urban Development (HUD) calls a household cost burdened when housing takes more than 30% of its income. HUD counts all
        housing costs. This page counts only the mortgage payment, so it shows fewer metro areas above the line than there would be with taxes and insurance.
      </Text>
    ),
  },
  {
    id: "areas",
    title: "The metro areas",
    content: (
      <Points
        items={[
          "A metropolitan area is a city with the counties around it that belong together by commuting. The US government redraws the areas every few years.",
          "FHFA splits the 13 largest areas into parts, for example New York into four. The page uses these parts too, because prices inside such an area differ a lot.",
          "Both sources must use the same code and the same name for an area. If they do not, the area is left out, and the build prints a warning. At the moment all 410 areas of FHFA match.",
          "Not included: areas without an FHFA index (in Puerto Rico, and Eagle Pass in Texas), smaller towns and the countryside.",
        ]}
      />
    ),
  },
  {
    id: "districts",
    title: "The districts",
    content: (
      <Points
        items={[
          "The Census Bureau divides every state into districts of about 100,000 people or more. Their official name is Public Use Microdata Areas (PUMAs). The current ones are from 2020.",
          "A district belongs to the metro area that holds at least half of its land. A metro area shows its districts when it has two or more.",
          "No official price index covers these districts. So they use the home value of the survey year, while the metro area uses the price of the newest quarter. Compare districts with each other, or with the share of the whole area that is given above their map.",
          "The number after ± says how exact a share is. It combines the margins of error of the home value and the income, with the approximation that Census recommends. Two districts with a small difference may really be equal.",
          "Home values count only homes that owners live in. In some districts, for example in the Bronx, few people own their home. The share is then very high, but it does not say what most households there pay.",
          "Census does not publish exact values above 3 million dollars for a home or 250,000 dollars for an income. Three districts are above one of these limits and are gray on the map.",
        ]}
      />
    ),
  },
  {
    id: "limits",
    title: "What this page cannot tell",
    content: (
      <Points
        items={[
          "Property tax and insurance are missing. They can add hundreds of dollars a month and differ a lot between states.",
          "The typical household is not the typical buyer. Many households with a middle income rent, or bought their home long ago at a lower price.",
          "Census numbers come from a sample. Every page of a metro area shows the margin of error, and it is large in small areas.",
          "FHFA’s index covers homes with a mortgage bought by Fannie Mae or Freddie Mac, and it includes refinancing. In small areas it can jump from quarter to quarter.",
          "The page shows an arithmetic comparison. It does not say what causes prices or what will happen to them.",
        ]}
      />
    ),
  },
  {
    id: "data",
    title: "The data",
    content: (
      <Text as="p">
        All numbers of this page are in two files:{" "}
        <Link href="data/metros.json" hasUnderline>
          metro areas
        </Link>{" "}
        and{" "}
        <Link href="data/districts.json" hasUnderline>
          districts
        </Link>
        . The code that builds them is on GitHub, under the MIT licence. The shapes on the maps are the Census Bureau’s boundary files, made simpler. All sources
        are works of the US government in the public domain.
      </Text>
    ),
  },
];

function Points({ items, isOrdered = false }: { items: ReactNode[]; isOrdered?: boolean }) {
  return (
    <List listStyle={isOrdered ? "decimal" : "disc"} edge="flush">
      {items.map((point, i) => (
        <ListItem key={i} label={<Text wordBreak="break-word">{point}</Text>} />
      ))}
    </List>
  );
}

export default function MethodPage({ section }: { section: string | undefined }) {
  const isWide = useIsWide();
  const contents = <Outline label="On this page" items={SECTIONS.map(({ id, title }) => ({ id, label: title, level: 1 }))} />;

  // An address such as "#limits" opens the page at that heading.
  useEffect(() => {
    if (section) document.getElementById(section)?.scrollIntoView();
  }, [section]);

  return (
    <PageLayout tab="Method and limits · US housing" title="Method and limits" intro={<Text>Where the numbers come from, how they are put together, and what they cannot tell.</Text>}>
      <HStack gap={10} hAlign="between">
        {/* No minimum width: on a phone, a long line of code must not make the column wider than the screen. */}
        <VStack gap={8} maxWidth={760} style={{ minWidth: 0 }}>
          {!isWide && contents}
          {SECTIONS.map(({ id, title, content }) => (
            <VStack key={id} gap={3}>
              <Heading level={2} id={id}>
                {title}
              </Heading>
              {content}
            </VStack>
          ))}
        </VStack>
        {isWide && (
          <StackItem crossAlignSelf="start" style={{ position: "sticky", top: "var(--spacing-6)" }}>
            {contents}
          </StackItem>
        )}
      </HStack>
    </PageLayout>
  );
}
