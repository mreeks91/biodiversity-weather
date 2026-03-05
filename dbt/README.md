# dbt layer

`dbt/` transforms Redshift RAW tables into a stable feature table for modeling and dashboarding.

## Model flow

`raw` (sources) -> `staging` -> `marts` -> `features`

- `stg_raw__inat_observations`
- `stg_raw__openmeteo_weather_daily`
- `fct_weather_daily`
- `fct_biodiv_obs`
- `agg_species_location_day`
- `feat_species_location_day`

## Configuration

Environment variables:

- `REDSHIFT_HOST`, `REDSHIFT_PORT`, `REDSHIFT_DATABASE`, `REDSHIFT_USER`, `REDSHIFT_PASSWORD`
- `BQ_RAW_DATASET` (default `biodiv_weather_raw`)
- `BQ_ANALYTICS_DATASET` (default `biodiv_weather_analytics`)
- `DBT_LOOKBACK_DAYS` (default `14`)

## Common commands

```bash
cp dbt/profiles/profiles.yml.template dbt/profiles/profiles.yml
dbt deps --project-dir dbt --profiles-dir dbt/profiles
dbt build --project-dir dbt --profiles-dir dbt/profiles
```

Tests/docs:

```bash
dbt test --project-dir dbt --profiles-dir dbt/profiles
dbt docs generate --project-dir dbt --profiles-dir dbt/profiles
```

## Source configuration

Raw source references in `dbt/models/staging/src_raw.yml` use `REDSHIFT_DATABASE` and `BQ_RAW_DATASET`.

## Notes

- Incrementality uses `delete+insert` with date lookbacks for late arrivals.
- Data quality tests are defined in schema files under each model directory.
