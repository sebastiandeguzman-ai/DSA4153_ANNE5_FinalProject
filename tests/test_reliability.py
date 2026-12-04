import logging
import numpy as np
import pandas as pd
import pytest
import reliability

from reliability import DataIntegrityError, rank_regional_slice

logger = logging.getLogger("flemms_validation")


def _make_slice_df(records: list[tuple[str, int, str, float]]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "geography_code": geo,
                "area": "All",
                "age_group": "All",
                "sex": "Both",
                "indicator": ind,
                "year": yr,
                "rate": rate,
            }
            for geo, yr, ind, rate in records
        ]
    )


def test_normal_18_region_slice() -> None:
    codes_18 = [
        "NCR", "CAR", "R01", "R02", "R03", "R04A", "R04B", "R05", "R06",
        "R07", "R08", "R09", "R10", "R11", "R12", "R13", "ARMM", "NIR",
    ]
    df = _make_slice_df([(c, 2024, "FUNC_RWCC", 80.0 - i) for i, c in enumerate(codes_18)])
    ranked = rank_regional_slice(df)

    assert len(ranked) == 18, f"Expected 18 regions, got {len(ranked)}"
    assert ranked["rank"].tolist() == list(range(1, 19))
    assert ranked["rate"].notna().all()
    logger.info("[PASS] test_normal_18_region_slice")


def test_edge_ties_competition_ranking() -> None:
    df = _make_slice_df([
        ("NCR", 2024, "FUNC_RWCC", 82.0),
        ("CAR", 2024, "FUNC_RWCC", 75.5),
        ("R03", 2024, "FUNC_RWCC", 75.5),
        ("R08", 2024, "FUNC_RWCC", 61.0),
    ])
    ranked = rank_regional_slice(df)

    assert ranked["rank"].tolist() == [1, 2, 2, 4], f"Unexpected tie ranks: {ranked['rank'].tolist()}"
    logger.info("[PASS] test_edge_ties_competition_ranking")


def test_edge_r08_nan_handling() -> None:
    df = _make_slice_df([
        ("NCR", 2013, "BASIC_RW", 95.2),
        ("R01", 2013, "BASIC_RW", 93.1),
        ("R08", 2013, "BASIC_RW", np.nan),
        ("ARMM", 2013, "BASIC_RW", 72.4),
    ])
    ranked = rank_regional_slice(df)

    assert len(ranked) == 4
    r08_row = ranked.loc[ranked["geography_code"] == "R08"].iloc[0]
    assert pd.isna(r08_row["rate"]) and pd.isna(r08_row["rank"])
    valid_ranks = ranked.loc[ranked["geography_code"] != "R08", "rank"].tolist()
    assert valid_ranks == [1, 2, 3]
    logger.info("[PASS] test_edge_r08_nan_handling")

def test_edge_single_year_slice() -> None:
    df = _make_slice_df([
        ("PH", 2024, "FUNC_RWCC", 70.8),
        ("NCR", 2024, "FUNC_RWCC", 78.4),
        ("R09", 2024, "FUNC_RWCC", 59.3),
    ])
    ranked = rank_regional_slice(df)

    assert len(ranked) == 2
    assert ranked["year"].unique().tolist() == [2024]
    assert ranked["rank"].tolist() == [1, 2]
    logger.info("[PASS] test_edge_single_year_slice")


def test_invalid_out_of_range_rates() -> None:
    for bad_rate in (-0.5, 100.01):
        df_bad = _make_slice_df([
            ("NCR", 2024, "FUNC_RWCC", 78.4),
            ("R08", 2024, "FUNC_RWCC", bad_rate),
        ])
        with pytest.raises(DataIntegrityError):
            rank_regional_slice(df_bad)
    logger.info("[PASS] test_invalid_out_of_range_rates")


def test_invalid_duplicate_keys() -> None:
    df_dup = _make_slice_df([
        ("NCR", 2024, "FUNC_RWCC", 78.4),
        ("NCR", 2024, "FUNC_RWCC", 79.1),
        ("R08", 2024, "FUNC_RWCC", 64.2),
    ])
    with pytest.raises(DataIntegrityError):
        rank_regional_slice(df_dup)
    logger.info("[PASS] test_invalid_duplicate_keys")


def test_invalid_multi_year_slice() -> None:
    df_multi = _make_slice_df([
        ("NCR", 2008, "FUNC_RWCC", 85.0),
        ("NCR", 2024, "FUNC_RWCC", 80.0),
        ("R09", 2024, "FUNC_RWCC", 59.0),
    ])
    with pytest.raises(DataIntegrityError):
        rank_regional_slice(df_multi)
    logger.info("[PASS] test_invalid_multi_year_slice")

    