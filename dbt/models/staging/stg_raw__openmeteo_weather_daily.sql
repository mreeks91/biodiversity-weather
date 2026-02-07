{{ config(materialized='view') }}

select
  cast(date as date) as date,
  cast(grid_cell_id as string) as grid_cell_id,
  cast(latitude as float64) as latitude,
  cast(longitude as float64) as longitude,
  cast(temperature_2m_mean as float64) as temperature_2m_mean,
  cast(temperature_2m_max as float64) as temperature_2m_max,
  cast(temperature_2m_min as float64) as temperature_2m_min,
  cast(precipitation_sum as float64) as precipitation_sum,
  cast(source as string) as source,
  cast(ingestion_timestamp as timestamp) as ingestion_timestamp
from {{ source('raw', 'openmeteo_weather_daily_raw') }}

