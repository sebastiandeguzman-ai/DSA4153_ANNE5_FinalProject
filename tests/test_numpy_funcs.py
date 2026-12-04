from pathlib import Path
import numpy as np
import pandas as pd
import pytest

from _loader import load_functions

ns = load_functions("numpy_metrics.py")
build_func_rwcc_3d_array = ns["build_func_rwcc_3d_array"]
compute_numpy_vectorized_metrics = ns["compute_numpy_vectorized_metrics"]
verify_numpy_against_pandas = ns["verify_numpy_against_pandas"]

REPO_ROOT = Path(__file__).resolve().parents[1]
INTEGRATED_XLSX = REPO_ROOT / "data" / "processed" / "FLEMMS_2008-2024_integrated.xlsx"

NAN = np.nan
SEXES = ["Both", "Male", "Female"]
YEARS = [2008, 2013, 2019, 2024]


# ----------------------------------------------------------------------------
# Fixtures loading the real integrated FLEMMS 2008–2024 dataset
# ----------------------------------------------------------------------------
@pytest.fixture(scope="module")
def integrated_flemms():
    """Load stacked long-format FLEMMS 2008-2024 data and region crosswalk."""
    assert INTEGRATED_XLSX.exists(), f"Missing dataset: {INTEGRATED_XLSX}"

    sheets = pd.read_excel(INTEGRATED_XLSX, sheet_name=None)

    # Identify the stacked long data sheet (or combine indicator sheets if separated)
    required_cols = {"indicator", "age_group", "area", "geography_code", "year", "sex", "rate"}
    long_frames = [
        df for df in sheets.values()
        if required_cols.issubset(df.columns)
    ]
    assert long_frames, (
        f"No sheet with expected columns {required_cols} found in {INTEGRATED_XLSX.name}. "
        f"Available sheets: {list(sheets.keys())}"
    )
    flemms = pd.concat(long_frames, ignore_index=True)

    # Extract crosswalk from dedicated sheet if present, otherwise derive from geography_code
    crosswalk = None
    for name, df in sheets.items():
        if "code" in df.columns and "geography_code" not in df.columns:
            crosswalk = df[["code"]].drop_duplicates().reset_index(drop=True)
            break

    if crosswalk is None:
        # Preserve canonical region ordering from the dataset (with PH at the top if present)
        codes = list(dict.fromkeys(flemms["geography_code"].dropna().tolist()))
        if "PH" in codes:
            codes = ["PH"] + [c for c in codes if c != "PH"]
        crosswalk = pd.DataFrame({"code": codes})

    return flemms, crosswalk


@pytest.fixture(scope="module")
def real_pipeline_outputs(integrated_flemms):
    """Run the full 3D array build and vectorized metrics on the real dataset."""
    flemms, crosswalk = integrated_flemms
    arr, regions, years, sexes = build_func_rwcc_3d_array(flemms, crosswalk)
    ranks, diff, gap = compute_numpy_vectorized_metrics(arr, regions, years)
    return flemms, crosswalk, arr, regions, years, sexes, ranks, diff, gap


# ----------------------------------------------------------------------------
# build_func_rwcc_3d_array (tested on real FLEMMS 2008-2024 data)
# ----------------------------------------------------------------------------
def test_build_shape_axes_and_real_values(real_pipeline_outputs):
    flemms, crosswalk, arr, regions, years, sexes, _, _, _ = real_pipeline_outputs
    expected_regions = [c for c in crosswalk["code"].tolist() if c != "PH"]

    assert arr.shape == (len(expected_regions), len(YEARS), 3)
    assert arr.dtype == np.float64
    assert regions == expected_regions
    assert "PH" not in regions
    assert years == YEARS
    assert sexes == SEXES

    # Verify specific cells match the exact filtered rows in the Excel dataset
    sub = flemms[
        (flemms["indicator"] == "FUNC_RWCC")
        & (flemms["age_group"] == "All")
        & (flemms["area"] == "All")
    ]
    for reg_idx in [0, len(regions) // 2, -1]:
        reg = regions[reg_idx]
        for yr_idx, yr in enumerate(years):
            for sx_idx, sx in enumerate(sexes):
                match = sub[
                    (sub["geography_code"] == reg)
                    & (sub["year"] == yr)
                    & (sub["sex"] == sx)
                ]
                if match.empty or pd.isna(match["rate"].iloc[0]):
                    assert np.isnan(arr[reg_idx, yr_idx, sx_idx])
                else:
                    assert arr[reg_idx, yr_idx, sx_idx] == pytest.approx(match["rate"].iloc[0])


def test_build_missing_rows_become_nan(integrated_flemms):
    flemms, crosswalk = integrated_flemms
    # Drop a real region-year slice from a copy of the dataset
    flemms_dropped = flemms[
        ~((flemms["geography_code"] == "NCR") & (flemms["year"] == 2008))
    ].copy()

    arr, regions, years, _ = build_func_rwcc_3d_array(flemms_dropped, crosswalk)
    ncr_idx = regions.index("NCR")
    yr_idx = years.index(2008)
    assert np.isnan(arr[ncr_idx, yr_idx, :]).all()


def test_build_rejects_duplicate_keys(integrated_flemms):
    flemms, crosswalk = integrated_flemms
    dup = flemms[
        (flemms["geography_code"] == "NCR")
        & (flemms["year"] == 2008)
        & (flemms["sex"] == "Both")
        & (flemms["age_group"] == "All")
        & (flemms["area"] == "All")
        & (flemms["indicator"] == "FUNC_RWCC")
    ]
    assert not dup.empty, "Expected NCR 2008 Both FUNC_RWCC row in integrated dataset"
    flemms_dup = pd.concat([flemms, dup], ignore_index=True)

    with pytest.raises(AssertionError, match="Duplicate"):
        build_func_rwcc_3d_array(flemms_dup, crosswalk)


def test_build_rejects_wrong_region_count(integrated_flemms):
    flemms, crosswalk = integrated_flemms
    subset_codes = ["PH"] + [c for c in crosswalk["code"] if c != "PH"][:5]
    small_crosswalk = pd.DataFrame({"code": subset_codes})
    flemms_sub = flemms[flemms["geography_code"].isin(subset_codes)].copy()

    with pytest.raises(AssertionError, match="Expected shape"):
        build_func_rwcc_3d_array(flemms_sub, small_crosswalk)


# ----------------------------------------------------------------------------
# compute_numpy_vectorized_metrics (tested on real FLEMMS 2008-2024 array)
# ----------------------------------------------------------------------------
def test_real_metrics_shapes_and_invariants(real_pipeline_outputs):
    _, _, arr, regions, years, sexes, ranks, diff, gap = real_pipeline_outputs
    n_reg, n_yr, n_sex = arr.shape

    assert ranks.shape == (n_reg, n_yr, n_sex)
    assert diff.shape == (n_reg, n_yr - 1, n_sex)
    assert gap.shape == (n_reg, n_yr, 1)

    # Check sex_gap equals Male (index 1) - Female (index 2) across the real dataset
    male_idx = sexes.index("Male")
    female_idx = sexes.index("Female")
    np.testing.assert_allclose(
        gap[:, :, 0],
        arr[:, :, male_idx] - arr[:, :, female_idx],
        equal_nan=True,
    )

    # Check inter-wave diff equals arr[:, t+1, :] - arr[:, t, :]
    np.testing.assert_allclose(
        diff,
        arr[:, 1:, :] - arr[:, :-1, :],
        equal_nan=True,
    )

    # R08 in 2013 must be masked to NaN in ranks
    if "R08" in regions and 2013 in years:
        assert np.isnan(ranks[regions.index("R08"), years.index(2013), :]).all()


def test_tied_ranks_use_competition_ranking(real_pipeline_outputs):
    _, _, arr, regions, years, _, _, _, _ = real_pipeline_outputs
    # Take real 2008 & 2013 slice for 4 regions and force an exact tie on real values
    sub_regions = ["R01", "R02", "R08", "R09"]
    reg_indices = [regions.index(r) for r in sub_regions]
    yr_indices = [years.index(2008), years.index(2013)]

    sub_arr = arr[np.ix_(reg_indices, yr_indices, [0, 1, 2])].copy()
    # Set R01 and R02 in 2008 to the exact same highest real rate
    top_val = np.nanmax(sub_arr[:, 0, 0]) + 1.0
    sub_arr[0, 0, :] = top_val
    sub_arr[1, 0, :] = top_val

    ranks, _, _ = compute_numpy_vectorized_metrics(sub_arr, sub_regions, [2008, 2013])
    # Competition ranking: 1, 1, then skips 2 -> 3, 4
    np.testing.assert_array_equal(ranks[:, 0, 0], [1, 1, 3, 4])


def test_all_nan_year_and_entirely_nan_array(real_pipeline_outputs):
    _, _, arr, regions, years, _, _, _, _ = real_pipeline_outputs
    sub_regions = ["R01", "R08", "R09"]
    reg_indices = [regions.index(r) for r in sub_regions]
    yr_indices = [years.index(2008), years.index(2013)]

    # Single all-NaN year slice
    arr_nan_yr = arr[np.ix_(reg_indices, yr_indices, [0, 1, 2])].copy()
    arr_nan_yr[:, 1, :] = NAN
    ranks, diff, gap = compute_numpy_vectorized_metrics(arr_nan_yr, sub_regions, [2008, 2013])

    assert np.isnan(ranks[:, 1, :]).all()
    assert not np.isnan(ranks[:, 0, :]).any()
    assert np.isnan(diff).all()
    assert np.isnan(gap[:, 1, :]).all()

    # Entirely NaN array
    arr_all_nan = np.full_like(arr_nan_yr, NAN)
    r_all, d_all, g_all = compute_numpy_vectorized_metrics(arr_all_nan, sub_regions, [2008, 2013])
    assert np.isnan(r_all).all() and np.isnan(d_all).all() and np.isnan(g_all).all()


def test_single_year_has_no_interwave_diffs(real_pipeline_outputs):
    _, _, arr, regions, years, _, _, _, _ = real_pipeline_outputs
    sub_regions = ["R01", "R08", "R09"]
    reg_indices = [regions.index(r) for r in sub_regions]
    yr_2013 = years.index(2013)

    single_yr_arr = arr[np.ix_(reg_indices, [yr_2013], [0, 1, 2])].copy()
    ranks, diff, gap = compute_numpy_vectorized_metrics(single_yr_arr, sub_regions, [2013])

    assert diff.shape == (3, 0, 3)
    assert gap.shape == (3, 1, 1)
    assert np.isnan(ranks[1, 0, :]).all()


def test_requires_r08_and_2013_by_name(real_pipeline_outputs):
    _, _, arr, regions, years, _, _, _, _ = real_pipeline_outputs
    sub_arr = arr[:3, :2, :].copy()

    with pytest.raises(ValueError):
        compute_numpy_vectorized_metrics(sub_arr, ["R01", "R02", "R09"], [2008, 2013])
    with pytest.raises(ValueError):
        compute_numpy_vectorized_metrics(sub_arr, ["R01", "R08", "R09"], [2008, 2019])


# ----------------------------------------------------------------------------
# verify_numpy_against_pandas (end-to-end on real FLEMMS 2008-2024 dataset)
# ----------------------------------------------------------------------------
def test_numpy_matches_pandas_on_real_data(real_pipeline_outputs):
    flemms, _, _, regions, years, sexes, ranks, diff, gap = real_pipeline_outputs
    verify_numpy_against_pandas(flemms, regions, years, sexes, ranks, diff, gap)


def test_verify_detects_corrupted_array_on_real_data(real_pipeline_outputs):
    flemms, _, _, regions, years, sexes, ranks, diff, gap = real_pipeline_outputs

    bad_ranks = ranks.copy()
    bad_ranks[0, 0, 0] += 1
    with pytest.raises(AssertionError, match="ranks"):
        verify_numpy_against_pandas(flemms, regions, years, sexes, bad_ranks, diff, gap)

    bad_gap = gap.copy()
    bad_gap[0, 0, 0] += 1
    with pytest.raises(AssertionError, match="sex_gap"):
        verify_numpy_against_pandas(flemms, regions, years, sexes, ranks, diff, bad_gap)