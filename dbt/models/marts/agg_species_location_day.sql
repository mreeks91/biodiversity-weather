{{ config(
    materialized='incremental',
    incremental_strategy='merge',
    unique_key=['species_name', 'grid_cell_id', 'date'],
    partition_by={'field': 'date', 'data_type': 'date'},
    cluster_by=['species_name', 'grid_cell_id']
) }}

with obs as (
  select
    observed_on as date,
    species_name,
    taxon_id,
    grid_cell_id,
    count(*) as obs_count
  from {{ ref('fct_biodiv_obs') }}
  where species_name is not null
  {% if is_incremental() %}
    and observed_on >= date_sub(
      coalesce((select max(date) from {{ this }}), date('1900-01-01')),
      interval {{ var('lookback_days') }} day
    )
  {% endif %}
  group by 1, 2, 3, 4
),
weather as (
  select
    date,
    grid_cell_id,
    temperature_2m_mean,
    temperature_2m_max,
    temperature_2m_min,
    precipitation_sum
  from {{ ref('fct_weather_daily') }}
)
select
  obs.date,
  obs.species_name,
  obs.taxon_id,
  obs.grid_cell_id,
  obs.obs_count,
  weather.temperature_2m_mean,
  weather.temperature_2m_max,
  weather.temperature_2m_min,
  weather.precipitation_sum
from obs
left join weather
  using (date, grid_cell_id)
