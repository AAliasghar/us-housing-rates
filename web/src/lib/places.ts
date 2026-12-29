// Metro areas and districts look the same on the maps and in the tables. This is what both need to show one.

import type { District, Metro } from "../data.ts";
import { type Result, shareMargin } from "./affordability.ts";
import { formatMetro, splitDistrict } from "./format.ts";

export type Place = {
  code: string;
  /** What the search looks at. */
  name: string;
  title: string;
  /** What the place is a part of. */
  within?: string;
  /** The page of the place. A district has none. */
  href?: string;
  share: number;
  /** How exact the share is, in percentage points. */
  margin?: number;
  payment: number;
  price: number;
  income: number;
};

export const metroPlace = ({ code, name, share, payment, home_price, household_income }: Result<Metro>): Place => ({
  code,
  name: formatMetro(name),
  title: formatMetro(name),
  href: `#/m/${code}`,
  share,
  payment,
  price: home_price,
  income: household_income,
});

export const districtPlace = (district: Result<District & { home_price: number }>): Place => {
  const { code, name, share, payment, home_value, home_value_margin, household_income, household_income_margin } = district;
  const isExact = home_value_margin !== null && household_income_margin !== null;
  return {
    code,
    name,
    ...splitDistrict(name),
    share,
    ...(isExact && { margin: shareMargin(share, home_value, home_value_margin, household_income, household_income_margin) }),
    payment,
    price: home_value,
    income: household_income,
  };
};

const plain = (text: string) =>
  text
    .toLowerCase()
    .replace(/[.']/g, "") // "St. Louis" is found as "st louis"
    .replace(/[^a-z0-9]+/g, " ")
    .trim();

/** Places for what a reader typed: first those whose name starts with it, then those where any word does. */
export function findPlaces<T extends { name: string }>(places: T[], typed: string): T[] {
  const query = plain(typed);
  if (!query) return places;
  const starts = places.filter(({ name }) => plain(name).startsWith(query));
  const contains = places.filter(({ name }) => ` ${plain(name)}`.includes(` ${query}`) && !starts.some((other) => other.name === name));
  return [...starts, ...contains];
}
