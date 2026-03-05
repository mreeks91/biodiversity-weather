{{ config(
    materialized='incremental',
    incremental_strategy='delete+insert',
    unique_key=['species_name', 'grid_cell_id', 'date'],
    sort=['date'],
    dist='key',
    distkey='grid_cell_id'
) }}

with obs as (
  select
    observed_on as date,
    species_name,
    grid_cell_id,
    count(*) as obs_count,
    max(iconic_taxon_name) as iconic_taxon_name
  from {{ ref('fct_biodiv_obs') }}
  where species_name is not null
  {% if is_incremental() %}
    and observed_on >= dateadd(
      day,
      -{{ var('lookback_days') }},
      coalesce((select max(date) from {{ this }}), cast('1900-01-01' as date))
    )
  {% endif %}
  group by 1, 2, 3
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
  obs.grid_cell_id,
  obs.obs_count,
  obs.iconic_taxon_name,
  weather.temperature_2m_mean,
  weather.temperature_2m_max,
  weather.temperature_2m_min,
  weather.precipitation_sum
from obs
left join weather
  using (date, grid_cell_id)
