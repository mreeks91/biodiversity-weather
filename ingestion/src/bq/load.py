from __future__ import annotations

import uuid
from collections.abc import Iterable
from datetime import datetime, timezone

from google.cloud import bigquery
from google.cloud.exceptions import NotFound


INAT_SCHEMA = [
    bigquery.SchemaField("observation_id", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("observed_on", "DATE", mode="REQUIRED"),
    bigquery.SchemaField("time_observed_at", "TIMESTAMP"),
    bigquery.SchemaField("created_at", "TIMESTAMP"),
    bigquery.SchemaField("updated_at", "TIMESTAMP"),
    bigquery.SchemaField("quality_grade", "STRING"),
    bigquery.SchemaField("taxon_id", "STRING"),
    bigquery.SchemaField("taxon_name", "STRING"),
    bigquery.SchemaField("species_name", "STRING"),
    bigquery.SchemaField("user_id", "STRING"),
    bigquery.SchemaField("latitude", "FLOAT64"),
    bigquery.SchemaField("longitude", "FLOAT64"),
    bigquery.SchemaField("grid_cell_id", "STRING"),
    bigquery.SchemaField("place_guess", "STRING"),
    bigquery.SchemaField("source", "STRING"),
    bigquery.SchemaField("ingestion_timestamp", "TIMESTAMP", mode="REQUIRED"),
]

WEATHER_SCHEMA = [
    bigquery.SchemaField("date", "DATE", mode="REQUIRED"),
    bigquery.SchemaField("grid_cell_id", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("latitude", "FLOAT64"),
    bigquery.SchemaField("longitude", "FLOAT64"),
    bigquery.SchemaField("temperature_2m_mean", "FLOAT64"),
    bigquery.SchemaField("temperature_2m_max", "FLOAT64"),
    bigquery.SchemaField("temperature_2m_min", "FLOAT64"),
    bigquery.SchemaField("precipitation_sum", "FLOAT64"),
    bigquery.SchemaField("source", "STRING"),
    bigquery.SchemaField("ingestion_timestamp", "TIMESTAMP", mode="REQUIRED"),
]


def ensure_dataset(client: bigquery.Client, project_id: str, dataset_id: str, location: str) -> None:
    full_dataset = f"{project_id}.{dataset_id}"
    try:
        client.get_dataset(full_dataset)
    except NotFound:
        dataset = bigquery.Dataset(full_dataset)
        dataset.location = location
        client.create_dataset(dataset)


def ensure_partitioned_table(
    client: bigquery.Client,
    table_id: str,
    schema: list[bigquery.SchemaField],
    partition_field: str,
    clustering_fields: list[str] | None = None,
) -> None:
    try:
        client.get_table(table_id)
        return
    except NotFound:
        pass

    table = bigquery.Table(table_id, schema=schema)
    table.time_partitioning = bigquery.TimePartitioning(
        type_=bigquery.TimePartitioningType.DAY,
        field=partition_field,
    )
    if clustering_fields:
        table.clustering_fields = clustering_fields
    client.create_table(table)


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


def merge_json_rows(
    client: bigquery.Client,
    table_id: str,
    schema: list[bigquery.SchemaField],
    partition_field: str,
    key_fields: list[str],
    rows: list[dict],
    clustering_fields: list[str] | None = None,
) -> int:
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
    temp_table_id = f"{table_id}__tmp_{uuid.uuid4().hex[:8]}"

    temp_table = bigquery.Table(temp_table_id, schema=schema)
    client.create_table(temp_table)
    try:
        load_job_config = bigquery.LoadJobConfig(
            schema=schema,
            write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
        )
        load_job = client.load_table_from_json(clean_rows, temp_table_id, job_config=load_job_config)
        load_job.result()

        table_columns = [field.name for field in schema]
        join_sql = " AND ".join([f"T.`{field}` = S.`{field}`" for field in key_fields])
        update_columns = [name for name in table_columns if name not in key_fields]
        update_sql = ", ".join([f"`{col}` = S.`{col}`" for col in update_columns])
        insert_cols_sql = ", ".join([f"`{col}`" for col in table_columns])
        insert_values_sql = ", ".join([f"S.`{col}`" for col in table_columns])

        merge_sql = f"""
        MERGE `{table_id}` T
        USING `{temp_table_id}` S
        ON {join_sql}
        WHEN MATCHED THEN
          UPDATE SET {update_sql}
        WHEN NOT MATCHED THEN
          INSERT ({insert_cols_sql}) VALUES ({insert_values_sql})
        """
        query_job = client.query(merge_sql)
        query_job.result()
    finally:
        client.delete_table(temp_table_id, not_found_ok=True)

    return len(clean_rows)
