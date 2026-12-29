import { Button } from "@astryxdesign/core/Button";
import { EmptyState } from "@astryxdesign/core/EmptyState";
import { Link } from "@astryxdesign/core/Link";
import { Pagination } from "@astryxdesign/core/Pagination";
import { HStack, Stack, StackItem, VStack } from "@astryxdesign/core/Stack";
import { pixel, proportional, Table, type TableColumn, type TableSortState, useTableSortable, useTableSortableState } from "@astryxdesign/core/Table";
import { Text } from "@astryxdesign/core/Text";
import { TextInput } from "@astryxdesign/core/TextInput";

import { useKeptState } from "../backButton.ts";
import { formatCount, formatDollars, formatPrice, formatShare } from "../lib/format.ts";
import { findPlaces, type Place } from "../lib/places.ts";
import { useIsPhone, useIsWide } from "../lib/useScreen.ts";
import { nameColumn, numberColumn } from "./columns.tsx";
import { ShareBar } from "./ShareBar.tsx";

const PAGE_SIZE = 15;
const byNumber = (value: (place: Place) => number) => (a: Place, b: Place) => value(a) - value(b);

interface Props {
  label: string;
  places: Place[];
  /** The words for one and for several of them. */
  kind: readonly [one: string, several: string];
  /** The title of the column with the prices. */
  priceTitle: string;
  /** Example text in the search field. */
  example: string;
}

/** Places with their numbers, and a search. The reader chooses the order with the column titles. */
export function PlaceTable({ label, places, kind, priceTitle, example }: Props) {
  const isPhone = useIsPhone();
  const isWide = useIsWide();
  const [{ text, page }, show] = useKeptState("search", { text: "", page: 1 });
  const [sort, setSort] = useKeptState<TableSortState>("order", [{ sortKey: "share", direction: "descending" }]);

  // The first click on a column of numbers shows the largest ones, the first click on the names starts with A.
  const onSortChange = (next: TableSortState) => {
    const isNewColumn = next[0]?.sortKey !== sort[0]?.sortKey;
    setSort(isNewColumn && next[0]?.sortKey !== "name" ? next.map((entry) => ({ ...entry, direction: "descending" })) : next);
    show({ text, page: 1 });
  };
  const { sortedData, sortConfig } = useTableSortableState<Place>({
    data: findPlaces(places, text),
    sort,
    onSortChange,
    allowUnsortedState: false,
    comparators: {
      name: (a, b) => a.title.localeCompare(b.title),
      share: byNumber((place) => place.share),
      payment: byNumber((place) => place.payment),
      price: byNumber((place) => place.price),
      income: byNumber((place) => place.income),
    },
  });
  const sortable = useTableSortable<Place>(sortConfig);
  const full = Math.max(...places.map(({ share }) => share));

  const columns: TableColumn<Place>[] = [
    nameColumn(kind[0][0]!.toUpperCase() + kind[0].slice(1), ({ title, within, href, payment }) => (
      <VStack gap={0.5}>
        {href ? (
          <Link href={href} weight="medium">
            {title}
          </Link>
        ) : (
          <Text weight="medium">{title}</Text>
        )}
        {within && <Text type="supporting">{within}</Text>}
        {isPhone && <Text type="supporting">{formatDollars(payment)} a month</Text>}
      </VStack>
    )),
    {
      key: "share",
      header: isPhone ? "Share" : "Share of income",
      align: "end",
      width: isPhone ? pixel(104) : proportional(1.5, { minWidth: 150 }),
      renderCell: ({ share }) => (
        <HStack gap={3} vAlign="center" hAlign="end">
          {!isPhone && (
            <StackItem size="fill">
              <ShareBar share={share} full={full} />
            </StackItem>
          )}
          <Text hasTabularNumbers>{formatShare(share)}</Text>
        </HStack>
      ),
    },
  ];
  if (!isPhone) columns.push(numberColumn("payment", "A month", (place) => formatDollars(place.payment), pixel(116)));
  if (isWide) {
    columns.push(
      numberColumn("price", priceTitle, (place) => formatPrice(place.price), pixel(132)),
      numberColumn("income", "Income a year", (place) => formatDollars(place.income), pixel(144)),
    );
  }
  return (
    <VStack gap={4}>
      <Stack direction={isPhone ? "vertical" : "horizontal"} gap={3} vAlign={isPhone ? undefined : "center"}>
        <TextInput
          label={`Search the ${kind[1]}`}
          isLabelHidden
          type="search"
          startIcon="search"
          placeholder={example}
          value={text}
          onChange={(next) => show({ text: next, page: 1 })}
          hasClear
          width={isPhone ? "100%" : 280}
        />
        <Text color="secondary" aria-live="polite">
          {formatCount(sortedData.length)} {sortedData.length === 1 ? kind[0] : kind[1]}
        </Text>
      </Stack>
      <Table
        aria-label={label}
        columns={columns.map((column) => ({ ...column, sortable: true }))}
        data={sortedData.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE)}
        idKey="code"
        plugins={{ sortable }}
        emptyState={
          <EmptyState
            title={`No ${kind[0]} matches`}
            description="Try another part of the name."
            actions={<Button label={`Show all ${kind[1]}`} onClick={() => show({ text: "", page: 1 })} />}
            isCompact
          />
        }
      />
      {sortedData.length > PAGE_SIZE && (
        <HStack hAlign="center">
          <Pagination
            label={`Pages: ${kind[1]}`}
            page={page}
            onChange={(next) => show({ text, page: next })}
            totalItems={sortedData.length}
            pageSize={PAGE_SIZE}
            variant={isPhone ? "compact" : "pages"}
          />
        </HStack>
      )}
    </VStack>
  );
}
