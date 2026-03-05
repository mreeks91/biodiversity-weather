{{ config(
    materialized='incremental',
    incremental_strategy='delete+insert',
    unique_key=['grid_cell_id', 'date'],
    sort=['date'],
    dist='key',
    distkey='grid_cell_id'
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
where date >= dateadd(
  day,
  -{{ var('lookback_days') }},
  coalesce((select max(date) from {{ this }}), cast('1900-01-01' as date))
)
{% endif %}
