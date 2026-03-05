from __future__ import annotations

import argparse
from pathlib import Path

from train import create_engine_from_config, load_feature_table, load_training_config


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export feature table to static dashboard snapshot.")
    parser.add_argument(
        "--output",
        default="dashboard/data/feat_species_location_day.parquet",
        help="Output path for dashboard snapshot.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    cfg = load_training_config()
    engine = create_engine_from_config(cfg)

    df = load_feature_table(engine, cfg.dataset, cfg.table)
    if df.empty:
        raise ValueError("Feature table is empty.")

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.suffix.lower() == ".csv":
        df.to_csv(output, index=False)
    else:
        df.to_parquet(output, index=False)

    print(f"Exported {len(df)} rows to {output}")


if __name__ == "__main__":
    main()
