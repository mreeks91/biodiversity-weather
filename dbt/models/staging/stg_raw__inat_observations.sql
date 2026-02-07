{{ config(materialized='view') }}

select
  cast(observation_id as string) as observation_id,
  cast(observed_on as date) as observed_on,
  cast(time_observed_at as timestamp) as time_observed_at,
  cast(created_at as timestamp) as created_at,
  cast(updated_at as timestamp) as updated_at,
  cast(quality_grade as string) as quality_grade,
  cast(taxon_id as string) as taxon_id,
  cast(taxon_name as string) as taxon_name,
  cast(species_name as string) as species_name,
  cast(user_id as string) as user_id,
  cast(latitude as float64) as latitude,
  cast(longitude as float64) as longitude,
  cast(grid_cell_id as string) as grid_cell_id,
  cast(place_guess as string) as place_guess,
  cast(source as string) as source,
  cast(ingestion_timestamp as timestamp) as ingestion_timestamp
from {{ source('raw', 'inat_observations_raw') }}

