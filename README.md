# US Housing and Mortgage Rates

[![CI](https://github.com/AAliasghar/us-housing-rates/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/AAliasghar/us-housing-rates/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

When US mortgage rates move, how long until house prices follow? Can a simple model forecast price changes better than a plain baseline? And how much of a typical income does the mortgage on a typical home take in each metro area?

> **Status: version 2 is complete.** Version 2 adds a [page with 410 metro areas](#mortgage-payments-and-incomes-per-metro-area-version-2), a map of them, and the districts inside the bigger ones. In version 1, the code downloads and joins the data (Stage 1), measures house price changes after big rate moves (Stage 2), loads and tests everything in a scheduled pipeline with Postgres, dbt, Airflow and CI (Stage 3), and tests two models against simple baselines (Stage 4). The results and their limits are below (Stage 5).

## Results in short

Data for questions 1 and 2: 429 months, January 1991 to September 2026. For question 3: 410 metro areas, home prices of the third quarter of 2026 and incomes of 2025.

**1. When mortgage rates move, how long until house prices follow?** There is no fixed delay in this data, and prices usually did not fall at all. After each of the 6 big rate rises since 1991, prices were still higher 12 months later. They only grew more slowly: 4.0 % in the median, against 5.0 % in a typical month. The difference shows from about 6 months on. Only one of the 6 rises (June 2006) was followed by lower prices 2 years later. [Details](#rate-moves-and-house-prices-stage-2)

**2. Can a simple model forecast price changes better than a plain baseline?** Not with these inputs. The rule "the next months will be like the last ones" beats a linear regression and a gradient boosting model at 3, 6, 12 and 24 months ahead. [Details](#forecast-test-stage-4)

**3. How much of a typical income does the mortgage on a typical home take?** At a rate of 7 %, 27.0 % in the median metro area, before taxes and insurance. In 140 of the 410 areas it is more than 30 %. Each point on the rate moves the median by 2 to 3 points. [Details](#mortgage-payments-and-incomes-per-metro-area-version-2)

**The most important limits:**

- **Patterns, not causes.** Other things move rates and prices at the same time.
- **Few cases.** 6 big rises are examples, not proof.
- **National data for questions 1 and 2.** One index for the whole US hides large differences between regions.
- **Only the mortgage payment in question 3.** Property tax and insurance come on top.
- **Today's numbers.** The analysis uses the current, revised data, not the values first published at the time.

This is a data engineering and analysis project, not financial or home-buying advice.

## How it works

A Python loader downloads the weekly mortgage rate and the monthly house price index from the FRED API and upserts them into Postgres, re-reading the last 12 months on every run so that FRED's revisions are picked up. dbt then checks every value against a rule per series, sets aside the ones that fail in a quarantine table with the reason, and builds a monthly table that joins prices and rates, with tests on the data at each step. Airflow is set up to run both steps every Friday morning, with retries, while its containers are running; Docker makes the setup the same on every machine; and CI runs all tests, including the DAG tests inside the Airflow image, on every pull request.

```mermaid
flowchart LR
    FRED["FRED API"] -->|"load_raw: pipeline.load<br/>incremental, upsert"| RAW[("raw.fred_observations")]
    RAW --> STG["stg_fred_observations"]
    STG --> CHK["int_observations_checked"]
    RULES["seed: series_rules.csv"] --> CHK
    CHK -->|"failed a rule"| Q[("quarantine_fred_observations")]
    CHK -->|"passed"| MON["int_observations_monthly"]
    MON --> J[("joined_monthly")]
    J --> NEXT["pipeline.results and<br/>pipeline.forecast"]
    AF{{"Airflow, Fridays 06:00 New York"}} -.->|"1. load_raw"| RAW
    AF -.->|"2. dbt_build"| CHK
```

Python moves the data and dbt reshapes it inside the database (ELT). Every box after `raw.fred_observations` is a dbt model with tests on its data; the cylinders are tables, the other models are views. Stages 1 and 2 also run without a database: `python -m pipeline.build` writes the same joined table to `data/joined.csv`.

The page has a path of its own, run by hand once a quarter:

```mermaid
flowchart LR
    FHFA["FHFA: price index<br/>per metro area"] -->|pipeline.load_metro| P[("raw.fhfa_metro_prices")]
    ACS["Census: home values,<br/>incomes, rents"] -->|pipeline.load_metro| E[("raw.acs_metro_estimates")]
    P --> SP["stg_metro_prices"] --> G["int_metro_price_growth"]
    E --> SE["stg_metro_estimates"]
    G --> M[("metro_affordability")]
    SE --> M
    ACS -->|pipeline.load_metro| ED[("raw.acs_district_estimates")]
    ED --> SD["stg_district_estimates"] --> D[("district_affordability")]
    M --> D
    M -->|pipeline.export_metro| J["metros.json and<br/>districts.json"]
    D -->|pipeline.export_metro| J
    SHAPES["Census: boundary files"] -->|npm run map| MAP["map.json, districts/"]
    J --> W["the page in web/"]
    MAP --> W
    MON["int_observations_monthly<br/>(from FRED)"] -.->|"pipeline.export_rate<br/>not in the repo"| W
```

## Data

The data for questions 1 and 2 comes from [FRED](https://fred.stlouisfed.org/), the Federal Reserve Bank of St. Louis data site, through its [official API](https://fred.stlouisfed.org/docs/api/fred/). Data from FRED is not stored in this repo.

Downloading needs a free [FRED API key](https://fred.stlouisfed.org/docs/api/api_key.html). Copy `.env.example` to `.env` (ignored by Git) and put the key there; the code reads `FRED_API_KEY` from the environment first, then from `.env`. The tests never download anything, so they need no key.

```bash
cp .env.example .env    # then edit .env: FRED_API_KEY=<your key>
```

| Data                  | FRED series                                                       | Frequency |
| --------------------- | ----------------------------------------------------------------- | --------- |
| House prices          | [`HPIPONM226S`](https://fred.stlouisfed.org/series/HPIPONM226S)   | Monthly   |
| 30-year mortgage rate | [`MORTGAGE30US`](https://fred.stlouisfed.org/series/MORTGAGE30US) | Weekly    |

House prices come from the U.S. Federal Housing Finance Agency (public domain). The mortgage rate comes from Freddie Mac's Primary Mortgage Market Survey and is copyrighted by Freddie Mac, which is one more reason why this repo contains no data from FRED.

The page about metro areas uses other sources. All are works of the US government in the public domain and need no key, so its data files are part of the repo:

| Data                                  | Source                                                                                                              | Frequency |
| ------------------------------------- | ------------------------------------------------------------------------------------------------------------------- | --------- |
| House price index per metro area      | [FHFA](https://www.fhfa.gov/data/hpi), all-transactions index, not seasonally adjusted                               | Quarterly |
| Median home value, income and rent    | [American Community Survey](https://www.census.gov/programs-surveys/acs), 1-year, tables B25077, B19013 and B25064   | Yearly    |
| The same per district                 | The same survey, for [Public Use Microdata Areas](https://www.census.gov/programs-surveys/geography/guidance/geo-areas/pumas.html) (PUMAs), tables B25077 and B19013 | Yearly |
| Shapes on the maps                    | Census [cartographic boundary files](https://www.census.gov/geographies/mapping-files/time-series/geo/cartographic-boundary.html), 2025 and 2020 | When areas change |

There is one exception: the slider can start at the newest monthly mortgage rate from FRED. That number is written to a file that Git ignores, so it is not in this repo.

## Use it

Build the joined table with one command, from the project folder:

```bash
python -m pipeline.build
# Saved 429 months (1991-01 to 2026-09) to data/joined.csv   (run on 2026-12-23)
```

Or step by step in Python:

```python
from pipeline.fred import fetch_series
from pipeline.transform import join_series, to_monthly

weekly = fetch_series("MORTGAGE30US")   # a table with two columns: date and value
monthly = to_monthly(weekly)            # one row per month: date, value (the average), observations

house_prices = fetch_series("HPIPONM226S")
joined = join_series({"house_prices": house_prices, "mortgage_rate": monthly})
# one row per month: date, house_prices, mortgage_rate
# (checked 2026-11-12: 428 months, 1991-01 to 2026-08, no blanks)
```

`to_monthly` matches FRED's own monthly averages of `MORTGAGE30US` to the cent (checked 2026-11-11), in all 667 complete months up to October 2026. FRED leaves a month that is not over yet blank; `to_monthly` gives it a value, and `observations` shows how many weeks it is built from so far.

## Rate moves and house prices (Stage 2)

**Question:** after a big move in mortgage rates, how did house prices change 3, 6, 12 and 24 months later?

**A big move** is the first month where the 30-year rate is at least 1 point higher (a rise) or lower (a fall) than 12 months before. A new move counts only 12 months or more after the previous one, so one long climb counts once. The first month is used because the move is already known then; a later, "bigger" month would use knowledge from the future.

That gives **6 big rises** (1994-05, 1999-08, 2004-06, 2006-06, 2013-12, 2022-03) and **11 big falls** (1992-01 to 2024-09).

Median % change in house prices after the move (run on 2026-12-23, data to 2026-09):

|                                                | 3 months | 6 months | 12 months | 24 months |
| ---------------------------------------------- | -------- | -------- | --------- | --------- |
| After a big rise (6 events)                    | 1.2      | 1.9      | 4.0       | 10.1      |
| After a big fall (11 events)                   | 1.3      | 2.8      | 5.9       | 13.1      |
| Any month, for comparison (about 400)          | 1.2      | 2.4      | 5.0       | 11.1      |

**What it shows:** house prices kept rising after big rate rises, but more slowly than usual (+4.0 % over 12 months against +5.0 % in a typical month). After big falls they rose a little faster (+5.9 %).

**What it does not show:**

- **Cause.** Other things move rates and prices at the same time. The two clear price drops came with the 2007-2008 housing crash (after the 2006-06 rise) and the 2009 financial crisis (after the 2009-04 fall, when rates were cut _because_ of the crisis).
- **Certainty.** 6 rises and 11 falls are examples, not proof. One unusual event changes the median.
- **Prices in dollars.** `HPIPONM226S` is an index (1991-01 = 100), so only % changes are meaningful.

To reproduce, after `python -m pipeline.load` and `python -m pipeline.dbt_runner build`:

```bash
python -m pipeline.results
```

## Forecast test (Stage 4)

**Question:** can a simple model forecast house price changes better than a plain baseline? **Answer: not with these inputs.** Two simple rules set the bar, and neither model beats the better one at any horizon.

**How it is tested:** the forecast moves through history one month at a time. For each month it sees only the prices and rates up to that month, and only the price changes that had already finished by then. It needs at least 10 years of past changes, so the first forecasts are from 2001 or 2002, depending on how far ahead they look.

**Two baselines:** `usual_change` forecasts the average of all changes so far; `same_as_last` forecasts that the latest finished change repeats itself.

**Two models**, fitted again every month, only on changes that had already finished:

- `linear_regression`: a weighted sum of the inputs;
- `gradient_boosting`: 100 small decision trees, each correcting the ones before it.

Both look at the price change over the last period, the mortgage rate, and the change in the rate over 12 months. The inputs and settings were chosen before looking at any result and not tuned afterwards.

Mean absolute error in percentage points, lower is better (run on 2026-12-22, data to 2026-09):

| Months ahead | Forecasts | `usual_change` | `same_as_last` | `linear_regression` | `gradient_boosting` |
| ------------ | --------- | -------------- | -------------- | ------------------- | ------------------- |
| 3            | 304       | 1.16           | **0.58**       | 0.59                | 0.65                |
| 6            | 298       | 2.30           | **1.19**       | 1.25                | 1.41                |
| 12           | 286       | 4.65           | **3.38**       | 3.86                | 3.57                |
| 24           | 262       | 9.66           | **9.33**       | 11.34               | 9.94                |

**What it shows:** repeating the latest change is hard to beat. The linear regression's error is 3 to 21 % larger, the gradient boosting model's 6 to 19 %. At 12 months ahead, both models lose most between 2007 and 2012 and are closer than the rule from 2020 on. That second part was only seen after scoring, so it is an observation, not evidence that the models work now.

**How the model decides:** [SHAP](https://shap.readthedocs.io/) splits each forecast into one part per input. In the gradient boosting model trained on all data for 12 months ahead, the recent price change moves a forecast by 2.6 points on average, the mortgage rate by 1.4 and the change in the rate by 0.7. This describes the model, not what causes prices to move.

**Limits:**

- **Two series only.** Income, supply and unemployment are not used, so this says nothing about models with more inputs.
- **Few independent cases.** The forecasts overlap: two neighbouring 12-month changes share 11 months, so 286 forecasts are closer to 24 separate years.
- **Revised data.** The test uses today's version of the index, not the numbers first published at the time.
- **Publication delay.** A month's index is published about two months later, so a "12 months ahead" forecast is made about 10 months before its target month.

To reproduce, after `python -m pipeline.load` and `python -m pipeline.dbt_runner build`:

```bash
python -m pipeline.forecast   # the table above, about 30 seconds
python -m pipeline.explain    # the SHAP numbers
```

## Mortgage payments and incomes per metro area (version 2)

**Question:** how much of a typical household income does the mortgage on a typical home take, in each metro area, and what does the interest rate change?

**The calculation** is plain arithmetic, with no model and no forecast: the fixed monthly payment for the typical home price minus the down payment, divided by the typical monthly income before tax. "Typical" always means the median.

**The home price** joins two sources, because we found no free official source with current prices in dollars for every metro area. Census gives the median home value of 2025 in dollars; FHFA's index then moves it to the newest quarter. Example: a typical home in Abilene, TX, was worth 218,400 dollars in 2025, and prices are now about 12 % above their 2025 average, which gives 244,724 dollars.

With 20 % down and a loan over 30 years (run on 2026-12-28, prices of 2026 Q3, incomes of 2025):

| Mortgage rate | Median share of income | Metro areas above 30 % |
| ------------- | ---------------------- | ---------------------- |
| 5 %           | 21.8 %                 | 49 of 410              |
| 6 %           | 24.3 %                 | 86 of 410              |
| **7 %**       | **27.0 %**             | **140 of 410**         |
| 8 %           | 29.8 %                 | 200 of 410             |
| 9 %           | 32.6 %                 | 255 of 410             |

7 % is a round example, so the table stays comparable. The line at 30 % is where the US housing department (HUD) calls a household cost burdened. At 7 % the share goes from 14.3 % in Elmira, NY, to 71.6 % in San Rafael, CA.

**Districts.** Metro areas with two or more Census districts (234 of the 410) also show those, on a map and in a table. A district has about 100,000 people or more, and belongs to the metro area that holds at least half of its land. The differences inside a city can be large: at 7 %, the Chicago districts go from under 20 % to 37 %.

- No official price index covers the districts, so they use the home value of 2025. The page gives the share of the whole metro area on the same basis, for a fair comparison.
- A district has fewer answers in the survey, so the page shows how exact each share is.
- Census does not publish exact values above 3 million dollars for a home or 250,000 dollars for an income. The three districts above a limit are left out.

**Limits:**

- **No property tax and no insurance.** Both differ a lot between states, and HUD's 30 % includes them. So the real number of areas above the line is higher.
- **The typical household is not the typical buyer.** The income counts renters and people who bought long ago.
- **Incomes are from 2025.** They are not moved forward. If incomes rose since then, the true share is a little lower.
- **Home values come from a survey.** Owners estimate them, and small areas have a wide margin of error. The page shows it.
- **Metro areas change.** The government redraws them every few years. An area counts only if FHFA and Census use the same code and the same name; dbt warns about every area that is left out. At the moment all 410 areas of FHFA match. Puerto Rico and Eagle Pass, TX, have no FHFA index.

To reproduce, with Postgres running:

```bash
python -m pipeline.load_metro          # download both sources
# fhfa_metro_prices: 84870 rows changed     (first run, 2026-12-28)
# acs_metro_estimates: 1719 rows changed
# acs_district_estimates: 7457 rows changed
python -m pipeline.dbt_runner build
python -m pipeline.affordability       # the table above; --rate 6.5 for another rate
python -m pipeline.export_metro        # writes the data files of the page
python -m pipeline.export_rate         # optional: the slider starts at the newest monthly rate from FRED
```

**The page** shows the same numbers for any rate, down payment and loan length. The reader chooses a metro area on the US map, in the table, by name, or from a bar of the chart, which lists its areas. Each metro area has a page of its own. It is made with React, TypeScript and the [Astryx](https://www.npmjs.com/package/@astryxdesign/core) components. To build and open it (needs [Node.js](https://nodejs.org/) 22.18 or newer, but no database):

```bash
cd web
npm ci                # once
npm run build         # writes the finished page to site/
cd ..
python -m pipeline.serve   # open http://127.0.0.1:8002
```

The shapes on the maps change only when the government redraws the areas. `npm run map` in `web/` downloads and simplifies them again, and also writes `dbt/seeds/district_metros.csv`, the list that says which metro area each district belongs to.

Python and the page calculate the payment separately. `tests/payment_cases.json` holds examples that both must get right.

## Run the tests

The tests need no internet. GitHub also runs them on every push to `main` and every pull request (CI).

```bash
python -m venv .venv
source .venv/Scripts/activate   # on Linux or macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -v
```

The integration tests need Postgres (see below). Without it they are skipped on your machine, so the unit tests still run anywhere. CI has three jobs:

- **test:** starts its own Postgres 16.4, checks the dbt project with warnings as errors (`dbt --warn-error parse`), and runs every test; there, a missing database fails the run instead of skipping.
- **airflow:** builds the Airflow image and runs the DAG tests inside it, with `REQUIRE_AIRFLOW=1` so that a missing Airflow fails instead of skipping.
- **website:** checks the types, runs the tests and builds the page in `web/`.

To run only the fast unit tests: `pytest -m "not integration"`. For the page: `cd web && npm test`.

## Local database

Start Postgres with Docker:

```bash
docker compose up -d        # Postgres 16.4 on port 5433
docker compose ps           # wait for "healthy"
docker compose down         # stop it; the data stays in a Docker volume
```

Then load the FRED series into it (this needs the API key above). The first run downloads everything; later runs download only the last 12 months and change only new or revised values:

```bash
python -m pipeline.load
# HPIPONM226S: 429 rows changed       (first run, 2026-11-26)
# MORTGAGE30US: 2905 rows changed
```

A normal run only rereads the last 12 months. FRED sometimes revises older values too; to catch those, download every date again. Unchanged rows are skipped, so it is safe to run at any time:

```bash
python -m pipeline.load --full-refresh
# HPIPONM226S: 0 rows changed          (2026-11-30: nothing revised since the last load)
# MORTGAGE30US: 0 rows changed
```

## dbt models

[dbt](https://www.getdbt.com/) turns the raw table into checked, monthly and joined tables inside Postgres, with tests on the data. After a load:

```bash
python -m pipeline.dbt_runner build   # or: cd dbt && dbt build
# Done. PASS=48 WARN=0 ERROR=0         (2026-12-28)
cd dbt && dbt source freshness       # warns when the raw data is more than 10 days old
```

```
raw.fred_observations              written by pipeline.load
  -> stg_fred_observations         view: the raw rows
  -> int_observations_checked      view: each row with the rule it fails, from seeds/series_rules.csv
       -> quarantine_fred_observations   table: rows that failed a rule, kept for audit
       -> int_observations_monthly       view: monthly average per series, passing rows only
            -> joined_monthly            table: house prices and mortgage rate by month

raw.fhfa_metro_prices, raw.acs_metro_estimates   written by pipeline.load_metro
  -> stg_metro_prices, stg_metro_estimates       views: the raw rows, one column per Census measure
  -> int_metro_price_growth                      view: price change since the survey year
       -> metro_affordability                    table: home price, income and rent per metro area

raw.acs_district_estimates         written by pipeline.load_metro
  -> stg_district_estimates        view: one column per Census measure
       -> district_affordability   table: home value and income per district, with its metro area
                                   from seeds/district_metros.csv
```

- **Rules as data.** `seeds/series_rules.csv` holds the allowed range of each series (for example a mortgage rate from 0 to 25 %). A value outside it goes to `quarantine_fred_observations` with the rule's name, instead of disappearing silently; a warning in the dbt output says when that happens. A series with no rule is quarantined, so a new series cannot skip its checks.
- **Same answer as Python.** `joined_monthly` equals `pipeline.build`'s table: checked by a test on a known data set and once on the real data (429 months, identical, 2026-12-13).
- **Tests on the data:** unique and not-null dates, not-null values, the rate between 0 and 25, house prices dated the 1st of each month, and source freshness.
- The connection uses the same `PG*` variables as the loader. The integration tests build into throwaway schemas (`DBT_RAW_SCHEMA`, `DBT_SCHEMA`) and drop them afterwards.

## Weekly schedule with Airflow

[Apache Airflow](https://airflow.apache.org/) 3.3 runs the pipeline every Friday at 06:00 New York time while its containers are up, the morning after FRED publishes the weekly mortgage rate. The DAG `housing_weekly` has two tasks: `load_raw` (the incremental load) then `dbt_build` (models and tests). Each task is retried twice, 5 minutes apart.

```bash
docker compose --profile airflow up -d --build   # Postgres + Airflow; first build downloads ~1.5 GB
# open http://localhost:8082, unpause housing_weekly, or trigger it by hand
docker compose --profile airflow down            # stop; data and history stay in the volumes
```

- To reload every date, trigger the DAG with the config `{"full_refresh": true}`.
- The image (`orchestration/Dockerfile`) installs the same library versions as `requirements-dev.txt`, and `tests/test_versions.py` fails if they drift apart. dbt runs in its own virtual environment inside the image, because its dependencies clash with Airflow's.
- Schedule, retries and the task commands live in `pipeline/schedule.py`, tested without Airflow. The DAG tests (`tests/test_dag.py`) need Airflow, so they run inside the image: in CI in a job of their own, and on your machine with:

```bash
docker compose --profile airflow run --rm airflow-scheduler bash -c "cd /opt/airflow/project && python -m pytest tests/test_dag.py"
```

- Local development only: the UI has no login, and the secrets are defaults from `docker-compose.yml`.

## Project structure

```
us-housing-rates/
├── .github/workflows/ci.yml   # CI: runs the tests on GitHub
├── docker-compose.yml         # Postgres, and Airflow with --profile airflow (Stage 3)
├── pipeline/fred.py           # downloads a FRED series and reads it into a table (date, value)
├── pipeline/env.py            # reads settings such as the API key from .env
├── pipeline/transform.py      # monthly averages, and joining series by month
├── pipeline/store.py          # saves a table to a CSV file and reads it back
├── pipeline/build.py          # the whole pipeline in one command
├── pipeline/change.py         # % change from each month to N months later (Stage 2)
├── pipeline/events.py         # finds the first month of each big rate rise or fall
├── pipeline/after_events.py   # price change 3, 6, 12, 24 months after each big move
├── pipeline/evaluate.py       # tests forecasts forward in time and measures their error (Stage 4)
├── pipeline/baselines.py      # two simple forecasts a model has to beat (Stage 4)
├── pipeline/models.py         # forecasts that learn: linear regression, gradient boosting (Stage 4)
├── pipeline/explain.py        # SHAP: how much each input moves a forecast (Stage 4)
├── pipeline/results.py        # the table of price changes after big rate moves (Stage 5)
├── pipeline/forecast.py       # compares the forecasts on joined_monthly (Stage 4)
├── pipeline/db.py             # connects to Postgres and creates the tables (Stage 3)
├── pipeline/load.py           # incremental load: watermark, lookback, upsert (Stage 3)
├── pipeline/dbt_runner.py     # runs the dbt project from Python (tests and Airflow)
├── pipeline/fhfa.py           # downloads house prices per metro area (version 2)
├── pipeline/census.py         # downloads home values, incomes and rents per metro area and district
├── pipeline/load_metro.py     # loads both into Postgres
├── pipeline/affordability.py  # the monthly payment and its share of income
├── pipeline/export_metro.py   # writes the data files of the page
├── pipeline/export_rate.py    # writes the newest monthly mortgage rate for the slider (not in Git)
├── pipeline/serve.py          # shows the finished page on this computer
├── pipeline/schedule.py       # Airflow settings: schedule, retries, task commands
├── orchestration/             # Airflow: the DAG, its Docker image, database setup
├── sql/                       # the SQL that creates the raw tables
├── dbt/                       # dbt project: staging, checks, quarantine, monthly, joined and metro tables
├── web/                       # the page: React, TypeScript, its tests, data files and map shapes
├── tests/                     # the rules the code must follow; they need no internet
├── requirements-dev.txt       # exact tool versions
└── pyproject.toml             # pytest settings
```

## Roadmap

- [x] Stage 1: download and clean the data, with tests
- [x] Stage 2: lag analysis: how prices change 3, 6, 12 and 24 months after a big move in rates
- [x] Stage 3: pipeline with Postgres, Airflow and dbt, and CI
- [x] Stage 4: machine learning: a baseline, linear regression and gradient boosting, tested forward in time
- [x] Stage 5: results and their limits
- [x] Version 2: mortgage payments and incomes per metro area and district, with a page and maps

## License

MIT. See [LICENSE](LICENSE).

## Author

Aliasghar Asgharinia ([@AAliasghar](https://github.com/AAliasghar))
