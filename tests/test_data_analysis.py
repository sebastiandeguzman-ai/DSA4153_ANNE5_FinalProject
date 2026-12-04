from pathlib import Path
import numpy as np
import pandas as pd
import pytest

from _loader import load_functions

ns = load_functions("analysis.py")
compute_regional_longitudinal_ranks = ns["compute_regional_longitudinal_ranks"]
compute_rank_changes = ns["compute_rank_changes"]
analyze_bottom5_persistence = ns["analyze_bottom5_persistence"]
compute_descriptive_spearman = ns["compute_descriptive_spearman"]
analyze_rank_stability = ns["analyze_rank_stability"]
analyze_regional_rate_changes = ns["analyze_regional_rate_changes"]

REPO_ROOT = Path(__file__).resolve().parents[1]
INTEGRATED_XLSX = REPO_ROOT / "data" / "processed" / "FLEMMS_2008-2024_integrated.xlsx"

NAN = np.nan
YEARS = [2008, 2013, 2019, 2024]


# ----------------------------------------------------------------------------
# Fixtures loading the real integrated FLEMMS 2008-2024 dataset
# ----------------------------------------------------------------------------
@pytest.fixture(scope="module")
def integrated_data():
    """Load stacked long-format FLEMMS 2008-2024 data and crosswalk from Excel."""
    assert INTEGRATED_XLSX.exists(), f"Missing dataset: {INTEGRATED_XLSX}"

    sheets = pd.read_excel(INTEGRATED_XLSX, sheet_name=None)
    required_cols = {
        "geography_code",
        "geography_name",
        "year",
        "sex",
        "age_group",
        "area",
        "indicator",
        "rate",
    }

    long_frames = [
        df for df in sheets.values() if required_cols.issubset(df.columns)
    ]
    assert long_frames, (
        f"No sheet with expected columns {required_cols} found in {INTEGRATED_XLSX.name}. "
        f"Available sheets: {list(sheets.keys())}"
    )
    flemms = pd.concat(long_frames, ignore_index=True)

    # Extract crosswalk sheet if present in workbook, otherwise derive from dataset
    crosswalk = None
    for df in sheets.values():
        if "code" in df.columns and "geography_code" not in df.columns:
            cols = [c for c in ["code", "name", "note"] if c in df.columns]
            crosswalk = df[cols].drop_duplicates(subset=["code"]).reset_index(drop=True)
            break

    if crosswalk is None:
        regions_df = (
            flemms[["geography_code", "geography_name"]]
            .dropna(subset=["geography_code"])
            .drop_duplicates(subset=["geography_code"])
            .rename(columns={"geography_code": "code", "geography_name": "name"})
            .reset_index(drop=True)
        )
        regions_df["note"] = np.where(
            regions_df["code"] == "NIR",
            "NIR did not exist before 2024",
            None,
        )
        crosswalk = regions_df

    return flemms, crosswalk


@pytest.fixture(scope="module")
def flemms(integrated_data):
    return integrated_data[0]


@pytest.fixture(scope="module")
def crosswalk(integrated_data):
    return integrated_data[1]


@pytest.fixture(scope="module")
def longitudinal_outputs(flemms):
    return compute_regional_longitudinal_ranks(flemms)


def rank_of(rank_wide, code, year):
    return rank_wide.xs(code, level="geography_code")[year].iloc[0]


# ----------------------------------------------------------------------------
# compute_regional_longitudinal_ranks
# ----------------------------------------------------------------------------
def test_longitudinal_shapes_and_filters(flemms, longitudinal_outputs):
    q3_long, rate_wide, rank_wide, basic_wide = longitudinal_outputs

    expected_regions = sorted(
        c for c in flemms["geography_code"].dropna().unique() if c != "PH"
    )
    n_regions = len(expected_regions)

    assert len(q3_long) == n_regions * len(YEARS)
    assert list(rate_wide.columns) == YEARS
    assert rate_wide.shape == (n_regions, len(YEARS))
    assert rank_wide.shape == (n_regions, len(YEARS))
    assert basic_wide.shape == (n_regions, len(YEARS))
    assert "PH" not in q3_long["geography_code"].values
    assert set(q3_long["geography_code"].unique()) == set(expected_regions)


def test_longitudinal_rates_match_source_cells(flemms, longitudinal_outputs):
    _, rate_wide, _, basic_wide = longitudinal_outputs

    base_filter = (
        (flemms["geography_code"] != "PH")
        & (flemms["sex"] == "Both")
        & (flemms["age_group"] == "All")
        & (flemms["area"] == "All")
    )
    func_src = flemms[base_filter & (flemms["indicator"] == "FUNC_RWCC")]
    basic_src = flemms[base_filter & (flemms["indicator"] == "BASIC_RW")]

    # Spot-check NCR across all waves and NIR pre-2024 vs 2024
    for yr in YEARS:
        ncr_val = func_src.loc[
            (func_src["geography_code"] == "NCR") & (func_src["year"] == yr), "rate"
        ]
        wide_val = rate_wide.xs("NCR", level="geography_code")[yr].iloc[0]
        if ncr_val.empty or pd.isna(ncr_val.iloc[0]):
            assert pd.isna(wide_val)
        else:
            assert wide_val == pytest.approx(ncr_val.iloc[0])

        ncr_basic = basic_src.loc[
            (basic_src["geography_code"] == "NCR") & (basic_src["year"] == yr), "rate"
        ]
        wide_basic = basic_wide.xs("NCR", level="geography_code")[yr].iloc[0]
        if ncr_basic.empty or pd.isna(ncr_basic.iloc[0]):
            assert pd.isna(wide_basic)
        else:
            assert wide_basic == pytest.approx(ncr_basic.iloc[0])

    # 2013 regional FUNC_RWCC is unavailable in the real dataset
    assert rate_wide[2013].isna().all()
    if "NIR" in rate_wide.index.get_level_values("geography_code"):
        for yr in (2008, 2013, 2019):
            nir_val = func_src.loc[
                (func_src["geography_code"] == "NIR") & (func_src["year"] == yr), "rate"
            ]
            wide_nir = rate_wide.xs("NIR", level="geography_code")[yr].iloc[0]
            if nir_val.empty or pd.isna(nir_val.iloc[0]):
                assert pd.isna(wide_nir)
            else:
                assert wide_nir == pytest.approx(nir_val.iloc[0])


def test_longitudinal_ranks_match_competition_ranking(longitudinal_outputs):
    _, rate_wide, rank_wide, _ = longitudinal_outputs

    assert rank_wide[2013].isna().all()
    for yr in [2008, 2019, 2024]:
        expected_ranks = rate_wide[yr].rank(ascending=False, method="min").astype("Int64")
        pd.testing.assert_series_equal(rank_wide[yr], expected_ranks)


def test_longitudinal_comparability_tag(longitudinal_outputs):
    q3_long, *_ = longitudinal_outputs
    tags_2024 = q3_long.loc[q3_long["year"] == 2024, "comparability_tag"]
    tags_pre = q3_long.loc[q3_long["year"] != 2024, "comparability_tag"]
    assert tags_2024.str.startswith("INDICATIVE").all()
    assert tags_pre.str.startswith("Pre-2024").all()


# ----------------------------------------------------------------------------
# compute_rank_changes
# ----------------------------------------------------------------------------
def test_rank_changes_sign_convention_and_nir_note(longitudinal_outputs):
    _, _, rank_wide, _ = longitudinal_outputs
    rc = compute_rank_changes(rank_wide).set_index("geography_code")

    # change = earlier rank - later rank (positive = moved toward rank 1)
    r2008 = rank_wide.droplevel("geography_name")[2008]
    r2019 = rank_wide.droplevel("geography_name")[2019]
    r2024 = rank_wide.droplevel("geography_name")[2024]

    pd.testing.assert_series_equal(
        rc["change_2008_2019"], (r2008 - r2019).rename("change_2008_2019")
    )
    pd.testing.assert_series_equal(
        rc["change_2019_2024"], (r2019 - r2024).rename("change_2019_2024")
    )
    pd.testing.assert_series_equal(
        rc["change_2008_2024"], (r2008 - r2024).rename("change_2008_2024")
    )

    # 2013 is unavailable, so pairs touching 2013 are NA
    assert rc["change_2008_2013"].isna().all()
    assert rc["change_2013_2019"].isna().all()

    if "NIR" in rc.index:
        nir_rank_2024 = int(r2024.loc["NIR"])
        assert nir_rank_2024 >= 1
        assert rc.loc["NIR", "change_2008_2024"] == int(r2008.loc["NIR"]) - nir_rank_2024
        assert rc.loc["NIR", "nir_2024_entry_note"].startswith(
            f"New in 2024 ranking (rank #{nir_rank_2024}"
        )
        for code, rk in r2024.dropna().items():
            if code == "NIR":
                continue
            if rk > nir_rank_2024:
                assert "Affected by NIR" in rc.loc[code, "nir_2024_entry_note"]
            else:
                assert "not displaced" in rc.loc[code, "nir_2024_entry_note"]


# ----------------------------------------------------------------------------
# analyze_bottom5_persistence
# ----------------------------------------------------------------------------
def test_bottom5_wave_table(flemms):
    wave, _ = analyze_bottom5_persistence(flemms, indicator="FUNC_RWCC")

    non_nan_counts = (
        flemms[
            (flemms["geography_code"] != "PH")
            & (flemms["sex"] == "Both")
            & (flemms["age_group"] == "All")
            & (flemms["area"] == "All")
            & (flemms["indicator"] == "FUNC_RWCC")
        ]
        .groupby("year")["rate"]
        .count()
        .to_dict()
    )
    assert wave.groupby("year")["n_regions"].first().to_dict() == non_nan_counts
    assert set(wave.loc[(wave["year"] == 2013) & wave["is_bottom5"], "geography_code"]) == set()

    for yr in [2008, 2019, 2024]:
        yr_wave = wave[wave["year"] == yr]
        expected_b5 = set(yr_wave.loc[yr_wave["bottom_pos"] <= 5, "geography_code"])
        actual_b5 = set(yr_wave.loc[yr_wave["is_bottom5"], "geography_code"])
        assert actual_b5 == expected_b5
        assert len(actual_b5) >= 5


def test_bottom5_summary_counts_flags_and_order(flemms):
    wave, summary = analyze_bottom5_persistence(flemms, indicator="FUNC_RWCC")
    s = summary.set_index("geography_code")

    # Verify per-region counts and list of bottom-5 waves match the wave table
    for code, row in s.iterrows():
        sub = wave[wave["geography_code"] == code]
        avail = int(sub["rate"].notna().sum())
        b5_years = sorted(sub.loc[sub["is_bottom5"], "year"].tolist())

        assert row["available_waves"] == avail
        assert row["bottom5_waves"] == len(b5_years)
        assert row["waves_in_bottom5"] == b5_years
        assert bool(row["at_least_3_waves"]) == (len(b5_years) >= 3)
        assert bool(row["every_available_wave"]) == (avail > 0 and len(b5_years) == avail)

    # Verify sort order: bottom5_waves desc, available_waves desc, geography_code asc
    expected_order = (
        summary.sort_values(
            by=["bottom5_waves", "available_waves", "geography_code"],
            ascending=[False, False, True],
        )["geography_code"]
        .tolist()
    )
    assert summary["geography_code"].tolist() == expected_order


def test_bottom5_respects_indicator_argument(flemms):
    wave, summary = analyze_bottom5_persistence(flemms, indicator="BASIC_RW")
    assert set(wave["indicator"]) == {"BASIC_RW"}
    assert (summary["available_waves"] > 0).all()


# ----------------------------------------------------------------------------
# compute_descriptive_spearman / analyze_rank_stability
# ----------------------------------------------------------------------------
def test_spearman_edge_cases_from_real_pivot(longitudinal_outputs):
    _, _, rank_wide, _ = longitudinal_outputs
    piv_rank = rank_wide.droplevel("geography_name")

    # Pair against 2013 (all-NaN) must return n_regions_overlap == 0 and NaN rho
    out_full = compute_descriptive_spearman(piv_rank).set_index("pair")
    assert out_full.loc["2008 vs. 2013", "n_regions_overlap"] == 0
    assert np.isnan(out_full.loc["2008 vs. 2013", "spearman_rho"])
    assert out_full.loc["2008 vs. 2013", "note"].startswith("n = 0")
    assert out_full.loc["2013 vs. 2019", "n_regions_overlap"] == 0

    # Restricting to 2 regions leaves fewer than 3 overlapping regions -> NaN rho
    out_two = compute_descriptive_spearman(piv_rank.iloc[:2]).set_index("pair")
    assert out_two.loc["2019 vs. 2024", "n_regions_overlap"] == 2
    assert np.isnan(out_two.loc["2019 vs. 2024", "spearman_rho"])


def test_rank_stability_on_real_data(flemms, longitudinal_outputs):
    _, _, rank_wide, _ = longitudinal_outputs
    corr, rank_summary = analyze_rank_stability(flemms, indicator="FUNC_RWCC")
    corr_idx = corr.set_index("pair")

    piv_rank = rank_wide.droplevel("geography_name")
    overlap_08_24 = piv_rank[[2008, 2024]].dropna()
    assert corr_idx.loc["2008 vs. 2024", "n_regions_overlap"] == len(overlap_08_24)
    assert -1.0 <= corr_idx.loc["2008 vs. 2024", "spearman_rho"] <= 1.0
    assert corr_idx.loc["2008 vs. 2013", "n_regions_overlap"] == 0

    rs = rank_summary.set_index("geography_code")
    for code, row in rs.iterrows():
        vals = piv_rank.loc[code].dropna()
        assert row["waves_ranked"] == len(vals)
        assert row["best_rank"] == vals.min()
        assert row["worst_rank"] == vals.max()
        assert row["rank_range"] == vals.max() - vals.min()

    # Widest rank_range sorts first
    assert rank_summary["rank_range"].is_monotonic_decreasing


# ----------------------------------------------------------------------------
# analyze_regional_rate_changes
# ----------------------------------------------------------------------------
def test_rate_changes_values_per_year_and_boundary_notes(flemms, crosswalk, longitudinal_outputs):
    _, rate_wide, _, _ = longitudinal_outputs
    out = analyze_regional_rate_changes(flemms, crosswalk, indicator="FUNC_RWCC")
    out_idx = out.set_index("geography_code")

    r_wide = rate_wide.droplevel("geography_name")
    pd.testing.assert_series_equal(
        out_idx["chg_pp_2008_2019"],
        (r_wide[2019] - r_wide[2008]).reindex(out_idx.index).rename("chg_pp_2008_2019"),
    )
    pd.testing.assert_series_equal(
        out_idx["chg_pp_2019_2024"],
        (r_wide[2024] - r_wide[2019]).reindex(out_idx.index).rename("chg_pp_2019_2024"),
    )
    pd.testing.assert_series_equal(
        out_idx["chg_pp_2008_2024"],
        (r_wide[2024] - r_wide[2008]).reindex(out_idx.index).rename("chg_pp_2008_2024"),
    )
    np.testing.assert_allclose(
        out_idx["pp_per_yr_2008_2019"],
        out_idx["chg_pp_2008_2019"] / 11.0,
        equal_nan=True,
    )
    np.testing.assert_allclose(
        out_idx["pp_per_yr_2008_2024"],
        out_idx["chg_pp_2008_2024"] / 16.0,
        equal_nan=True,
    )

    # Anything touching the missing 2013 wave is NaN
    assert out_idx["chg_pp_2008_2013"].isna().all()
    assert out_idx["chg_pp_2013_2019"].isna().all()

    if "NIR" in out_idx.index:
        assert out_idx.loc["NIR", "chg_pp_2019_2024"] == pytest.approx(
            r_wide.loc["NIR", 2024] - r_wide.loc["NIR", 2019]
        )
        assert out_idx.loc["NIR", "boundary_note"].startswith("Boundary shift in 2024")
    if "NCR" in out_idx.index:
        assert out_idx.loc["NCR", "boundary_note"] == "Consistent regional boundary"

    assert out["reset_flag_2019_2024"].str.startswith("INDICATIVE").all()