{{ config(materialized='view') }}

with weather as (
  select
    date,
    grid_cell_id,
    temperature_2m_mean,
    precipitation_sum
  from {{ ref('fct_weather_daily') }}
),
anoms as (
  select
    date,
    grid_cell_id,
    temperature_2m_mean,
    precipitation_sum,
    temperature_2m_mean
      - avg(temperature_2m_mean) over (
          partition by grid_cell_id
          order by date
          rows between 30 preceding and 1 preceding
        ) as temperature_anomaly
  from weather
)
select *
from anoms

