import { HStack, StackItem } from "@astryxdesign/core/Stack";
import { pixel, proportional, Table, type TableColumn } from "@astryxdesign/core/Table";
import { Text } from "@astryxdesign/core/Text";

import { formatDollars, formatRate, formatShare } from "../lib/format.ts";
import { useIsPhone } from "../lib/useScreen.ts";
import { numberColumn } from "./columns.tsx";
import { ShareBar } from "./ShareBar.tsx";

export type RateRow = {
  rate: number;
  isChosen: boolean;
  payment: number;
  share: number;
  /** How many metro areas are above 30%, in the table of all metro areas. */
  above?: number;
};

/** The same loan at five interest rates. The marker in each bar stands at 30% of income. */
export function RateTable({ label, rows }: { label: string; rows: RateRow[] }) {
  const isPhone = useIsPhone();
  const full = Math.max(40, ...rows.map(({ share }) => share)) * 1.05;
  const hasCounts = rows.some(({ above }) => above !== undefined);
  const columns: TableColumn<RateRow>[] = [
    {
      key: "rate",
      header: isPhone ? "Rate" : "Interest rate",
      width: pixel(isPhone ? 64 : 120),
      renderCell: ({ rate, isChosen }) => (
        <Text weight={isChosen ? "semibold" : "normal"} hasTabularNumbers>
          {formatRate(rate)}
        </Text>
      ),
    },
    numberColumn("payment", isPhone ? "A month" : "Payment a month", ({ payment }) => formatDollars(payment), pixel(isPhone ? 92 : 150)),
    {
      key: "share",
      header: "Share of income",
      align: "end",
      width: proportional(1, { minWidth: 120 }),
      renderCell: ({ share }) => (
        <HStack gap={3} vAlign="center">
          <StackItem size="fill">
            <ShareBar share={share} full={full} />
          </StackItem>
          <Text hasTabularNumbers>{formatShare(share)}</Text>
        </HStack>
      ),
    },
  ];
  if (hasCounts && !isPhone) columns.push(numberColumn("above", "Metro areas above 30%", ({ above }) => String(above), pixel(190)));
  return <Table aria-label={label} columns={columns} data={rows} idKey="rate" />;
}
