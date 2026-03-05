from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any, Iterable

import requests

from common.geo import grid_cell_id
from common.http import get_json


@dataclass
class INaturalistClient:
    base_url: str
    session: requests.Session
    timeout_seconds: int
    grid_step: float
    per_page: int = 200
    max_pages: int = 50

    def fetch_observations(
        self,
        min_lat: float,
        max_lat: float,
        min_lon: float,
        max_lon: float,
        start_date: date,
        end_date: date,
    ) -> list[dict[str, Any]]:
        endpoint = f"{self.base_url}/observations"
        all_records: list[dict[str, Any]] = []

        for page in range(1, self.max_pages + 1):
            params = {
                "d1": start_date.isoformat(),
                "d2": end_date.isoformat(),
                "swlat": min_lat,
                "swlng": min_lon,
                "nelat": max_lat,
                "nelng": max_lon,
                "quality_grade": "research",
                "order_by": "observed_on",
                "order": "asc",
                "page": page,
                "per_page": self.per_page,
            }
            payload = get_json(self.session, endpoint, params=params, timeout_seconds=self.timeout_seconds)
            results = payload.get("results", [])
            if not results:
                break

            all_records.extend(self._normalize_results(results))

            total_results = int(payload.get("total_results", 0))
            if total_results > 0 and page * self.per_page >= total_results:
                break

        return all_records

    def _normalize_results(self, observations: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
        records: list[dict[str, Any]] = []
        for obs in observations:
            obs_id = obs.get("id")
            if obs_id is None:
                continue
            lat, lon = _extract_lat_lon(obs)
            if lat is None or lon is None:
                continue

            observed_on = obs.get("observed_on")
            if not observed_on:
                continue

            taxon = obs.get("taxon") or {}
            user = obs.get("user") or {}
            records.append(
                {
                    "observation_id": str(obs_id),
                    "observed_on": observed_on,
                    "time_observed_at": obs.get("time_observed_at"),
                    "created_at": obs.get("created_at"),
                    "updated_at": obs.get("updated_at"),
                    "quality_grade": obs.get("quality_grade"),
                    "taxon_id": str(taxon.get("id")) if taxon.get("id") is not None else None,
                    "taxon_name": taxon.get("name"),
                    "species_name": taxon.get("preferred_common_name") or taxon.get("name"),
                    "iconic_taxon_name": obs.get("iconic_taxon_name") or obs.get("iconic_taxon"),
                    "user_id": str(user.get("id")) if user.get("id") is not None else None,
                    "latitude": lat,
                    "longitude": lon,
                    "grid_cell_id": grid_cell_id(lat, lon, self.grid_step),
                    "place_guess": obs.get("place_guess"),
                    "source": "iNaturalist",
                }
            )

        return records


def _extract_lat_lon(observation: dict[str, Any]) -> tuple[float | None, float | None]:
    geojson = observation.get("geojson") or {}
    coordinates = geojson.get("coordinates")
    if isinstance(coordinates, list) and len(coordinates) == 2:
        lon, lat = coordinates
        return _to_float(lat), _to_float(lon)

    location = observation.get("location")
    if isinstance(location, str) and "," in location:
        lat, lon = location.split(",", 1)
        return _to_float(lat), _to_float(lon)

    return None, None


def _to_float(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
