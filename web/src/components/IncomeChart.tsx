// How many metro areas there are for each share of income: one bar for every 2.5 percentage points.
// The pointer or the arrow keys show the numbers of a bar. A click, a tap or Enter lists its metro areas.

import { Card } from "@astryxdesign/core/Card";
import { HStack, VStack } from "@astryxdesign/core/Stack";
import { Text } from "@astryxdesign/core/Text";
import { focusOutlineStyles } from "@astryxdesign/core/utils";
import { type KeyboardEvent, type MouseEvent, useState } from "react";

import { useKeptState } from "../backButton.ts";
import { BURDEN_LIMIT, isAbove } from "../lib/affordability.ts";
import { type Bin, binIndex, countBins, END } from "../lib/bins.ts";
import { formatCount } from "../lib/format.ts";
import type { Place } from "../lib/places.ts";
import { niceTicks } from "../lib/scale.ts";
import { useIsPhone } from "../lib/useScreen.ts";
import { useWidth } from "../lib/useWidth.ts";
import { BarPlaces } from "./BarPlaces.tsx";
import { ABOVE, BELOW } from "./colors.ts";
import { LegendItem } from "./LegendItem.tsx";

const QUIET = "var(--color-text-secondary)";
const LABEL = { fontSize: "var(--font-size-sm)", fontVariantNumeric: "tabular-nums" };

const describeBin = ({ from, to }: Bin) => (to === END ? `more than ${from}% of income` : `${from}% to ${to}% of income`);
const describeCount = (count: number) => `${formatCount(count)} metro ${count === 1 ? "area" : "areas"}`;

/** `here` is the metro area of the page: the chart shows its bar. */
export function IncomeChart({ places, here }: { places: Place[]; here?: Place }) {
  const isPhone = useIsPhone();
  const [ref, width] = useWidth<HTMLElement>();
  const [active, setActive] = useState<number | null>(null);
  // Kept, so that Back from a metro area shows the same list again.
  const [chosen, setChosen] = useKeptState<number | null>("bar", null);

  const bins = countBins(places.map(({ share }) => share));
  const height = isPhone ? 240 : 300;
  const top = 28; // room for the words above the bars
  const bottom = height - 28;
  const left = 36;
  const right = width - 8;
  const ticks = niceTicks(0, Math.max(...bins.map(({ count }) => count)), 5);
  const x = (share: number) => left + (share / END) * (right - left);
  const y = (count: number) => bottom - (count / ticks.at(-1)!) * (bottom - top);

  const hereIndex = here && binIndex(here.share);
  const current = active ?? chosen ?? hereIndex ?? binIndex(BURDEN_LIMIT);
  const indexAt = (event: MouseEvent<SVGSVGElement>) => {
    const position = event.clientX - event.currentTarget.getBoundingClientRect().left;
    const index = Math.floor(((position - left) / (right - left)) * bins.length);
    return index < 0 || index >= bins.length ? null : index;
  };
  // A bar without metro areas closes the list.
  const choose = (index: number | null) => setChosen(index !== null && bins[index]!.count > 0 ? index : null);
  const marked = active ?? chosen ?? hereIndex;
  const onKeyDown = (event: KeyboardEvent) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      return choose(current);
    }
    const steps: Record<string, number> = { ArrowRight: current + 1, ArrowLeft: current - 1, Home: 0, End: bins.length - 1 };
    const next = steps[event.key];
    if (next === undefined) return;
    event.preventDefault();
    setActive(Math.min(bins.length - 1, Math.max(0, next)));
  };

  return (
    <VStack gap={3}>
      <VStack
        ref={ref}
        xstyle={focusOutlineStyles.focusVisible}
        style={{ position: "relative", minHeight: height, borderRadius: "var(--radius-element)" }}
        role="slider"
        tabIndex={0}
        aria-label="Number of metro areas for each share of income. The arrow keys go from bar to bar, Enter lists the metro areas of a bar."
        aria-valuemin={0}
        aria-valuemax={bins.length - 1}
        aria-valuenow={current}
        aria-valuetext={`${describeBin(bins[current]!)}: ${describeCount(bins[current]!.count)}`}
        onKeyDown={onKeyDown}
        onBlur={() => setActive(null)}
      >
        {width > 0 && (
          <svg
            width="100%"
            height={height}
            viewBox={`0 0 ${width} ${height}`}
            style={{ display: "block", cursor: active !== null && bins[active]!.count > 0 ? "pointer" : "default", touchAction: "pan-y" }}
            onPointerMove={(event) => event.pointerType === "mouse" && setActive(indexAt(event))}
            onPointerLeave={(event) => event.pointerType === "mouse" && setActive(null)}
            onPointerUp={(event) => setActive(indexAt(event))}
            onClick={(event) => choose(indexAt(event))}
          >
            {ticks.map((tick) => (
              <g key={tick}>
                <line x1={left} x2={right} y1={y(tick)} y2={y(tick)} stroke={tick === 0 ? "var(--color-border-emphasized)" : "var(--color-border)"} />
                <text x={left - 8} y={y(tick)} dy="0.32em" textAnchor="end" fill={QUIET} style={LABEL}>
                  {tick}
                </text>
              </g>
            ))}
            {[0, 15, 30, 45, 60, 75].map((share) => (
              <text key={share} x={x(share)} y={height - 8} textAnchor="middle" fill={QUIET} style={LABEL}>
                {share}%
              </text>
            ))}
            {bins.map(({ from, to, count }, i) => {
              if (count === 0) return null;
              const [start, end] = [x(from) + 1, x(to) - 1];
              const corner = Math.min(4, (end - start) / 2, bottom - y(count));
              const isQuiet = marked !== undefined && marked !== i;
              return (
                <path
                  key={from}
                  d={`M${start},${bottom}V${y(count) + corner}Q${start},${y(count)} ${start + corner},${y(count)}H${end - corner}Q${end},${y(count)} ${end},${y(count) + corner}V${bottom}Z`}
                  fill={from >= BURDEN_LIMIT ? ABOVE : BELOW}
                  opacity={isQuiet ? 0.45 : 1}
                />
              );
            })}
            <line x1={x(BURDEN_LIMIT)} x2={x(BURDEN_LIMIT)} y1={top - 8} y2={bottom} stroke={QUIET} strokeWidth={2} />
            <text x={x(BURDEN_LIMIT) + 8} y={top - 12} dy="0.32em" fill={QUIET} style={LABEL}>
              30% of income
            </text>
          </svg>
        )}
        {active !== null && width > 0 && <ChartTooltip bin={bins[active]!} x={(x(bins[active]!.from) + x(bins[active]!.to)) / 2} width={width} />}
      </VStack>
      <HStack gap={4} wrap="wrap">
        <LegendItem color={BELOW} label={`Up to 30%: ${describeCount(places.filter((place) => !isAbove(place)).length)}`} />
        <LegendItem color={ABOVE} label={`Above 30%: ${describeCount(places.filter(isAbove).length)}`} />
        {here && marked === hereIndex && <Text type="supporting">The highlighted bar includes {here.name}.</Text>}
      </HStack>
      {chosen !== null && bins[chosen]!.count > 0 && (
        <BarPlaces
          key={chosen}
          title={`${describeCount(bins[chosen]!.count)} at ${describeBin(bins[chosen]!)}`}
          places={places.filter(({ share }) => binIndex(share) === chosen)}
          here={here?.code}
          onClose={() => setChosen(null)}
        />
      )}
    </VStack>
  );
}

function ChartTooltip({ bin, x, width }: { bin: Bin; x: number; width: number }) {
  return (
    <Card
      padding={3}
      elevation="med"
      aria-hidden="true"
      style={{ position: "absolute", top: 32, pointerEvents: "none", ...(x < width / 2 ? { left: x + 12 } : { right: width - x + 12 }) }}
    >
      <VStack gap={1}>
        <Text weight="semibold" textWrap="nowrap">
          {describeCount(bin.count)}
        </Text>
        <Text type="supporting" textWrap="nowrap">
          {describeBin(bin)}
        </Text>
      </VStack>
    </Card>
  );
}
