from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from dotenv import load_dotenv


def _parse_date(value: str) -> date:
    return datetime.strptime(value, "%Y-%m-%d").date()


def _env_date(name: str, default: date) -> date:
    raw_value = os.getenv(name)
    if not raw_value:
        return default
    return _parse_date(raw_value)


@dataclass(frozen=True)
class IngestionConfig:
    gcp_project_id: str
    bq_location: str
    bq_raw_dataset: str
    bbox_min_lat: float
    bbox_max_lat: float
    bbox_min_lon: float
    bbox_max_lon: float
    weather_grid_step: float
    start_date: date
    end_date: date
    inat_base_url: str
    openmeteo_base_url: str
    http_timeout_seconds: int
    retry_total: int
    retry_backoff_factor: float
    inat_per_page: int
    inat_max_pages: int


def load_config() -> IngestionConfig:
    load_dotenv()

    today = date.today()
    default_start = today - timedelta(days=60)

    project_id = os.getenv("GCP_PROJECT_ID")
    if not project_id:
        raise ValueError("GCP_PROJECT_ID is required.")

    cfg = IngestionConfig(
        gcp_project_id=project_id,
        bq_location=os.getenv("BQ_LOCATION", "US"),
        bq_raw_dataset=os.getenv("BQ_RAW_DATASET", "biodiv_weather_raw"),
        bbox_min_lat=float(os.getenv("BBOX_MIN_LAT", "36.8")),
        bbox_max_lat=float(os.getenv("BBOX_MAX_LAT", "38.4")),
        bbox_min_lon=float(os.getenv("BBOX_MIN_LON", "-123.0")),
        bbox_max_lon=float(os.getenv("BBOX_MAX_LON", "-121.2")),
        weather_grid_step=float(os.getenv("WEATHER_GRID_STEP", "0.5")),
        start_date=_env_date("START_DATE", default_start),
        end_date=_env_date("END_DATE", today),
        inat_base_url=os.getenv("INAT_BASE_URL", "https://api.inaturalist.org/v1"),
        openmeteo_base_url=os.getenv("OPEN_METEO_BASE_URL", "https://archive-api.open-meteo.com/v1"),
        http_timeout_seconds=int(os.getenv("HTTP_TIMEOUT_SECONDS", "30")),
        retry_total=int(os.getenv("HTTP_RETRY_TOTAL", "5")),
        retry_backoff_factor=float(os.getenv("HTTP_RETRY_BACKOFF_FACTOR", "0.5")),
        inat_per_page=int(os.getenv("INAT_PER_PAGE", "200")),
        inat_max_pages=int(os.getenv("INAT_MAX_PAGES", "50")),
    )

    if cfg.start_date > cfg.end_date:
        raise ValueError("START_DATE must be <= END_DATE.")

    return cfg

