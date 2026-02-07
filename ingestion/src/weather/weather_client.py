from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

import requests

from common.geo import GridPoint
from common.http import get_json


@dataclass
class OpenMeteoClient:
    base_url: str
    session: requests.Session
    timeout_seconds: int

    def fetch_daily_weather(
        self,
        grid_points: list[GridPoint],
        start_date: date,
        end_date: date,
    ) -> list[dict[str, Any]]:
        endpoint = f"{self.base_url}/archive"
        rows: list[dict[str, Any]] = []

        for point in grid_points:
            params = {
                "latitude": point.latitude,
                "longitude": point.longitude,
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
                "daily": (
                    "temperature_2m_mean,temperature_2m_max,temperature_2m_min,"
                    "precipitation_sum"
                ),
                "timezone": "UTC",
            }
            payload = get_json(self.session, endpoint, params=params, timeout_seconds=self.timeout_seconds)
            rows.extend(_normalize_daily_payload(payload, point))

        return rows


def _normalize_daily_payload(payload: dict[str, Any], point: GridPoint) -> list[dict[str, Any]]:
    daily = payload.get("daily") or {}
    dates = daily.get("time") or []
    temp_mean = daily.get("temperature_2m_mean") or []
    temp_max = daily.get("temperature_2m_max") or []
    temp_min = daily.get("temperature_2m_min") or []
    precip = daily.get("precipitation_sum") or []

    count = min(len(dates), len(temp_mean), len(temp_max), len(temp_min), len(precip))
    records: list[dict[str, Any]] = []
    for idx in range(count):
        records.append(
            {
                "date": dates[idx],
                "grid_cell_id": point.grid_cell_id,
                "latitude": point.latitude,
                "longitude": point.longitude,
                "temperature_2m_mean": _to_float(temp_mean[idx]),
                "temperature_2m_max": _to_float(temp_max[idx]),
                "temperature_2m_min": _to_float(temp_min[idx]),
                "precipitation_sum": _to_float(precip[idx]),
                "source": "Open-Meteo",
            }
        )
    return records


def _to_float(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None

