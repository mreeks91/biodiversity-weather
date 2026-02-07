from __future__ import annotations

import argparse
import logging
from datetime import datetime

from google.cloud import bigquery

from biodiv.inat_client import INaturalistClient
from bq.load import (
    INAT_SCHEMA,
    WEATHER_SCHEMA,
    attach_ingestion_timestamp,
    ensure_dataset,
    merge_json_rows,
)
from common.config import load_config
from common.geo import build_grid
from common.http import create_retry_session
from common.logging import configure_logging
from weather.weather_client import OpenMeteoClient


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Load biodiversity and weather data into BigQuery RAW tables.")
    parser.add_argument("--start-date", type=str, help="Override START_DATE (YYYY-MM-DD).")
    parser.add_argument("--end-date", type=str, help="Override END_DATE (YYYY-MM-DD).")
    return parser.parse_args()


def _maybe_override_dates(args: argparse.Namespace, cfg) -> tuple:
    start_date = cfg.start_date
    end_date = cfg.end_date
    if args.start_date:
        start_date = datetime.strptime(args.start_date, "%Y-%m-%d").date()
    if args.end_date:
        end_date = datetime.strptime(args.end_date, "%Y-%m-%d").date()
    if start_date > end_date:
        raise ValueError("start-date must be <= end-date")
    return start_date, end_date


def main() -> None:
    configure_logging()
    args = parse_args()
    cfg = load_config()
    start_date, end_date = _maybe_override_dates(args, cfg)

    session = create_retry_session(total=cfg.retry_total, backoff_factor=cfg.retry_backoff_factor)

    inat_client = INaturalistClient(
        base_url=cfg.inat_base_url,
        session=session,
        timeout_seconds=cfg.http_timeout_seconds,
        grid_step=cfg.weather_grid_step,
        per_page=cfg.inat_per_page,
        max_pages=cfg.inat_max_pages,
    )
    weather_client = OpenMeteoClient(
        base_url=cfg.openmeteo_base_url,
        session=session,
        timeout_seconds=cfg.http_timeout_seconds,
    )
    bq_client = bigquery.Client(project=cfg.gcp_project_id)

    ensure_dataset(
        client=bq_client,
        project_id=cfg.gcp_project_id,
        dataset_id=cfg.bq_raw_dataset,
        location=cfg.bq_location,
    )

    grid_points = build_grid(
        min_lat=cfg.bbox_min_lat,
        max_lat=cfg.bbox_max_lat,
        min_lon=cfg.bbox_min_lon,
        max_lon=cfg.bbox_max_lon,
        step=cfg.weather_grid_step,
    )
    logging.info("Grid points prepared: %s", len(grid_points))

    logging.info("Fetching iNaturalist observations...")
    inat_rows = inat_client.fetch_observations(
        min_lat=cfg.bbox_min_lat,
        max_lat=cfg.bbox_max_lat,
        min_lon=cfg.bbox_min_lon,
        max_lon=cfg.bbox_max_lon,
        start_date=start_date,
        end_date=end_date,
    )
    inat_rows = attach_ingestion_timestamp(inat_rows)
    logging.info("iNaturalist rows fetched: %s", len(inat_rows))

    logging.info("Fetching Open-Meteo daily weather...")
    weather_rows = weather_client.fetch_daily_weather(
        grid_points=grid_points,
        start_date=start_date,
        end_date=end_date,
    )
    weather_rows = attach_ingestion_timestamp(weather_rows)
    logging.info("Weather rows fetched: %s", len(weather_rows))

    inat_table = f"{cfg.gcp_project_id}.{cfg.bq_raw_dataset}.inat_observations_raw"
    weather_table = f"{cfg.gcp_project_id}.{cfg.bq_raw_dataset}.openmeteo_weather_daily_raw"

    inat_loaded = merge_json_rows(
        client=bq_client,
        table_id=inat_table,
        schema=INAT_SCHEMA,
        partition_field="observed_on",
        key_fields=["observation_id"],
        rows=inat_rows,
        clustering_fields=["grid_cell_id", "species_name"],
    )
    weather_loaded = merge_json_rows(
        client=bq_client,
        table_id=weather_table,
        schema=WEATHER_SCHEMA,
        partition_field="date",
        key_fields=["grid_cell_id", "date"],
        rows=weather_rows,
        clustering_fields=["grid_cell_id"],
    )

    logging.info("Loaded %s iNaturalist rows into %s", inat_loaded, inat_table)
    logging.info("Loaded %s weather rows into %s", weather_loaded, weather_table)


if __name__ == "__main__":
    main()
