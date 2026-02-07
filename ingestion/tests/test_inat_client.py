from datetime import date

from biodiv.inat_client import INaturalistClient


class _FakeSession:
    def __init__(self, payloads):
        self._payloads = payloads
        self.calls = 0

    def get(self, url, params=None, timeout=30):
        payload = self._payloads[self.calls]
        self.calls += 1

        class _Resp:
            def __init__(self, p):
                self._p = p

            def raise_for_status(self):
                return None

            def json(self):
                return self._p

        return _Resp(payload)


def test_fetch_observations_paginates():
    payloads = [
        {
            "total_results": 2,
            "results": [
                {
                    "id": 1,
                    "observed_on": "2026-01-01",
                    "taxon": {"id": 11, "name": "Corvus brachyrhynchos"},
                    "user": {"id": 21},
                    "geojson": {"coordinates": [-122.0, 37.0]},
                    "quality_grade": "research",
                },
            ],
        },
        {
            "total_results": 2,
            "results": [
                {
                    "id": 2,
                    "observed_on": "2026-01-02",
                    "taxon": {"id": 12, "name": "Passer domesticus"},
                    "user": {"id": 22},
                    "geojson": {"coordinates": [-122.1, 37.1]},
                    "quality_grade": "research",
                }
            ],
        },
    ]
    client = INaturalistClient(
        base_url="https://api.inaturalist.org/v1",
        session=_FakeSession(payloads),
        timeout_seconds=30,
        grid_step=0.5,
        per_page=1,
        max_pages=10,
    )

    rows = client.fetch_observations(
        min_lat=36.0,
        max_lat=38.0,
        min_lon=-123.0,
        max_lon=-121.0,
        start_date=date(2026, 1, 1),
        end_date=date(2026, 1, 2),
    )

    assert len(rows) == 2
    assert rows[0]["observation_id"] == "1"
    assert "grid_cell_id" in rows[0]

