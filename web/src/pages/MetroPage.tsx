import { BreadcrumbItem, Breadcrumbs } from "@astryxdesign/core/Breadcrumbs";
import { MetadataList, MetadataListItem } from "@astryxdesign/core/MetadataList";
import { Text } from "@astryxdesign/core/Text";
import { Suspense, use } from "react";

import { Districts } from "../components/Districts.tsx";
import { FigureCards } from "../components/FigureCards.tsx";
import { IncomeChart } from "../components/IncomeChart.tsx";
import { LoanSettings } from "../components/LoanSettings.tsx";
import { PageLayout } from "../components/PageLayout.tsx";
import { PageSection } from "../components/PageSection.tsx";
import { RateTable } from "../components/RateTable.tsx";
import { loadDistricts, loadMetros, type Metro, type MetroFile } from "../data.ts";
import { calculate, nearbyRates } from "../lib/affordability.ts";
import { formatCount, formatDollars, formatEstimate, formatGrowth, formatMetro, formatPrice, formatQuarter, formatRate, formatShare, isDivision } from "../lib/format.ts";
import { metroPlace } from "../lib/places.ts";
import { useIsPhone } from "../lib/useScreen.ts";
import { useSettings } from "../settings.ts";
import { UnknownMetroPage } from "./NotFoundPage.tsx";

export default function MetroPage({ code }: { code: string }) {
  const file = use(loadMetros());
  const metro = file.metros.find((item) => item.code === code);
  return metro ? <MetroDetails file={file} metro={metro} /> : <UnknownMetroPage code={code} />;
}

function MetroDetails({ file, metro }: { file: MetroFile; metro: Metro }) {
  const { settings } = useSettings();
  const isPhone = useIsPhone();
  const name = formatMetro(metro.name);
  const results = file.metros.map((item) => calculate(item, settings));
  const { payment, share } = results.find(({ code }) => code === metro.code)!;
  const places = results.map(metroPlace);
  const higher = results.filter((result) => result.share > share).length;
  return (
    <PageLayout
      tab={`${name}: mortgage payment and income · US housing`}
      title={name}
      above={
        <Breadcrumbs variant="supporting">
          <BreadcrumbItem href="#/">All metro areas</BreadcrumbItem>
          <BreadcrumbItem isCurrent>{name}</BreadcrumbItem>
        </Breadcrumbs>
      }
      intro={
        <Text>
          At {formatRate(settings.rate)} interest, the mortgage on a typical home here takes {formatShare(share)} of a typical income before tax. The share is
          higher in {formatCount(higher)} of the {formatCount(file.metros.length)} metro areas.
          {isDivision(metro.name) && " This is one part of a very large metro area, which the statistics split up."}
        </Text>
      }
    >
      <LoanSettings />
      <FigureCards
        figures={[
          { label: "Share of income", value: formatShare(share), note: "without taxes and insurance" },
          { label: "Payment a month", value: formatDollars(payment), note: `for ${settings.years} years` },
          { label: "Typical home price", value: formatPrice(metro.home_price), note: formatQuarter(file.price_year, file.price_quarter) },
          { label: "Typical income a year", value: formatDollars(metro.household_income), note: `per household, ${file.survey_year}` },
        ]}
      />
      <Suspense>
        <DistrictSection metro={metro} year={file.survey_year} />
      </Suspense>
      <PageSection title="At other interest rates" description="The chosen rate and up to 2 points less or more. The line in each bar stands at 30% of income.">
        <RateTable
          label="At other interest rates"
          rows={nearbyRates(settings.rate).map((rate) => ({ ...calculate(metro, { ...settings, rate }), rate, isChosen: rate === settings.rate }))}
        />
      </PageSection>
      <PageSection title="Compared with all metro areas" description={`Each bar counts metro areas with a similar share of income. ${isPhone ? "Tap" : "Click"} a bar to see their names.`}>
        <IncomeChart places={places} here={places.find(({ code }) => code === metro.code)!} />
      </PageSection>
      <PageSection title="The numbers behind it" description="Census asks a sample of households, so its numbers have a margin of error: the true value is within it in 9 of 10 cases.">
        <Numbers file={file} metro={metro} />
      </PageSection>
    </PageLayout>
  );
}

/** Only for a metro area with several districts: one is no comparison. */
function DistrictSection({ metro, year }: { metro: Metro; year: number }) {
  const districts = use(loadDistricts()).filter(({ metro: code }) => code === metro.code);
  if (districts.length < 2) return null;
  return (
    <PageSection title={`The ${formatCount(districts.length)} districts of this area`} description="Districts of about 100,000 people or more, drawn by the Census Bureau.">
      <Districts metro={metro} districts={districts} year={year} />
    </PageSection>
  );
}

function Numbers({ file, metro }: { file: MetroFile; metro: Metro }) {
  const quarter = formatQuarter(file.price_year, file.price_quarter);
  return (
    <MetadataList label={useIsPhone() ? { position: "top" } : { position: "start", width: 240 }}>
      <MetadataListItem label={`Home value, ${file.survey_year}`}>
        <Text>{formatEstimate(metro.home_value, metro.home_value_margin)}, half of the homes are worth less (Census)</Text>
      </MetadataListItem>
      <MetadataListItem label="Change since then">
        <Text>
          {formatGrowth(metro.price_growth)} from the {file.survey_year} average to the {quarter} (FHFA)
        </Text>
      </MetadataListItem>
      <MetadataListItem label="Home price now">
        <Text>{formatDollars(metro.home_price)}, the two lines above together</Text>
      </MetadataListItem>
      <MetadataListItem label={`Household income, ${file.survey_year}`}>
        <Text>{formatEstimate(metro.household_income, metro.household_income_margin)} a year, half of the households earn less (Census)</Text>
      </MetadataListItem>
      {metro.rent !== null && (
        <MetadataListItem label={`Rent, ${file.survey_year}`}>
          <Text>{formatEstimate(metro.rent, metro.rent_margin)} a month with utilities, half of the renters pay less (Census)</Text>
        </MetadataListItem>
      )}
    </MetadataList>
  );
}
