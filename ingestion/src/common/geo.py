from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class GridPoint:
    grid_cell_id: str
    latitude: float
    longitude: float


def _precision(step: float) -> int:
    d = Decimal(str(step)).normalize()
    return max(0, -d.as_tuple().exponent)


def snap_to_grid(value: float, step: float) -> float:
    return math.floor(value / step) * step


def grid_cell_id(latitude: float, longitude: float, step: float) -> str:
    lat = snap_to_grid(latitude, step)
    lon = snap_to_grid(longitude, step)
    precision = _precision(step)
    return f"{lat:.{precision}f},{lon:.{precision}f}"


def build_grid(
    min_lat: float,
    max_lat: float,
    min_lon: float,
    max_lon: float,
    step: float,
) -> list[GridPoint]:
    if step <= 0:
        raise ValueError("Grid step must be > 0.")

    precision = _precision(step)
    lat = snap_to_grid(min_lat, step)
    points: list[GridPoint] = []

    while lat <= max_lat:
        lon = snap_to_grid(min_lon, step)
        while lon <= max_lon:
            points.append(
                GridPoint(
                    grid_cell_id=f"{lat:.{precision}f},{lon:.{precision}f}",
                    latitude=lat,
                    longitude=lon,
                )
            )
            lon = round(lon + step, precision + 2)
        lat = round(lat + step, precision + 2)

    return points

