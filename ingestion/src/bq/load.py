from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime, timezone
from urllib.parse import quote_plus
from typing import Any

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy import text


INAT_SCHEMA = [
    ("observation_id", "VARCHAR(64) NOT NULL"),
    ("observed_on", "DATE NOT NULL"),
    ("time_observed_at", "TIMESTAMP"),
    ("created_at", "TIMESTAMP"),
    ("updated_at", "TIMESTAMP"),
    ("quality_grade", "VARCHAR(50)"),
    ("taxon_id", "VARCHAR(64)"),
    ("taxon_name", "VARCHAR(255)"),
    ("species_name", "VARCHAR(255)"),
    ("iconic_taxon_name", "VARCHAR(80)"),
    ("user_id", "VARCHAR(64)"),
    ("latitude", "FLOAT8"),
    ("longitude", "FLOAT8"),
    ("grid_cell_id", "VARCHAR(64)"),
    ("place_guess", "VARCHAR(255)"),
    ("source", "VARCHAR(64)"),
    ("ingestion_timestamp", "TIMESTAMP NOT NULL"),
]

WEATHER_SCHEMA = [
    ("date", "DATE NOT NULL"),
    ("grid_cell_id", "VARCHAR(64) NOT NULL"),
    ("latitude", "FLOAT8"),
    ("longitude", "FLOAT8"),
    ("temperature_2m_mean", "FLOAT8"),
    ("temperature_2m_max", "FLOAT8"),
    ("temperature_2m_min", "FLOAT8"),
    ("precipitation_sum", "FLOAT8"),
    ("source", "VARCHAR(64)"),
    ("ingestion_timestamp", "TIMESTAMP NOT NULL"),
]


def _fq_name(table_id: str) -> str:
    return ".".join([f'"{part}"' for part in table_id.split(".")])


def _schema_sql(schema: list[tuple[str, str]]) -> str:
    return ", ".join([f'"{name}" {dtype}' for name, dtype in schema])


def create_engine_from_config(cfg) -> Engine:
    user = quote_plus(cfg.redshift_user)
    password = quote_plus(cfg.redshift_password)
    return create_engine(
        "postgresql+psycopg2://"
        f"{user}:{password}@{cfg.redshift_host}:{cfg.redshift_port}/{cfg.redshift_database}",
        pool_pre_ping=True,
    )


def ensure_dataset(client: Engine, dataset_id: str, location: str | None = None) -> None:
    # location is kept for backward compatibility; Redshift uses schemas.
    del location
    ddl = text(f'CREATE SCHEMA IF NOT EXISTS "{dataset_id}"')
    with client.begin() as conn:
        conn.execute(ddl)


def ensure_partitioned_table(
    client: Engine,
    table_id: str,
    schema: list[tuple[str, str]],
    partition_field: str,
    clustering_fields: list[str] | None = None,
) -> None:
    del partition_field
    del clustering_fields
    ddl = text(f"CREATE TABLE IF NOT EXISTS {_fq_name(table_id)} ({_schema_sql(schema)})")
    with client.begin() as conn:
        conn.execute(ddl)


def attach_ingestion_timestamp(records: Iterable[dict]) -> list[dict]:
    now = datetime.now(tz=timezone.utc).isoformat()
    output = []
    for record in records:
        stamped = dict(record)
        stamped["ingestion_timestamp"] = now
        output.append(stamped)
    return output


def dedupe_records(records: list[dict], key_fields: list[str]) -> list[dict]:
    deduped: dict[tuple, dict] = {}
    for record in records:
        key = tuple(record.get(field) for field in key_fields)
        deduped[key] = record
    return list(deduped.values())


def _temp_table_name(base: str) -> str:
    return f"tmp_{base.replace('.', '_')}"


def _cast_rows(schema: list[tuple[str, str]], rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    expected_columns = [name for name, _ in schema]
    prepared = []
    for row in rows:
        clean_row = {name: row.get(name) for name in expected_columns}
        prepared.append(clean_row)
    return prepared


def merge_json_rows(
    client: Engine,
    table_id: str,
    schema: list[tuple[str, str]],
    partition_field: str,
    key_fields: list[str],
    rows: list[dict],
    clustering_fields: list[str] | None = None,
) -> int:
    del partition_field
    del clustering_fields
    if not rows:
        return 0

    ensure_partitioned_table(
        client=client,
        table_id=table_id,
        schema=schema,
        partition_field=partition_field,
        clustering_fields=clustering_fields,
    )

    clean_rows = dedupe_records(rows, key_fields=key_fields)
    schema_columns = [name for name, _ in schema]
    temp_table = _temp_table_name(f"{table_id}_{id(clean_rows)}")

    create_stmt = text(f"CREATE TEMP TABLE {temp_table} ({_schema_sql(schema)})")
    insert_stmt = text(
        f"INSERT INTO {temp_table} ({', '.join([f'\"{c}\"' for c in schema_columns])}) "
        f"VALUES ({', '.join([f':{c}' for c in schema_columns])})"
    )
    select_columns = ", ".join([f'"{name}"' for name in schema_columns])

    match_clause = " AND ".join([f't."{field}" = s."{field}"' for field in key_fields])

    with client.begin() as conn:
        conn.execute(create_stmt)
        conn.execute(insert_stmt, _cast_rows(schema, clean_rows))
        if key_fields:
            delete_stmt = text(
                f"DELETE FROM {_fq_name(table_id)} USING {temp_table} s WHERE {match_clause}"
            )
            conn.execute(delete_stmt)
        conn.execute(
            text(f"INSERT INTO {_fq_name(table_id)} ({select_columns}) SELECT {select_columns} FROM {temp_table}")
        )
        conn.execute(text(f"DROP TABLE IF EXISTS {temp_table}"))

    return len(clean_rows)
