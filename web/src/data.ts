// The file that `python -m pipeline.export_metro` writes into public/data, and how the pages load it.
// These are types and not interfaces, because the rows of an Astryx table have to be.

import type { Area, Box } from "./lib/map.ts";

export type Metro = {
  /** The five-digit code of the US government. */
  code: string;
  name: string;
  /** The home price now, divided by the average of the survey year: 1.02 is 2% more. */
  price_growth: number;
  /** In dollars, in the newest quarter: `home_value` times `price_growth`. */
  home_price: number;
  /** The Census estimate for the survey year, plus or minus its margin of error. The same for income and rent. */
  home_value: number;
  home_value_margin: number | null;
  household_income: number;
  household_income_margin: number | null;
  rent: number | null;
  rent_margin: number | null;
};

export type MetroFile = {
  survey_year: number;
  price_year: number;
  price_quarter: number;
  metros: Metro[];
};

/** A Census district inside a metro area. Its home value is the one of the survey year: there is no index to move it. */
export type District = {
  /** Two digits for the state, five for the district. */
  code: string;
  /** The code of its metro area. */
  metro: string;
  name: string;
  home_value: number;
  home_value_margin: number | null;
  household_income: number;
  household_income_margin: number | null;
};

/** The files that `npm run map` writes: every shape as an SVG path. */
export type Shapes = { width: number; height: number; land: string; areas: Area[] };
export type CountryShapes = Shapes & { borders: string; states: { code: string; name: string; box: Box }[] };

/** The newest monthly average of the 30-year mortgage rate, from `python -m pipeline.export_rate`. */
export type MonthlyRate = {
  /** In percent. */
  rate: number;
  year: number;
  month: number;
  /** How many weekly rates the average is made of. */
  weeks: number;
};

const requests = new Map<string, Promise<unknown>>();

/** Download a file once. The same promise comes back every time, which is what React's `use` needs. */
function load<T>(address: string): Promise<T> {
  const known = requests.get(address);
  if (known) return known as Promise<T>;
  const request = fetch(address).then((response) => {
    if (!response.ok) throw new Error(`${address}: HTTP ${response.status}`);
    return response.json() as Promise<T>;
  });
  requests.set(address, request);
  return request;
}

/** Null where the file is missing: it is not in the repo, because the rate is not public domain. */
export const loadRate = () => load<MonthlyRate>("data/rate.json").catch(() => null);
export const loadMetros = () => load<MetroFile>("data/metros.json");
export const loadDistricts = () => load<District[]>("data/districts.json");
export const loadMap = () => load<CountryShapes>("data/map.json");
/** Only for a metro area with two or more districts. */
export const loadDistrictMap = (code: string) => load<Shapes>(`data/districts/${code}.json`);
