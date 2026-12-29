// The calculation behind every page: plain arithmetic, no model and no forecast.
// pipeline/affordability.py does the same, and tests/payment_cases.json holds the examples both must agree on.


export type Settings = {
  /** Yearly interest in percent. */
  rate: number;
  /** The part of the price that the buyer pays at once, in percent. */
  downPayment: number;
  years: number;
};

/** Where the settings start. The rate is a round example, used only when there is no monthly rate: see `loadRate`. */
export const DEFAULTS: Settings = { rate: 7, downPayment: 20, years: 30 };

export const LOWEST_RATE = 2;
export const HIGHEST_RATE = 12;

/** The US housing department calls a household "cost burdened" above 30% of its income. */
export const BURDEN_LIMIT = 30;

/** What the calculation needs to know about a metro area or a district. */
type Home = { home_price: number; household_income: number };

/** A place with its payment, and the payment in percent of the income before tax. */
export type Result<T extends Home = Home> = T & { payment: number; share: number };

/** The fixed monthly payment that pays off a loan, without taxes and insurance. */
export function monthlyPayment(loan: number, rate: number, years: number): number {
  const months = years * 12;
  const monthlyRate = rate / 100 / 12;
  if (monthlyRate === 0) return loan / months; // the formula below would divide by zero
  return (loan * monthlyRate) / (1 - (1 + monthlyRate) ** -months);
}

export function calculate<T extends Home>(home: T, { rate, downPayment, years }: Settings): Result<T> {
  const payment = monthlyPayment(home.home_price * (1 - downPayment / 100), rate, years);
  return { ...home, payment, share: (payment / (home.household_income / 12)) * 100 };
}

/**
 * How exact a share is, in percentage points, from the margins of error of the home value and the income.
 * This is the Census Bureau's own approximation for one estimate divided by another.
 */
export function shareMargin(share: number, homeValue: number, homeValueMargin: number, income: number, incomeMargin: number): number {
  return share * Math.hypot(homeValueMargin / homeValue, incomeMargin / income);
}

export const isAbove = ({ share }: Pick<Result, "share">) => share > BURDEN_LIMIT;

/** The value in the middle: half of the values are smaller. */
export function median(values: number[]): number {
  const sorted = values.toSorted((a, b) => a - b);
  const middle = sorted.length >> 1;
  return sorted.length % 2 ? sorted[middle]! : (sorted[middle - 1]! + sorted[middle]!) / 2;
}

/** The chosen rate with 1 and 2 points less and more. */
export const nearbyRates = (rate: number) => [-2, -1, 0, 1, 2].map((step) => Number((rate + step).toFixed(2)));
