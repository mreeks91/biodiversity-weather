{{ config(materialized='view') }}

select
  cast(date as date) as date,
  cast(grid_cell_id as varchar) as grid_cell_id,
  cast(latitude as double precision) as latitude,
  cast(longitude as double precision) as longitude,
  cast(temperature_2m_mean as double precision) as temperature_2m_mean,
  cast(temperature_2m_max as double precision) as temperature_2m_max,
  cast(temperature_2m_min as double precision) as temperature_2m_min,
  cast(precipitation_sum as double precision) as precipitation_sum,
  cast(source as varchar) as source,
  cast(ingestion_timestamp as timestamp) as ingestion_timestamp
from {{ source('raw', 'openmeteo_weather_daily_raw') }}
