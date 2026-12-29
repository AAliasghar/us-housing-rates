import { Text } from "@astryxdesign/core/Text";
import { Suspense, use, useMemo } from "react";

import { FigureCards } from "../components/FigureCards.tsx";
import { IncomeChart } from "../components/IncomeChart.tsx";
import { LoanSettings } from "../components/LoanSettings.tsx";
import { CountryMap } from "../components/CountryMap.tsx";
import { PageLayout } from "../components/PageLayout.tsx";
import { PageSection } from "../components/PageSection.tsx";
import { PlaceTable } from "../components/PlaceTable.tsx";
import { RateTable } from "../components/RateTable.tsx";
import { loadMetros } from "../data.ts";
import { calculate, isAbove, median, nearbyRates } from "../lib/affordability.ts";
import { formatCount, formatDollars, formatPrice, formatQuarter, formatRate, formatShare } from "../lib/format.ts";
import { metroPlace } from "../lib/places.ts";
import { useIsPhone } from "../lib/useScreen.ts";
import { useSettings } from "../settings.ts";

export default function OverviewPage() {
  const file = use(loadMetros());
  const { settings } = useSettings();
  const isPhone = useIsPhone();
  const rates = useMemo(
    () =>
      nearbyRates(settings.rate).map((rate) => {
        const results = file.metros.map((metro) => calculate(metro, { ...settings, rate }));
        return {
          rate,
          results,
          isChosen: rate === settings.rate,
          payment: median(results.map(({ payment }) => payment)),
          share: median(results.map(({ share }) => share)),
          above: results.filter(isAbove).length,
        };
      }),
    [file, settings],
  );
  const now = rates[2]!;
  const places = useMemo(() => now.results.map(metroPlace), [now]);
  const total = formatCount(file.metros.length);
  return (
    <PageLayout
      tab="US housing: mortgage payments and incomes by metro area"
      title="How much of a typical income goes to the mortgage on a typical home?"
      intro={
        <>
          <Text>
            For {total} US metro areas, this page calculates the monthly mortgage payment on a typical home and compares it with what a typical household there
            earns before tax. Move the interest rate to see what changes.
          </Text>
          <Text type="supporting">
            Home prices: {formatQuarter(file.price_year, file.price_quarter)}. Incomes: {file.survey_year}. Taxes and insurance are not included.
          </Text>
        </>
      }
    >
      <LoanSettings />
      <PageSection
        title="Choose a metro area on the map"
        description={`The color shows how much of a typical income the mortgage takes at ${formatRate(settings.rate)}: blue up to 30%, orange above.`}
      >
        <Suspense fallback={<Text color="secondary">Loading the map</Text>}>
          <CountryMap places={places} />
        </Suspense>
      </PageSection>
      <FigureCards
        figures={[
          { label: "Share of income", value: formatShare(now.share), note: "median of all metro areas" },
          { label: "Payment a month", value: formatDollars(now.payment), note: "median of all metro areas" },
          { label: "Above 30% of income", value: formatCount(now.above), note: `of ${total} metro areas` },
          { label: "Typical home price", value: formatPrice(median(file.metros.map((metro) => metro.home_price))), note: "median of all metro areas" },
        ]}
      />
      <PageSection
        title={`Metro areas at ${formatRate(settings.rate)}`}
        description={`Each bar counts metro areas. ${isPhone ? "Tap" : "Click"} a bar to see their names. The US housing department calls a household cost burdened when housing takes more than 30% of its income.`}
      >
        <IncomeChart places={places} />
      </PageSection>
      <PageSection title="At other interest rates" description="The middle value of all metro areas, at the chosen rate and up to 2 points less or more. The line in each bar stands at 30%.">
        <RateTable label="At other interest rates" rows={rates} />
      </PageSection>
      <PageSection title="All metro areas" description={`${isPhone ? "" : "The line in each bar stands at 30% of income. "}Choose a metro area to see its numbers.`}>
        <PlaceTable label="Metro areas" places={places} kind={["metro area", "metro areas"]} priceTitle="Home price" example="City or state, e.g. TX" />
      </PageSection>
    </PageLayout>
  );
}
