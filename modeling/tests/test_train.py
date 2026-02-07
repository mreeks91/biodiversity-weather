import pandas as pd

from train import get_feature_columns, time_based_split


def test_get_feature_columns_collects_lags_and_controls():
    df = pd.DataFrame(
        {
            "temp_anom_lag_0": [0.1],
            "temp_anom_lag_1": [0.2],
            "precip_lag_0": [1.0],
            "doy_sin": [0.0],
            "month": [1],
            "other": [42],
        }
    )
    cols = get_feature_columns(df)
    assert "temp_anom_lag_0" in cols
    assert "precip_lag_0" in cols
    assert "doy_sin" in cols
    assert "other" not in cols


def test_time_based_split_is_chronological():
    df = pd.DataFrame(
        {
            "date": pd.to_datetime(["2026-01-01", "2026-01-02", "2026-01-03", "2026-01-04"]),
            "obs_count": [1, 2, 3, 4],
        }
    )
    train_df, test_df = time_based_split(df, train_fraction=0.75)
    assert train_df["date"].max() < test_df["date"].min()

