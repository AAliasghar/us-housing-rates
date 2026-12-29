import { Button } from "@astryxdesign/core/Button";
import { Card } from "@astryxdesign/core/Card";
import { Link } from "@astryxdesign/core/Link";
import { SegmentedControl, SegmentedControlItem } from "@astryxdesign/core/SegmentedControl";
import { Slider } from "@astryxdesign/core/Slider";
import { Stack, StackItem, VStack } from "@astryxdesign/core/Stack";
import { Text } from "@astryxdesign/core/Text";

import type { MonthlyRate } from "../data.ts";
import { HIGHEST_RATE, LOWEST_RATE } from "../lib/affordability.ts";
import { formatMonth, formatRate } from "../lib/format.ts";
import { useIsPhone } from "../lib/useScreen.ts";
import { useSettings } from "../settings.ts";

const SURVEY_URL = "https://www.freddiemac.com/pmms";
const FRED_URL = "https://fred.stlouisfed.org/series/MORTGAGE30US";

/** Where the interest rate starts, and who measured it. */
function RateNote({ latest }: { latest: MonthlyRate | null }) {
  if (!latest)
    return (
      <Text type="supporting">
        The page starts with 7% as a round example. Freddie Mac publishes{" "}
        <Link type="supporting" href={SURVEY_URL} isExternalLink hasUnderline>
          this week’s average rate
        </Link>
        .
      </Text>
    );
  return (
    <Text type="supporting">
      The interest rate starts at the real average of {formatMonth(latest.year, latest.month)}: {formatRate(latest.rate)} for a 30-year loan, from{" "}
      {latest.weeks === 1 ? "one weekly rate" : `${latest.weeks} weekly rates`} of Freddie Mac’s survey, taken from{" "}
      <Link type="supporting" href={FRED_URL} isExternalLink hasUnderline>
        FRED
      </Link>
      .
    </Text>
  );
}

/** The loan the reader wants to look at. It is the same on every page. */
export function LoanSettings() {
  const isPhone = useIsPhone();
  const { settings, change, latestRate } = useSettings();
  return (
    <Card padding={isPhone ? 4 : 5}>
      <VStack gap={4}>
        <Stack direction={isPhone ? "vertical" : "horizontal"} gap={isPhone ? 5 : 8}>
          <StackItem size="fill">
            <Slider
              label="Interest rate"
              value={settings.rate}
              onChange={(rate: number) => change({ rate })}
              min={LOWEST_RATE}
              max={HIGHEST_RATE}
              step={0.25}
              marks={latestRate ? [{ value: latestRate.rate }] : undefined}
              formatValue={formatRate}
              valueDisplay="text"
              width="100%"
            />
          </StackItem>
          <StackItem size="fill">
            <Slider
              label="Down payment"
              value={settings.downPayment}
              onChange={(downPayment: number) => change({ downPayment })}
              min={0}
              max={50}
              step={5}
              formatValue={formatRate}
              valueDisplay="text"
              width="100%"
            />
          </StackItem>
          <VStack gap={1}>
            <Text type="label" color="secondary" aria-hidden="true">
              Loan
            </Text>
            <SegmentedControl
              label="Length of the loan"
              value={String(settings.years)}
              onChange={(years) => change({ years: Number(years) })}
              layout={isPhone ? "fill" : "hug"}
            >
              <SegmentedControlItem value="15" label="15 years" />
              <SegmentedControlItem value="30" label="30 years" />
            </SegmentedControl>
          </VStack>
        </Stack>
        <Stack direction={isPhone ? "vertical" : "horizontal"} gap={3} vAlign={isPhone ? undefined : "center"}>
          <RateNote latest={latestRate} />
          {latestRate && settings.rate !== latestRate.rate && (
            <Button label={`Back to ${formatRate(latestRate.rate)}`} size="sm" variant="secondary" onClick={() => change({ rate: latestRate.rate })} />
          )}
        </Stack>
      </VStack>
    </Card>
  );
}
