from datetime import date

from common.geo import GridPoint
from weather.weather_client import OpenMeteoClient


class _FakeSession:
    def get(self, url, params=None, timeout=30):
        class _Resp:
            def raise_for_status(self):
                return None

            def json(self):
                return {
                    "daily": {
                        "time": ["2026-01-01", "2026-01-02"],
                        "temperature_2m_mean": [10.0, 11.0],
                        "temperature_2m_max": [12.0, 13.0],
                        "temperature_2m_min": [8.0, 9.0],
                        "precipitation_sum": [0.1, 0.0],
                    }
                }

        return _Resp()


def test_fetch_daily_weather():
    client = OpenMeteoClient(
        base_url="https://archive-api.open-meteo.com/v1",
        session=_FakeSession(),
        timeout_seconds=30,
    )
    points = [GridPoint(grid_cell_id="37.0,-122.0", latitude=37.0, longitude=-122.0)]

    rows = client.fetch_daily_weather(points, start_date=date(2026, 1, 1), end_date=date(2026, 1, 2))

    assert len(rows) == 2
    assert rows[0]["grid_cell_id"] == "37.0,-122.0"
    assert rows[0]["temperature_2m_mean"] == 10.0

