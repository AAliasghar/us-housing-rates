-- Raw data per metro area, stored as downloaded. Safe to run again (IF NOT EXISTS).
-- metro_code is the five-digit code the US government gives every metropolitan area.

CREATE SCHEMA IF NOT EXISTS raw;

-- FHFA house price index: one row per metro area and quarter.
CREATE TABLE IF NOT EXISTS raw.fhfa_metro_prices (
    metro_code   TEXT        NOT NULL,
    metro_name   TEXT        NOT NULL,
    year         INTEGER     NOT NULL,
    quarter      INTEGER     NOT NULL,
    price_index  NUMERIC,                               -- NULL where FHFA had too few sales
    loaded_at    TIMESTAMPTZ NOT NULL DEFAULT now(),    -- when this row last changed
    PRIMARY KEY (metro_code, year, quarter)
);

-- Census American Community Survey: one row per metro area, year and measure.
CREATE TABLE IF NOT EXISTS raw.acs_metro_estimates (
    metro_code       TEXT        NOT NULL,
    metro_name       TEXT        NOT NULL,
    year             INTEGER     NOT NULL,
    measure          TEXT        NOT NULL,
    estimate         NUMERIC,                               -- NULL where Census published none
    margin_of_error  NUMERIC,                               -- 90 % confidence, plus or minus
    loaded_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (metro_code, year, measure)
);

-- The same survey for districts of about 100,000 people or more. Census calls them PUMAs.
CREATE TABLE IF NOT EXISTS raw.acs_district_estimates (
    district_code    TEXT        NOT NULL,                  -- two digits for the state, five for the district
    district_name    TEXT        NOT NULL,
    year             INTEGER     NOT NULL,
    measure          TEXT        NOT NULL,
    estimate         NUMERIC,
    margin_of_error  NUMERIC,
    loaded_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (district_code, year, measure)
);
