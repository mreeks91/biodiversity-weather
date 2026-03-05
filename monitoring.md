# Monitoring and Usage (Redshift + APIs)

Use these as starting points for the migrated stack.

## Inputs

- `REDSHIFT_DATABASE`
- `BQ_RAW_DATASET` (defaults `biodiv_weather_raw`)
- `BQ_ANALYTICS_DATASET` (defaults `biodiv_weather_analytics`)

## 1) Recent query activity

```sql
SELECT query, xid, pid, userid, starttime, endtime, substring(label,1,200) AS label
FROM stl_query
WHERE starttime >= dateadd(day, -7, current_date)
ORDER BY starttime DESC
LIMIT 200;
```

## 2) Failed queries

```sql
SELECT query, starttime, endtime, trim(err_reason) AS err_reason, trim(err_code) AS err_code
FROM stl_error
WHERE starttime >= dateadd(day, -7, current_date)
ORDER BY starttime DESC
LIMIT 200;
```

## 3) Table row/size summary

```sql
SELECT schemaname, "table", sum(rows) AS row_count, sum("size")/1024/1024/1024 AS size_gb
FROM svv_table_info
WHERE schemaname IN ('biodiv_weather_raw','biodiv_weather_analytics')
GROUP BY 1,2
ORDER BY size_gb DESC;
```

## 4) Freshness checks

```sql
SELECT
  max(observed_on) AS max_observed_on,
  max(ingestion_timestamp) AS max_ingestion_ts,
  count(*) AS rows_in_raw_observations
FROM biodiv_weather_raw.inat_observations_raw;
```

```sql
SELECT
  max(date) AS max_feature_date,
  count(*) AS feature_rows
FROM biodiv_weather_analytics.feat_species_location_day;
```

## 5) API behavior note

The API behavior remains unchanged: external calls occur only during `run-ingestion`.
Dashboard reads a static snapshot only.
