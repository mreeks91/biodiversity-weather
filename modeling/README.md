# Modeling

`modeling/` reads the dbt feature table from Redshift, trains a baseline Poisson model, and can export features for the static dashboard.

## Required configuration

- `REDSHIFT_HOST`
- `REDSHIFT_PORT` (default `5439`)
- `REDSHIFT_DATABASE`
- `REDSHIFT_USER`
- `REDSHIFT_PASSWORD`
- `BQ_ANALYTICS_DATASET` (default `biodiv_weather_analytics`)
- `FEATURE_TABLE` (default `feat_species_location_day`)
- `MODEL_TARGET_COL` (default `obs_count`)
- `MODEL_TRAIN_FRACTION` (default `0.8`)
- `MODEL_REPORT_DIR`

## Run training

```bash
train-model
```

Outputs:

- `baseline_metrics_<timestamp>.json`
- `baseline_report_<timestamp>.md`

Both are written under `MODEL_REPORT_DIR`.

## Export snapshot for dashboard

```bash
export-features --output dashboard/data/feat_species_location_day.parquet
```

The dashboard reads this static file and applies interactive filters on:
- `iconic_taxon_name` (e.g., birds/reptiles/amphibians)
- `species_name`
- `grid_cell_id`
- date range
