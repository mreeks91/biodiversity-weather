# Biodiversity × Climate Interactions — Codex Guide

## Objective
Build a compact analytics + modeling stack that links biodiversity observations to weather signals, backed by AWS Redshift and a minimal AWS-hosted demo dashboard.

## Scope
- Ingestion: collect from iNaturalist and Open-Meteo on demand.
- Warehouse: stage and aggregate in Redshift via dbt.
- Modeling: baseline Poisson regression on engineered lag features.
- Demo: Streamlit dashboard over a static feature snapshot (no live API calls).

## Tech Stack
- Python (ingestion + modeling)
- AWS Redshift
- dbt-core + dbt-redshift
- Streamlit dashboard
- GitHub Actions

## Architectural conventions
- `ingestion` uses UTC-normalized load timestamp and dedupe-on-key before upsert.
- Raw to staging to marts to feature table via dbt.
- Shared table grain in features: `(species_name, grid_cell_id, date)`.
- Filter dimensions include `iconic_taxon_name` for kind-level exploration (birds/reptiles/amphibians/etc.).

## Dataflow summary
1. Fetch observations + weather
2. Upsert into Redshift RAW tables
3. Build/refresh feature model in dbt
4. Train model (optional) and write reports
5. Export static feature snapshot
6. Host dashboard against snapshot

## Repo layout
- `ingestion/`: API clients and Redshift raw loaders
- `dbt/`: transformations and quality checks
- `modeling/`: training + snapshot export scripts
- `dashboard/`: static dashboard app and dependencies
- `monitoring.md`: Redshift monitoring queries

## Definition of done
- `make setup` works
- `run-ingestion` runs
- `dbt build` runs for chosen target schemas
- feature table exists and can be exported
- dashboard runs from static snapshot
