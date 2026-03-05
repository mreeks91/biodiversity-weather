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


def _env_int(name: str, default: int) -> int:
    raw_value = os.getenv(name)
    if raw_value is None:
        return default
    return int(raw_value)


def _env_float(name: str, default: float) -> float:
    raw_value = os.getenv(name)
    if raw_value is None:
        return default
    return float(raw_value)


def _env_required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise ValueError(f"{name} is required.")
    return value


@dataclass(frozen=True)
class IngestionConfig:
    redshift_host: str
    redshift_port: int
    redshift_database: str
    redshift_user: str
    redshift_password: str
    bq_raw_dataset: str
    bq_analytics_dataset: str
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

    cfg = IngestionConfig(
        redshift_host=_env_required("REDSHIFT_HOST"),
        redshift_port=_env_int("REDSHIFT_PORT", 5439),
        redshift_database=_env_required("REDSHIFT_DATABASE"),
        redshift_user=_env_required("REDSHIFT_USER"),
        redshift_password=_env_required("REDSHIFT_PASSWORD"),
        bq_raw_dataset=os.getenv("BQ_RAW_DATASET", "biodiv_weather_raw"),
        bq_analytics_dataset=os.getenv("BQ_ANALYTICS_DATASET", "biodiv_weather_analytics"),
        bbox_min_lat=float(os.getenv("BBOX_MIN_LAT", "36.8")),
        bbox_max_lat=float(os.getenv("BBOX_MAX_LAT", "38.4")),
        bbox_min_lon=float(os.getenv("BBOX_MIN_LON", "-123.0")),
        bbox_max_lon=float(os.getenv("BBOX_MAX_LON", "-121.2")),
        weather_grid_step=float(os.getenv("WEATHER_GRID_STEP", "0.5")),
        start_date=_env_date("START_DATE", default_start),
        end_date=_env_date("END_DATE", today),
        inat_base_url=os.getenv("INAT_BASE_URL", "https://api.inaturalist.org/v1"),
        openmeteo_base_url=os.getenv("OPEN_METEO_BASE_URL", "https://archive-api.open-meteo.com/v1"),
        http_timeout_seconds=_env_int("HTTP_TIMEOUT_SECONDS", 30),
        retry_total=_env_int("HTTP_RETRY_TOTAL", 5),
        retry_backoff_factor=_env_float("HTTP_RETRY_BACKOFF_FACTOR", 0.5),
        inat_per_page=_env_int("INAT_PER_PAGE", 200),
        inat_max_pages=_env_int("INAT_MAX_PAGES", 50),
    )

    if cfg.start_date > cfg.end_date:
        raise ValueError("START_DATE must be <= END_DATE.")

    return cfg
