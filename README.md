# Biodiversity × Climate Interactions

This repository implements a small analytics stack for linking biodiversity observations with daily weather by location and day.

## Primary function

- Collect iNaturalist observations and Open-Meteo daily weather.
- Persist raw data into **Redshift**.
- Build feature tables in **dbt**.
- Train a baseline Poisson model in Python.
- Publish a simple Streamlit dashboard over a **static snapshot** of the feature table (no live API calls).

## Architecture

```
iNaturalist API + Open-Meteo API
    |
    v
ingestion/src/run_ingestion.py
    |
    v
Redshift RAW schemas
- inat_observations_raw
- openmeteo_weather_daily_raw
    |
    v
dbt (raw -> staging -> marts -> features)
- feat_species_location_day
    |
    v
modeling/src/train.py (metrics + outputs)
modeling/src/export_snapshot.py (static dashboard snapshot)
    |
    v
dashboard/app.py (Streamlit)
```

## Repository map

```text
ingestion/      -> API clients + Redshift raw loaders
dbt/            -> Transformation layer (staging/marts/features)
modeling/       -> Baseline training and feature snapshot export
dashboard/      -> Static demo dashboard
.github/        -> CI workflow
```

## Minimum viable run on a local machine

1. Prepare dependencies

```bash
python -m pip install --upgrade pip
make setup
```

2. Configure env

Copy `.env.example` to `.env` and set at least:

```dotenv
REDSHIFT_HOST=your-redshift-cluster.region.redshift.amazonaws.com
REDSHIFT_PORT=5439
REDSHIFT_DATABASE=your_redshift_db
REDSHIFT_USER=your_redshift_user
REDSHIFT_PASSWORD=your_redshift_password
BQ_RAW_DATASET=biodiv_weather_raw
BQ_ANALYTICS_DATASET=biodiv_weather_analytics
```

3. Load raw tables

```bash
run-ingestion
```

4. Build transformed tables

```bash
cp dbt/profiles/profiles.yml.template dbt/profiles/profiles.yml
dbt deps --project-dir dbt --profiles-dir dbt/profiles
dbt build --project-dir dbt --profiles-dir dbt/profiles
```

5. Export a static dashboard snapshot

```bash
export-features --output dashboard/data/feat_species_location_day.parquet
```

6. Optional: train baseline

```bash
train-model
```

7. Run the dashboard

```bash
make dashboard-run
```

Then open `http://localhost:8501`.

The dashboard intentionally never calls iNaturalist or Open-Meteo; it reads only the exported snapshot.

## Environment variables

Core variables are in `.env.example`:

- Redshift:
  - `REDSHIFT_HOST`, `REDSHIFT_PORT`, `REDSHIFT_DATABASE`, `REDSHIFT_USER`, `REDSHIFT_PASSWORD`
- Ingestion:
  - `BQ_RAW_DATASET`, `BQ_ANALYTICS_DATASET`
  - `BBOX_*`, `WEATHER_GRID_STEP`, optional `START_DATE`/`END_DATE`
- Modeling/dashboard:
  - `FEATURE_TABLE`, `MODEL_TARGET_COL`, `MODEL_TRAIN_FRACTION`
  - `MODEL_REPORT_DIR`
  - `DASHBOARD_DATA_URI` (optional; defaults to local static file)

## Docs

- `ingestion/README.md`
- `dbt/README.md`
- `modeling/README.md`
- `monitoring.md`
- `dashboard/README.md`

## AWS hosting (minimal)

The dashboard can be hosted statically with the existing Dockerfile:

1. Build/push image to Amazon ECR.
2. Deploy as an ECS/Fargate service or App Runner service.
3. Set environment variable `DASHBOARD_DATA_URI` in the service.
4. Keep the snapshot file packaged in the container image or mount it from S3 (`s3://...`) at runtime.
