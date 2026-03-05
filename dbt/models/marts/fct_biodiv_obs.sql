{{ config(
    materialized='incremental',
    incremental_strategy='delete+insert',
    unique_key='observation_id',
    sort=['observed_on'],
    dist='key',
    distkey='grid_cell_id'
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
    iconic_taxon_name,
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
where observed_on >= dateadd(
  day,
  -{{ var('lookback_days') }},
  coalesce((select max(observed_on) from {{ this }}), cast('1900-01-01' as date))
)
{% endif %}
