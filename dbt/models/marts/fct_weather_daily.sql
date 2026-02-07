{{ config(
    materialized='incremental',
    incremental_strategy='merge',
    unique_key=['grid_cell_id', 'date'],
    partition_by={'field': 'date', 'data_type': 'date'},
    cluster_by=['grid_cell_id']
) }}

with src as (
  select
    date,
    grid_cell_id,
    latitude,
    longitude,
    temperature_2m_mean,
    temperature_2m_max,
    temperature_2m_min,
    precipitation_sum,
    ingestion_timestamp
  from {{ ref('stg_raw__openmeteo_weather_daily') }}
  where date is not null
)
select *
from src
{% if is_incremental() %}
where date >= date_sub(
  coalesce((select max(date) from {{ this }}), date('1900-01-01')),
  interval {{ var('lookback_days') }} day
)
{% endif %}
