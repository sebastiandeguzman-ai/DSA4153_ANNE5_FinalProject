from __future__ import annotations

import logging

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

from src import viz

REGIONS_18 = [
    "CAR", "NCR", "R04A", "R03", "R04B", "R06", "R10", "R02", "R07",
    "R05", "R11", "R12", "NIR", "ARMM", "R01", "R13", "R08", "R09",
]


@pytest.fixture(autouse=True)
def _close_figs():
    yield
    plt.close("all")


def make_q1_df(n: int = 18) -> pd.DataFrame:
    codes = REGIONS_18[:n]
    return pd.DataFrame({
        "geography_code": codes,
        "rank": list(range(1, n + 1)),
        "FUNC_RWCC": [82.0 - i for i in range(n)],
        "BASIC_RW": [95.0] * n,
    })


def make_q2_nat_df() -> pd.DataFrame:
    rows = []
    for ind, base in (("FUNC_RWCC", 70.0), ("BASIC_RW_10_64", 95.0)):
        for i, age in enumerate(["10-14", "15-19", "20-24"]):
            rows.append({"indicator": ind, "age_group": age, "Male": base - i, "Female": base + 2 - i})
    return pd.DataFrame(rows)


def make_q2_gap_df() -> pd.DataFrame:
    rows = [{"geography_code": "PH", "gap_2024": -6.5}]
    for i, c in enumerate(REGIONS_18):
        rows.append({"geography_code": c, "gap_2024": -10.0 + i * 0.4})
    return pd.DataFrame(rows)


def make_q3_df(r08_2013_nan: bool = True, nir_2024_only: bool = False) -> pd.DataFrame:
    rows = []
    for i, c in enumerate(REGIONS_18):
        r08 = 80.0 - i
        r13 = np.nan if (r08_2013_nan and c == "R08") else 81.0 - i
        r19 = 82.0 - i
        r24 = 79.0 - i
        if nir_2024_only and c == "NIR":
            r08, r13, r19 = np.nan, np.nan, np.nan
        rows.append({
            "geography_code": c,
            "rate_2008": r08, "rate_2013": r13, "rate_2019": r19, "rate_2024": r24,
            "rank_2008": np.nan if np.isnan(r08) else i + 1,
            "rank_2013": np.nan if np.isnan(r13) else i + 1,
            "rank_2019": np.nan if np.isnan(r19) else i + 1,
            "rank_2024": i + 1,
        })
    return pd.DataFrame(rows)


def make_nat_df() -> pd.DataFrame:
    rows = []
    for ind, rates in (("FUNC_RWCC", [70.0, 74.0, 79.0, 70.8]), ("BASIC_RW", [93.5, 96.5, 93.8, 95.1])):
        for y, r, ab in zip([2008, 2013, 2019, 2024], rates, ["6+", "10+", "5+", "5+"]):
            rows.append({"indicator": ind, "year": y, "rate": r, "age_base": ab})
    return pd.DataFrame(rows)


PLOT_CASES = [
    ("plot_region_ranking_2024", viz.plot_region_ranking_2024, make_q1_df, "FUNC_RWCC", "FUNC_RWCC"),
    ("plot_age_sex_2024", viz.plot_age_sex_2024, make_q2_nat_df, "Male", "Male"),
    ("plot_regional_sex_gap_2024", viz.plot_regional_sex_gap_2024, make_q2_gap_df, "gap_2024", "gap_2024"),
    ("plot_bump_chart", viz.plot_bump_chart, make_q3_df, "rank_2024", "rate_2024"),
    ("plot_heatmap", viz.plot_heatmap, make_q3_df, "rate_2024", "rate_2024"),
    ("plot_national_trend", viz.plot_national_trend, make_nat_df, "rate", "rate"),
    ("plot_small_multiples", viz.plot_small_multiples, make_q3_df, "rate_2024", "rate_2024"),
]


@pytest.mark.parametrize("name,fn,builder,drop_col,rate_col", PLOT_CASES)
def test_plot_valid_creates_png(name, fn, builder, drop_col, rate_col, tmp_path):
    out = tmp_path / f"{name}.png"
    fn(builder(), out_path=out)
    assert out.exists() and out.stat().st_size > 0


@pytest.mark.parametrize("name,fn,builder,drop_col,rate_col", PLOT_CASES)
def test_plot_empty_df_raises_and_logs(name, fn, builder, drop_col, rate_col, caplog):
    with caplog.at_level(logging.ERROR):
        with pytest.raises(ValueError, match="empty or None"):
            fn(pd.DataFrame())
    assert any("empty or None" in rec.message for rec in caplog.records)


@pytest.mark.parametrize("name,fn,builder,drop_col,rate_col", PLOT_CASES)
def test_plot_missing_column_raises_and_logs(name, fn, builder, drop_col, rate_col, caplog):
    bad = builder().drop(columns=[drop_col])
    with caplog.at_level(logging.ERROR):
        with pytest.raises(ValueError, match="missing required columns"):
            fn(bad)
    assert any("missing required columns" in rec.message for rec in caplog.records)


@pytest.mark.parametrize("name,fn,builder,drop_col,rate_col", PLOT_CASES)
def test_plot_rate_above_100_raises_and_logs(name, fn, builder, drop_col, rate_col, caplog):
    bad = builder()
    bad.loc[0, rate_col] = 105.0
    with caplog.at_level(logging.ERROR):
        with pytest.raises(ValueError, match="values outside"):
            fn(bad)
    assert any("values outside" in rec.message for rec in caplog.records)


def test_edge_boundary_rates_zero_and_hundred(tmp_path):
    df = pd.DataFrame({
        "geography_code": ["CAR", "R09"],
        "rank": [1, 2],
        "FUNC_RWCC": [100.0, 0.0],
    })
    out = tmp_path / "bounds.png"
    viz.plot_region_ranking_2024(df, out_path=out)
    assert out.exists()


def test_edge_single_row_slice(tmp_path):
    df = make_q1_df(n=1)
    out = tmp_path / "single.png"
    viz.plot_region_ranking_2024(df, out_path=out)
    assert out.exists()


def test_edge_r08_missing_2013_and_nir_2024_only(tmp_path):
    df = make_q3_df(r08_2013_nan=True, nir_2024_only=True)
    for fn, fname in [
        (viz.plot_bump_chart, "bump.png"),
        (viz.plot_heatmap, "heat.png"),
        (viz.plot_small_multiples, "sm.png"),
    ]:
        out = tmp_path / fname
        fn(df, out_path=out)
        assert out.exists()


def test_invalid_wrong_dtype_raises_and_logs(caplog):
    bad = make_q1_df(n=3)
    bad["FUNC_RWCC"] = ["bad", "80.0", "70.0"]
    with caplog.at_level(logging.ERROR):
        with pytest.raises(ValueError, match="non-numeric"):
            viz.plot_region_ranking_2024(bad)
    assert any("non-numeric" in rec.message for rec in caplog.records)


def test_invalid_missing_file_raises_and_logs(tmp_path, caplog):
    with caplog.at_level(logging.ERROR):
        with pytest.raises(FileNotFoundError, match="Missing analysis table"):
            viz.main(tables=tmp_path, figures=tmp_path / "figs")
    assert any("Missing analysis table" in rec.message for rec in caplog.records)

def test_edge_tied_ranks_and_rates(tmp_path):
    """Edge case: tied regional rates and competition ranks render cleanly."""
    df = pd.DataFrame({
        "geography_code": ["CAR", "NCR", "R09"],
        "rank": [1, 1, 3],
        "FUNC_RWCC": [80.0, 80.0, 60.0],
    })
    out = tmp_path / "ties.png"
    viz.plot_region_ranking_2024(df, out_path=out)
    assert out.exists()


def test_invalid_duplicate_keys_raises_and_logs(caplog):
    """Invalid case: duplicate geography_code keys raise ValueError and log."""
    bad = pd.DataFrame({
        "geography_code": ["CAR", "CAR"],
        "rank": [1, 2],
        "FUNC_RWCC": [81.2, 80.0],
    })
    with caplog.at_level(logging.ERROR):
        with pytest.raises(ValueError, match="duplicate keys"):
            viz.plot_region_ranking_2024(bad)
    assert any("duplicate keys" in rec.message for rec in caplog.records)