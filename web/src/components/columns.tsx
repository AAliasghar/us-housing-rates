// The columns that the tables share.

import { type ColumnWidth, proportional, type TableColumn } from "@astryxdesign/core/Table";
import { Text } from "@astryxdesign/core/Text";
import type { ReactNode } from "react";

type Row = Record<string, unknown>;

/** What a row is about. This column takes the most room. */
export function nameColumn<T extends Row>(header: string, name: (row: T) => ReactNode): TableColumn<T> {
  return { key: "name", header, width: proportional(2, { minWidth: 124 }), renderCell: name };
}

/** Numbers stand at the right, with the digits below each other. */
export function numberColumn<T extends Row>(
  key: string,
  header: string,
  text: (row: T) => string,
  width: ColumnWidth = proportional(1, { minWidth: 64 }),
): TableColumn<T> {
  return {
    key,
    header,
    align: "end",
    width,
    renderCell: (row) => (
      <Text hasTabularNumbers textWrap="nowrap">
        {text(row)}
      </Text>
    ),
  };
}
