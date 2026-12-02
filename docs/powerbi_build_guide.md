# Power BI build guide

Step by step to build the report in **Power BI Desktop** from the files in this repo.

## 0. Before you start
- Run `python scripts/run_pipeline.py` so the files in `data/` are current.

## 1. Load the data
*Home â†’ Get data â†’ Text/CSV*, and load these files from `data/`:

| File | What it holds |
|---|---|
| `fact_interactions.csv` | One row per call or chat |
| `fact_schedule.csv` | One row per agent per day |
| `dim_date.csv`, `dim_agent.csv`, `dim_queue.csv` | Lookup tables |
| `forecast_daily.csv` | Actual and forecast contacts per day |
| `staffing_requirements.csv` | Agents required per day |
| `staffing_by_hour.csv` | Agents required vs planned, per hour |
| `schedule_what_if.csv` | Current vs recommended shift pattern, average weekday |

The Power Query (M) for the main tables is in `docs/power_query/`.

## 2. Model (star schema)
Create these relationships (single direction, the lookup table filters the fact table):

| From (fact) | To (lookup) |
|---|---|
| fact_interactions[date_key] | dim_date[date_key] |
| fact_interactions[agent_id] | dim_agent[agent_id] |
| fact_interactions[queue] | dim_queue[queue] |
| fact_schedule[date_key] | dim_date[date_key] |
| fact_schedule[agent_id] | dim_agent[agent_id] |
| staffing_by_hour[date] | dim_date[date] |

Mark `dim_date` as the date table (on `[date]`). Hide key columns from report view. `forecast_daily`,
`staffing_requirements` and `schedule_what_if` can stay unrelated; they are used on their own pages.

## 3. Measures
Add every measure from `docs/dax_measures.md`. Confirm `Service Level %` shows **74.0%**, matching `METRICS.md`.
That proves the model reconciles to the validated numbers.

## 4. Pages

**Page 1: Executive overview**
- KPI cards: `Service Level %`, `Abandonment Rate %`, `AHT (sec)`, `ASA (sec)`, `Occupancy %`,
  `Schedule Adherence %`.
- Line: `Service Level %` by `dim_date[date]` with a constant line at 0.80.
- Bar: `Interactions Offered` by `queue`; donut by `channel`.

**Page 2: Exceptions (anomalies and data quality)**
- Matrix: `dim_date[date]` Ã— `queue` with `Abandonment Rate %`, `Abandon Upper Control Limit`, `Is Anomaly Day`.
- Conditional formatting: red fill where `Is Anomaly Day = 1`.
- Card and table for `Data Quality Issues` (drill to `dq_flag`).

**Page 3: Forecast**
- Line: `actual` vs `forecast` from `forecast_daily` by date (history and the 21-day horizon).
- Column: `agents_required` from `staffing_requirements` by date.

**Page 4: Staffing (the main finding)**
- Measures: `Agents Required`, `Agents Planned`, `Staffing Gap` (see `docs/dax_measures.md`).
- Line chart: `Agents Required` and `Agents Planned` by `staffing_by_hour[hour]`, filtered to weekdays
  (`dim_date[is_weekend] = False`) and `segment = history`. The noon and 4 pm gaps show where planned drops to
  or below required.
- Column chart: `Service Level %` by hour of day (from `fact_interactions`), weekdays only, with a constant line
  at 0.80.
- From `schedule_what_if`: line chart of `agents_required`, `agents_current` and `agents_recommended` by `hour`,
  and a table of `sl_current` vs `sl_recommended` by hour.

## 5. Export
- *File â†’ Export â†’ PDF* for the full report, and a PNG screenshot of each page for the README.
- Save the screenshots under `docs/screenshots/`.

## Reconciliation check
Open `METRICS.md` and confirm the report's Service Level, Abandonment Rate and AHT match. If they match, every
number on the README is true in the report.
