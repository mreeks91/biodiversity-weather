{{ config(
    materialized='incremental',
    incremental_strategy='merge',
    unique_key=['species_name', 'grid_cell_id', 'date'],
    partition_by={'field': 'date', 'data_type': 'date'},
    cluster_by=['species_name', 'grid_cell_id']
) }}

with base as (
  select
    agg.date,
    agg.species_name,
    agg.taxon_id,
    agg.grid_cell_id,
    agg.obs_count,
    weather.temperature_2m_mean,
    weather.temperature_anomaly,
    weather.precipitation_sum
  from {{ ref('agg_species_location_day') }} agg
  left join {{ ref('int_weather__daily_anomalies') }} weather
    using (date, grid_cell_id)
  {% if is_incremental() %}
  where agg.date >= date_sub(
    coalesce((select max(date) from {{ this }}), date('1900-01-01')),
    interval {{ var('lookback_days') }} day
  )
  {% endif %}
),
lagged as (
  select
    *,
    {% for lag in range(0, 15) %}
    lag(temperature_anomaly, {{ lag }}) over (
      partition by species_name, grid_cell_id
      order by date
    ) as temp_anom_lag_{{ lag }},
    lag(precipitation_sum, {{ lag }}) over (
      partition by species_name, grid_cell_id
      order by date
    ) as precip_lag_{{ lag }}{% if not loop.last %},{% endif %}
    {% endfor %}
  from base
)
select
  date,
  species_name,
  taxon_id,
  grid_cell_id,
  obs_count,
  temperature_2m_mean,
  temperature_anomaly,
  precipitation_sum,
  {% for lag in range(0, 15) %}
  temp_anom_lag_{{ lag }},
  precip_lag_{{ lag }},
  {% endfor %}
  extract(month from date) as month,
  extract(dayofweek from date) as day_of_week,
  sin((2 * acos(-1) * extract(dayofyear from date)) / 366.0) as doy_sin,
  cos((2 * acos(-1) * extract(dayofyear from date)) / 366.0) as doy_cos
from lagged
