{{ config(
    materialized='incremental',
    incremental_strategy='merge',
    unique_key='observation_id',
    partition_by={'field': 'observed_on', 'data_type': 'date'},
    cluster_by=['grid_cell_id', 'species_name']
) }}

with src as (
  select
    observation_id,
    observed_on,
    time_observed_at,
    created_at,
    updated_at,
    quality_grade,
    taxon_id,
    taxon_name,
    species_name,
    user_id,
    latitude,
    longitude,
    grid_cell_id,
    place_guess,
    ingestion_timestamp
  from {{ ref('stg_raw__inat_observations') }}
  where observed_on is not null
)
select *
from src
{% if is_incremental() %}
where observed_on >= date_sub(
  coalesce((select max(observed_on) from {{ this }}), date('1900-01-01')),
  interval {{ var('lookback_days') }} day
)
{% endif %}
