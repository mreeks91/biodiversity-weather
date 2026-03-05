{{ config(materialized='view') }}

select
  cast(observation_id as varchar) as observation_id,
  cast(observed_on as date) as observed_on,
  cast(time_observed_at as timestamp) as time_observed_at,
  cast(created_at as timestamp) as created_at,
  cast(updated_at as timestamp) as updated_at,
  cast(quality_grade as varchar) as quality_grade,
  cast(taxon_id as varchar) as taxon_id,
  cast(taxon_name as varchar) as taxon_name,
  cast(species_name as varchar) as species_name,
  cast(iconic_taxon_name as varchar) as iconic_taxon_name,
  cast(user_id as varchar) as user_id,
  cast(latitude as double precision) as latitude,
  cast(longitude as double precision) as longitude,
  cast(grid_cell_id as varchar) as grid_cell_id,
  cast(place_guess as varchar) as place_guess,
  cast(source as varchar) as source,
  cast(ingestion_timestamp as timestamp) as ingestion_timestamp
from {{ source('raw', 'inat_observations_raw') }}
