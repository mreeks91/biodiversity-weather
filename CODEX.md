# Biodiversity × Climate Interactions (BigQuery + dbt) — Codex Guide

## Objective
Build a production-shaped analytics + modeling platform that quantifies how weather anomalies influence biodiversity observations (birds/insects), with BigQuery + dbt as the durable backend and a DS modeling layer on top.

The portfolio goal is to demonstrate:
- Real, evolving data ingestion (APIs) with robust incremental loading
- A well-designed warehouse (staging → intermediate → marts) in dbt
- Feature engineering in SQL/dbt for downstream modeling
- A reproducible modeling pipeline (Python) and clear evaluation
- Data quality contracts, documentation, and CI

## Scope (MVP → V1)
### MVP (2–3 weeks part-time)
- Ingest daily weather + daily biodiversity observations for a defined geography
- dbt models for clean facts/dims + one feature table
- One modeling notebook/script demonstrating signal (e.g., distributed lag / anomaly response)

### V1 (4–8 weeks)
- Expand geography + add richer features (lags, extremes, seasonality, land cover proxy optional)
- Model comparison, validation, interpretability
- A lightweight “analytics app” artifact (report/dashboard/streamlit) + docs site

## Data Sources (suggested)
Choose 1 biodiversity source and 1 weather source first.

### Biodiversity (pick one to start)
- iNaturalist API: observations by taxon, place, date range
- eBird API: observations/checklists by region/date

### Weather (pick one to start)
- NOAA (e.g., GHCN daily) or Meteostat (simpler UX) or Open-Meteo API

NOTE: Codex should implement the ingestion interfaces so we can swap providers later.

## Tech Stack
- BigQuery (warehouse)
- dbt-core + dbt-bigquery
- Python (ingestion + modeling)
- Optional: Cloud Run / Cloud Functions for scheduled ingestion
- Optional: GitHub Actions CI for dbt build/test and Python unit tests

## Repo Layout
├─ CODEX.md
├─ README.md
├─ docker/ # optional
├─ ingestion/
│ ├─ src/
│ │ ├─ common/ # http, retries, config, logging
│ │ ├─ biodiv/ # inat/ebird clients + loaders
│ │ ├─ weather/ # weather client + loaders
│ │ └─ bq/ # load utilities (write_disposition, schema)
│ ├─ tests/
│ └─ pyproject.toml
├─ dbt/
│ ├─ dbt_project.yml
│ ├─ packages.yml
│ ├─ macros/
│ ├─ models/
│ │ ├─ staging/
│ │ ├─ intermediate/
│ │ ├─ marts/
│ │ └─ features/
│ ├─ snapshots/
│ └─ tests/
├─ modeling/
│ ├─ notebooks/ # exploration (optional)
│ ├─ src/
│ ├─ reports/
│ └─ pyproject.toml
└─ .github/workflows/


## BigQuery Dataset Conventions
Use three datasets (schemas) to make the warehouse shape obvious:
- `<project>.<dataset>_raw`
- `<project>.<dataset>_analytics` (dbt models)
- `<project>.<dataset>_sandbox` (dev scratch, optional)

Tables:
- RAW tables are append-only where possible and partitioned by ingestion date or event date.
- Analytics tables are dbt-managed (incremental where appropriate).

## dbt Modeling Conventions
- staging: `stg_<source>__<entity>` (minimal cleaning, types, renames)
- intermediate: `int_<domain>__<logic>`
- marts: `fct_*`, `dim_*`, `agg_*`
- features: `feat_*` tables at stable grains for modeling

Grain rules (examples):
- `fct_biodiv_obs`: 1 row per observation
- `fct_weather_daily`: 1 row per (station_or_gridcell, date)
- `agg_species_daily`: 1 row per (species, location, date)
- `feat_species_location_day`: 1 row per (species, location, date)

## Incremental Strategy (dbt)
- Use partitioned tables in BigQuery.
- Incremental loads keyed by date partitions:
  - Weather: `date`
  - Observations: `observed_on` or `created_at` (depending on API)
- Use `is_incremental()` filters with a configurable lookback window (e.g., 14–30 days) to handle late-arriving data.

## Data Quality & Tests (dbt)
Minimum tests in MVP:
- `not_null` and `unique` where appropriate (surrogate keys, composite grains)
- accepted values for categorical fields (quality grade, ranks)
- relationship tests between facts and dims
- custom test: “no future dates”
- custom test: grain validation (1 row per key)

Add later:
- freshness tests on sources
- anomaly tests on row counts / missingness

## Modeling Goals (DS Layer)
Start with a clean, defensible analysis:
- Response: daily observation count (or presence/absence) for a species group
- Predictors: weather anomalies + lagged effects + seasonality controls
- Geography: pick a manageable area (e.g., a state or ecoregion)

Suggested MVP models:
- Distributed lag regression (Poisson/NegBin for counts, logistic for presence)
- Baseline seasonal model vs weather-augmented model
- Evaluation: time-based split, calibration and residual checks

Deliverables:
- `modeling/src/train.py` to reproduce results
- `modeling/reports/` with a concise write-up + key charts
- A “feature contract” doc: which `feat_*` table columns feed the model

## CI/CD (GitHub Actions)
MVP:
- Run `dbt deps`, `dbt seed`, `dbt build` on PR
- Run Python unit tests (ingestion utilities + modeling utilities)
- Optional: `sqlfluff` / `ruff` formatting checks

## Secrets & Config
Never commit secrets.
Use:
- `.env` locally (gitignored)
- GitHub Actions secrets for CI
- GCP service account JSON for BigQuery access (least privilege)

## Definition of Done (per stage)
Stage 0: Repo + local dev environment works end-to-end
- `make setup` (or equivalent) installs dependencies
- `dbt debug` works against BigQuery dev dataset

Stage 1: Ingestion working
- A scheduled or manual run loads new data daily into RAW tables
- Idempotent loads (re-run safe)

Stage 2: dbt warehouse
- Staging + marts + feature table built successfully
- Tests pass; docs generated

Stage 3: Modeling
- Training pipeline reads from BigQuery feature table
- Produces metrics + artifacts reproducibly

Stage 4: Portfolio polish
- README: architecture, lineage screenshot, example queries, results
- Clear “how to run” instructions
- Optional dashboard/report/app

## Non-goals (keep focus)
- Building a full data platform with orchestration frameworks from day 1
- Complex real-time streaming
- Over-optimizing modeling before data quality and grains are correct
