from bq.load import dedupe_records


def test_dedupe_records_uses_last_write_wins():
    rows = [
        {"observation_id": "1", "species_name": "A"},
        {"observation_id": "1", "species_name": "B"},
        {"observation_id": "2", "species_name": "C"},
    ]
    deduped = dedupe_records(rows, key_fields=["observation_id"])
    assert len(deduped) == 2
    row_one = [r for r in deduped if r["observation_id"] == "1"][0]
    assert row_one["species_name"] == "B"

