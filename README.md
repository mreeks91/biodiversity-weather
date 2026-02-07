# Biodiversity x Climate Interactions

Production-shaped MVP using:
- BigQuery for storage
- dbt (`dbt-bigquery`) for transformations
- Python for ingestion and model training

## What This Answers
- How do short-term weather conditions and anomalies relate to daily species observation counts?
- Do lagged weather effects (0-14 days) improve simple baseline prediction of biodiversity observations?

## MVP Defaults (Documented Choices)
- Biodiversity source: iNaturalist observations API
- Weather source: Open-Meteo archive API (daily variables)
- Geography: San Francisco Bay Area bounding box
  - `BBOX_MIN_LAT=36.8`
  - `BBOX_MAX_LAT=38.4`
  - `BBOX_MIN_LON=-123.0`
  - `BBOX_MAX_LON=-121.2`
- Window: last 60 days by default (`START_DATE` and `END_DATE` override)
- Weather grid: `WEATHER_GRID_STEP=0.5` degrees

## Repository Layout
```text
.
|-- ingestion/
|   |-- src/
|   |   |-- common/
|   |   |-- biodiv/
|   |   |-- weather/
|   |   |-- bq/
|   |   `-- run_ingestion.py
|   `-- tests/
|-- dbt/
|   |-- models/
|   |   |-- staging/
|   |   |-- intermediate/
|   |   |-- marts/
|   |   `-- features/
|   |-- macros/
|   `-- profiles/profiles.yml.template
|-- modeling/
|   |-- src/train.py
|   |-- tests/
|   `-- reports/
|-- .github/workflows/ci.yml
`-- Makefile
```

## Data Flow
1. `ingestion/src/run_ingestion.py` pulls iNaturalist + Open-Meteo data for the same bbox/date window.
2. Data is loaded into BigQuery RAW tables using merge semantics for idempotent reruns:
   - `${GCP_PROJECT_ID}.${BQ_RAW_DATASET}.inat_observations_raw`
   - `${GCP_PROJECT_ID}.${BQ_RAW_DATASET}.openmeteo_weather_daily_raw`
3. dbt transforms RAW to analytics models:
   - staging: `stg_raw__*`
   - marts: `fct_weather_daily`, `fct_biodiv_obs`, `agg_species_location_day`
   - features: `feat_species_location_day`
4. `modeling/src/train.py` reads `feat_species_location_day`, performs time-based split, trains Poisson baseline, and writes report artifacts.

## Prerequisites
- Python 3.10+
- BigQuery project + service account credentials
- `GOOGLE_APPLICATION_CREDENTIALS` pointing to a local key JSON for local runs

## Environment Variables
Create a `.env` at repo root (do not commit):

```dotenv
GCP_PROJECT_ID=your-gcp-project
BQ_LOCATION=US
BQ_RAW_DATASET=biodiv_weather_raw
BQ_ANALYTICS_DATASET=biodiv_weather_analytics

BBOX_MIN_LAT=36.8
BBOX_MAX_LAT=38.4
BBOX_MIN_LON=-123.0
BBOX_MAX_LON=-121.2
WEATHER_GRID_STEP=0.5

START_DATE=2025-12-01
END_DATE=2026-01-31

GOOGLE_APPLICATION_CREDENTIALS=/absolute/path/to/service-account.json
```

Optional ingestion tuning:
```dotenv
HTTP_TIMEOUT_SECONDS=30
HTTP_RETRY_TOTAL=5
HTTP_RETRY_BACKOFF_FACTOR=0.5
INAT_PER_PAGE=200
INAT_MAX_PAGES=50
```

## Local Setup
```bash
python -m pip install --upgrade pip
make setup
```

If `make` is unavailable, run:
```bash
python -m pip install -e "./ingestion[dev]"
python -m pip install -e "./modeling[dev]"
python -m pip install "dbt-bigquery>=1.9.0"
```

## Run Ingestion
```bash
run-ingestion
```

Or with explicit window:
```bash
run-ingestion --start-date 2026-01-01 --end-date 2026-01-31
```

Idempotency details:
- iNaturalist raw table merges on `observation_id`
- Weather raw table merges on `(grid_cell_id, date)`
- In-memory dedupe occurs before load to reduce duplicate writes

## Run dbt
1. Copy template profile:
```bash
cp dbt/profiles/profiles.yml.template dbt/profiles/profiles.yml
```
2. Install packages + build:
```bash
dbt deps --project-dir dbt --profiles-dir dbt/profiles
dbt build --project-dir dbt --profiles-dir dbt/profiles
```

## Train Baseline Model
```bash
train-model
```

Outputs:
- `modeling/reports/baseline_metrics_<timestamp>.json`
- `modeling/reports/baseline_report_<timestamp>.md`

## dbt Feature Contract (`feat_species_location_day`)
Primary columns used for modeling:
- Keys: `date`, `species_name`, `grid_cell_id`
- Target: `obs_count`
- Weather: `temperature_2m_mean`, `temperature_anomaly`, `precipitation_sum`
- Lagged features: `temp_anom_lag_0..14`, `precip_lag_0..14`
- Seasonality controls: `month`, `day_of_week`, `doy_sin`, `doy_cos`

## CI
GitHub Actions workflow (`.github/workflows/ci.yml`) runs on PR:
- Python unit tests (`pytest ingestion/tests modeling/tests`)
- `dbt deps` + `dbt build --target ci`

Required repository secrets:
- `GCP_PROJECT_ID`
- `BQ_RAW_DATASET`
- `BQ_ANALYTICS_DATASET`
- `BQ_LOCATION`
- `GCP_SERVICE_ACCOUNT_JSON`
