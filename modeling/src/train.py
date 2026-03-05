from __future__ import annotations

import argparse
import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote_plus

import numpy as np
import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sklearn.impute import SimpleImputer
from sklearn.linear_model import PoissonRegressor
from sklearn.metrics import mean_absolute_error, mean_poisson_deviance, mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


@dataclass(frozen=True)
class TrainingConfig:
    redshift_host: str
    redshift_port: int
    redshift_database: str
    redshift_user: str
    redshift_password: str
    dataset: str
    table: str
    target_col: str
    reports_dir: Path
    train_fraction: float


def _required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise ValueError(f"{name} is required.")
    return value


def load_training_config() -> TrainingConfig:
    return TrainingConfig(
        redshift_host=_required_env("REDSHIFT_HOST"),
        redshift_port=int(os.getenv("REDSHIFT_PORT", "5439")),
        redshift_database=_required_env("REDSHIFT_DATABASE"),
        redshift_user=_required_env("REDSHIFT_USER"),
        redshift_password=_required_env("REDSHIFT_PASSWORD"),
        dataset=os.getenv("BQ_ANALYTICS_DATASET", "biodiv_weather_analytics"),
        table=os.getenv("FEATURE_TABLE", "feat_species_location_day"),
        target_col=os.getenv("MODEL_TARGET_COL", "obs_count"),
        reports_dir=Path(os.getenv("MODEL_REPORT_DIR", "modeling/reports")),
        train_fraction=float(os.getenv("MODEL_TRAIN_FRACTION", "0.8")),
    )


def _quote_ident(name: str) -> str:
    return f'"{name}"'


def _feature_table_ref(dataset: str, table: str) -> str:
    return f"{_quote_ident(dataset)}.{_quote_ident(table)}"


def create_engine_from_config(cfg: TrainingConfig) -> Engine:
    user = quote_plus(cfg.redshift_user)
    password = quote_plus(cfg.redshift_password)
    uri = (
        "postgresql+psycopg2://"
        f"{user}:{password}@{cfg.redshift_host}:{cfg.redshift_port}/{cfg.redshift_database}"
    )
    return create_engine(uri, pool_pre_ping=True)


def load_feature_table(client: Engine, dataset: str, table: str) -> pd.DataFrame:
    sql = f"""
    select *
    from {_feature_table_ref(dataset, table)}
    order by date
    """
    return pd.read_sql_query(sql, con=client)


def get_feature_columns(df: pd.DataFrame) -> list[str]:
    def _lag_sort_key(name: str) -> int:
        return int(name.split("_")[-1])

    lag_cols = sorted([col for col in df.columns if col.startswith("temp_anom_lag_")], key=_lag_sort_key)
    lag_cols += sorted([col for col in df.columns if col.startswith("precip_lag_")], key=_lag_sort_key)
    controls = [col for col in ["doy_sin", "doy_cos", "month", "day_of_week"] if col in df.columns]
    return lag_cols + controls


def time_based_split(df: pd.DataFrame, train_fraction: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    if "date" not in df.columns:
        raise ValueError("Feature table must include a date column.")
    if not 0.5 <= train_fraction < 1.0:
        raise ValueError("train_fraction must be in [0.5, 1.0).")

    ordered = df.copy()
    ordered["date"] = pd.to_datetime(ordered["date"])
    ordered = ordered.sort_values("date")
    unique_dates = ordered["date"].dropna().drop_duplicates().sort_values().tolist()
    if len(unique_dates) <= 1:
        raise ValueError("Not enough date history for train/test split. Increase date window.")

    split_index = max(1, int(len(unique_dates) * train_fraction))
    cutoff_date = unique_dates[split_index - 1]
    train_df = ordered[ordered["date"] <= cutoff_date].copy()
    test_df = ordered[ordered["date"] > cutoff_date].copy()

    if len(test_df) == 0:
        raise ValueError("Test split is empty. Increase the date window.")

    return train_df, test_df


def fit_baseline_model(train_df: pd.DataFrame, feature_cols: list[str], target_col: str) -> Pipeline:
    X_train = train_df[feature_cols]
    y_train = train_df[target_col]
    y_train = np.clip(y_train, a_min=0, a_max=None)

    model = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("regressor", PoissonRegressor(alpha=0.1, max_iter=500)),
        ]
    )
    model.fit(X_train, y_train)
    return model


def evaluate_model(
    model: Pipeline,
    test_df: pd.DataFrame,
    feature_cols: list[str],
    target_col: str,
) -> dict[str, float]:
    X_test = test_df[feature_cols]
    y_true = np.clip(test_df[target_col].to_numpy(), a_min=0, a_max=None)
    y_pred = np.clip(model.predict(X_test), a_min=1e-9, a_max=None)

    return {
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "poisson_deviance": float(mean_poisson_deviance(y_true, y_pred)),
    }


def write_report(
    cfg: TrainingConfig,
    metrics: dict[str, float],
    train_rows: int,
    test_rows: int,
    feature_cols: list[str],
) -> tuple[Path, Path]:
    cfg.reports_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(tz=timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    json_path = cfg.reports_dir / f"baseline_metrics_{stamp}.json"
    md_path = cfg.reports_dir / f"baseline_report_{stamp}.md"

    with json_path.open("w", encoding="utf-8") as f:
        json.dump(
            {
                "redshift_database": cfg.redshift_database,
                "dataset": cfg.dataset,
                "table": cfg.table,
                "target_col": cfg.target_col,
                "train_rows": train_rows,
                "test_rows": test_rows,
                "feature_count": len(feature_cols),
                "metrics": metrics,
                "generated_at_utc": stamp,
            },
            f,
            indent=2,
        )

    lines = [
        "# Baseline Model Report",
        "",
        f"- Feature table: `{cfg.redshift_database}.{cfg.dataset}.{cfg.table}`",
        f"- Target: `{cfg.target_col}`",
        f"- Train rows: `{train_rows}`",
        f"- Test rows: `{test_rows}`",
        f"- Feature count: `{len(feature_cols)}`",
        "",
        "## Metrics",
        "",
    ]
    for key, value in metrics.items():
        lines.append(f"- {key}: `{value:.6f}`")
    lines.append("")
    lines.append("## Features")
    lines.append("")
    lines.extend([f"- `{col}`" for col in feature_cols])
    lines.append("")

    with md_path.open("w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    return json_path, md_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train a baseline biodiversity-weather model.")
    parser.add_argument("--dataset", help="Override analytics dataset.")
    parser.add_argument("--table", help="Override feature table.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    cfg = load_training_config()
    if args.dataset:
        cfg = TrainingConfig(**{**cfg.__dict__, "dataset": args.dataset})
    if args.table:
        cfg = TrainingConfig(**{**cfg.__dict__, "table": args.table})

    engine = create_engine_from_config(cfg)
    df = load_feature_table(engine, cfg.dataset, cfg.table)
    if df.empty:
        raise ValueError("Feature table is empty.")

    feature_cols = get_feature_columns(df)
    if not feature_cols:
        raise ValueError("No feature columns found.")

    train_df, test_df = time_based_split(df, train_fraction=cfg.train_fraction)
    model = fit_baseline_model(train_df, feature_cols=feature_cols, target_col=cfg.target_col)
    metrics = evaluate_model(model, test_df, feature_cols=feature_cols, target_col=cfg.target_col)
    json_path, md_path = write_report(
        cfg=cfg,
        metrics=metrics,
        train_rows=len(train_df),
        test_rows=len(test_df),
        feature_cols=feature_cols,
    )

    print(f"Wrote metrics: {json_path}")
    print(f"Wrote report: {md_path}")


if __name__ == "__main__":
    main()
