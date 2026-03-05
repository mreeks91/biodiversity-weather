# Ingestion

`ingestion/` pulls source data from public APIs and loads **Redshift RAW tables** with deterministic upsert behavior.

## What it does

- Fetches iNaturalist observations for a date window and bounding box.
- Fetches Open-Meteo daily weather for a matching grid.
- Loads:
  - `BQ_RAW_DATASET.inat_observations_raw`
  - `BQ_RAW_DATASET.openmeteo_weather_daily_raw`

## Package structure

```text
ingestion/
|-- src/
|   |-- common/
|   |   |-- config.py      # environment + defaults
|   |   |-- http.py        # retry session and request helpers
|   |   |-- geo.py         # bounding grid + cell ids
|   |   `-- logging.py
|   |-- biodiv/
|   |   `-- inat_client.py  # iNaturalist normalization + taxonomy
|   |-- weather/
|   |   `-- weather_client.py # Open-Meteo fetch + normalization
|   |-- bq/
|   |   `-- load.py        # Redshift schema + upsert helpers
|   `-- run_ingestion.py   # orchestrator entrypoint
`-- tests/
```

## Required environment variables

From `.env`:

- `REDSHIFT_HOST`, `REDSHIFT_PORT`, `REDSHIFT_DATABASE`, `REDSHIFT_USER`, `REDSHIFT_PASSWORD`
- `BQ_RAW_DATASET` (default `biodiv_weather_raw`)

Common optional variables:
- `BBOX_MIN_LAT`, `BBOX_MAX_LAT`, `BBOX_MIN_LON`, `BBOX_MAX_LON`
- `WEATHER_GRID_STEP` (default `0.5`)
- `START_DATE`, `END_DATE` (defaults to recent 60-day window)
- `INAT_PER_PAGE`, `INAT_MAX_PAGES`
- `HTTP_TIMEOUT_SECONDS`, `HTTP_RETRY_TOTAL`, `HTTP_RETRY_BACKOFF_FACTOR`

## How to run

```bash
run-ingestion
```

Override dates:

```bash
run-ingestion --start-date 2026-01-01 --end-date 2026-01-31
```

## Dataflow notes

- Ingestion load keys are deduplicated and replaced by:
  - `observation_id` for observations
  - `(grid_cell_id, date)` for weather

## Logs to watch

- Grid cell count
- iNaturalist rows fetched
- Open-Meteo rows fetched
- Rows loaded into each RAW table
