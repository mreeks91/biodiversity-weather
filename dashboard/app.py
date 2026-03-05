from __future__ import annotations

import io
import os

import pandas as pd
import streamlit as st

try:
    import boto3
    from botocore.exceptions import ClientError
except Exception:  # pragma: no cover
    boto3 = None
    ClientError = Exception


def _parse_date_range(df: pd.DataFrame) -> tuple[pd.Timestamp, pd.Timestamp]:
    df_dates = pd.to_datetime(df["date"]).dropna()
    return df_dates.min(), df_dates.max()


def _default_data_uri() -> str:
    candidates = [
        "data/feat_species_location_day.parquet",
        "dashboard/data/feat_species_location_day.parquet",
        "data/feat_species_location_day.csv",
        "dashboard/data/feat_species_location_day.csv",
    ]
    for uri in candidates:
        if os.path.exists(uri):
            return uri
    return "dashboard/data/feat_species_location_day.parquet"


def _load_data(uri: str) -> pd.DataFrame:
    if uri.startswith("s3://"):
        if boto3 is None:
            raise RuntimeError("boto3 is required for S3-backed snapshots.")
        _, rest = uri.split("s3://", 1)
        bucket, key = rest.split("/", 1)
        s3 = boto3.client("s3")
        try:
            obj = s3.get_object(Bucket=bucket, Key=key)
        except ClientError as exc:
            raise RuntimeError(f"Failed to read S3 object: {exc}") from exc
        data = io.BytesIO(obj["Body"].read())
        if key.lower().endswith(".csv"):
            return pd.read_csv(data)
        return pd.read_parquet(data)

    if not os.path.exists(uri):
        raise RuntimeError(f"Dashboard data file not found: {uri}")
    if uri.lower().endswith(".csv"):
        return pd.read_csv(uri)
    return pd.read_parquet(uri)


def main() -> None:
    st.set_page_config(page_title="Biodiversity x Climate Demo", layout="wide")
    st.title("Biodiversity x Climate Explorer")

    data_uri = os.getenv("DASHBOARD_DATA_URI", _default_data_uri())
    st.markdown("Data source is static pipeline output; no live iNaturalist/Open-Meteo calls are made.")

    try:
        df = _load_data(data_uri)
    except Exception as exc:
        st.error(f"Could not load snapshot data from `{data_uri}`: {exc}")
        st.stop()

    if df.empty:
        st.warning("Snapshot is empty.")
        st.stop()

    for required in ["date", "species_name", "grid_cell_id", "obs_count"]:
        if required not in df.columns:
            st.error(f"Snapshot missing required column: {required}")
            st.stop()

    df["date"] = pd.to_datetime(df["date"])

    icon_col = "iconic_taxon_name"
    if icon_col not in df.columns:
        df[icon_col] = "Unknown"
    else:
        df[icon_col] = df[icon_col].fillna("Unknown")

    min_date, max_date = _parse_date_range(df)
    if pd.isna(min_date) or pd.isna(max_date):
        st.error("Snapshot has invalid date values.")
        st.stop()

    st.sidebar.header("Filters")
    kind_filter = st.sidebar.multiselect(
        "Animal kind",
        options=sorted(df[icon_col].dropna().unique().tolist()),
        default=sorted(df[icon_col].dropna().unique().tolist())[:1],
    )
    if kind_filter:
        df = df[df[icon_col].isin(kind_filter)]

    species_options = sorted(df["species_name"].dropna().unique().tolist())
    selected_species = st.sidebar.multiselect("Species", options=species_options, default=species_options[:1])
    if selected_species:
        df = df[df["species_name"].isin(selected_species)]

    grid_options = sorted(df["grid_cell_id"].dropna().unique().tolist())
    selected_grids = st.sidebar.multiselect("Grid cells", options=grid_options, default=[])
    if selected_grids:
        df = df[df["grid_cell_id"].isin(selected_grids)]

    selected_range = st.sidebar.slider(
        "Date range",
        min_value=min_date.to_pydatetime().date(),
        max_value=max_date.to_pydatetime().date(),
        value=(min_date.to_pydatetime().date(), max_date.to_pydatetime().date()),
        format="YYYY-MM-DD",
    )
    start_date = pd.to_datetime(selected_range[0])
    end_date = pd.to_datetime(selected_range[1])
    df = df[(df["date"] >= start_date) & (df["date"] <= end_date)]

    if df.empty:
        st.warning("No rows match the selected filters.")
        st.stop()

    total_obs = float(df["obs_count"].sum())
    row_count = len(df)
    col1, col2 = st.columns(2)
    col1.metric("Total observations", f"{int(total_obs):,}")
    col2.metric("Rows after filters", f"{row_count:,}")

    st.subheader("Observation trend")
    obs_series = df.groupby("date", as_index=True)["obs_count"].sum().sort_index()
    st.line_chart(obs_series)

    st.subheader("Weather context")
    weather_cols = [c for c in ["temperature_2m_mean", "temperature_anomaly", "precipitation_sum"] if c in df.columns]
    if weather_cols:
        st.line_chart(df.groupby("date", as_index=True)[weather_cols].mean().sort_index())

    st.subheader("Filtered sample")
    st.dataframe(df.sort_values(["date", "species_name"]).head(200), use_container_width=True)

    st.caption(f"Rows in snapshot: {len(df)}")


if __name__ == "__main__":
    main()
