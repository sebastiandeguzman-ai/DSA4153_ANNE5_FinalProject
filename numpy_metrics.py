import numpy as np
import pandas as pd


# ------------------------------------------------------------------------------
# Numpy
# 3D Region × Year × Sex Array Construction (FUNC_RWCC)
def build_func_rwcc_3d_array(
    flemms: pd.DataFrame, crosswalk: pd.DataFrame
) -> tuple[np.ndarray, list[str], list[int], list[str]]:
    regions = crosswalk.loc[crosswalk["code"] != "PH", "code"].tolist()
    years = [2008, 2013, 2019, 2024]
    sexes = ["Both", "Male", "Female"]

    sub = flemms[
        (flemms["indicator"] == "FUNC_RWCC")
        & (flemms["age_group"] == "All")
        & (flemms["area"] == "All")
        & (flemms["geography_code"] != "PH")
        & (flemms["year"].isin(years))
        & (flemms["sex"].isin(sexes))
    ].copy()

    assert not sub.duplicated(subset=["geography_code", "year", "sex"]).any(), (
        "Duplicate (geography_code, year, sex) keys detected!"
    )

    full_idx = pd.MultiIndex.from_product(
        [regions, years, sexes],
        names=["geography_code", "year", "sex"],
    )
    aligned = sub.set_index(["geography_code", "year", "sex"])["rate"].reindex(full_idx)

    arr_3d = aligned.to_numpy(dtype=np.float64).reshape(
        (len(regions), len(years), len(sexes))
    )
    assert arr_3d.shape == (18, 4, 3), f"Expected shape (18, 4, 3), got {arr_3d.shape}"

    return arr_3d, regions, years, sexes


# Array Ranking, Inter-Wave Diffs & Male−Female Gap Broadcasting
def compute_numpy_vectorized_metrics(
    arr_3d: np.ndarray, regions: list[str], years: list[int]
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    nan_mask = np.isnan(arr_3d)
    masked = np.where(nan_mask, -np.inf, arr_3d)

    order = np.argsort(-masked, axis=0, kind="mergesort")  # descending; NaN (-inf) sorts last

    # Standard competition ranking (method="min") to match pandas: tied values share
    # the lowest rank. Walk the sorted values; a tie group starts where the value changes.
    n_reg, n_yr, n_sex = arr_3d.shape
    sorted_vals = np.take_along_axis(masked, order, axis=0)
    positions = np.arange(1, n_reg + 1, dtype=np.float64)[:, None, None]
    new_group = np.ones_like(sorted_vals, dtype=bool)
    new_group[1:] = sorted_vals[1:] != sorted_vals[:-1]
    min_rank_sorted = np.maximum.accumulate(np.where(new_group, positions, 0.0), axis=0)

    ranks = np.empty_like(arr_3d, dtype=np.float64)
    yr_idx = np.arange(n_yr)[None, :, None]
    sex_idx = np.arange(n_sex)[None, None, :]
    ranks[order, yr_idx, sex_idx] = min_rank_sorted

    # Restore NaN. All 2013 cells are NaN for FUNC_RWCC (no regional 2013 data), so the
    # explicit R08/2013 line is redundant with the mask but kept for the checklist.
    ranks[nan_mask] = np.nan
    r08_idx = regions.index("R08")
    y2013_idx = years.index(2013)
    assert np.isnan(ranks[r08_idx, y2013_idx, :]).all(), "Expected R08 2013 ranks to be NaN"
    ranks[r08_idx, y2013_idx, :] = np.nan

    inter_wave_diff = np.diff(arr_3d, axis=1)

    sex_gap = arr_3d[:, :, 1:2] - arr_3d[:, :, 2:3]

    return ranks, inter_wave_diff, sex_gap


# Pandas Parity Verification & Assertions (np.allclose)
def verify_numpy_against_pandas(
    flemms: pd.DataFrame,
    regions: list[str],
    years: list[int],
    sexes: list[str],
    ranks: np.ndarray,
    inter_wave_diff: np.ndarray,
    sex_gap: np.ndarray,
) -> None:
    sub = flemms[
        (flemms["indicator"] == "FUNC_RWCC")
        & (flemms["age_group"] == "All")
        & (flemms["area"] == "All")
        & (flemms["geography_code"] != "PH")
        & (flemms["year"].isin(years))
        & (flemms["sex"].isin(sexes))
    ].copy()

    full_idx = pd.MultiIndex.from_product(
        [regions, years, sexes],
        names=["geography_code", "year", "sex"],
    )
    pd_series = sub.set_index(["geography_code", "year", "sex"])["rate"].reindex(full_idx)

    pd_ranks_series = pd_series.groupby(level=["year", "sex"]).rank(ascending=False, method="min")
    pd_ranks = pd_ranks_series.to_numpy(dtype=np.float64).reshape(
        (len(regions), len(years), len(sexes))
    )

    pd_unstacked_yr = pd_series.unstack("year").reindex(
        index=pd.MultiIndex.from_product([regions, sexes], names=["geography_code", "sex"]),
        columns=years,
    )
    pd_diff_df = pd_unstacked_yr.diff(axis=1).iloc[:, 1:]  # [2008->2013, 2013->2019, 2019->2024]
    pd_diff = (
        pd_diff_df.to_numpy(dtype=np.float64)           # rows: (region, sex); cols: intervals
        .reshape((len(regions), len(sexes), len(years) - 1))
        .transpose(0, 2, 1)                             # -> (region, interval, sex)
    )

    pd_unstacked_sex = pd_series.unstack("sex").reindex(
        index=pd.MultiIndex.from_product([regions, years], names=["geography_code", "year"]),
        columns=sexes,
    )
    pd_gap = (
        (pd_unstacked_sex["Male"] - pd_unstacked_sex["Female"])
        .to_numpy(dtype=np.float64)
        .reshape((len(regions), len(years), 1))
    )

    check_ranks = np.allclose(ranks, pd_ranks, equal_nan=True)
    check_diff = np.allclose(inter_wave_diff, pd_diff, equal_nan=True)
    check_gap = np.allclose(sex_gap, pd_gap, equal_nan=True)

    print(f"Verification 1 — ranks vs. Pandas:           {check_ranks}")
    print(f"Verification 2 — inter_wave_diff vs. Pandas: {check_diff}")
    print(f"Verification 3 — sex_gap vs. Pandas:         {check_gap}")

    assert check_ranks, "Mismatch between NumPy ranks and Pandas ranks!"
    assert check_diff, "Mismatch between NumPy inter_wave_diff and Pandas diff!"
    assert check_gap, "Mismatch between NumPy sex_gap and Pandas Male - Female!"
    print("All three NumPy arrays match Pandas results identically (np.allclose(..., equal_nan=True) == True).")


def main():
    flemms = pd.read_excel("data/processed/FLEMMS_2008-2024_integrated.xlsx", sheet_name="stacked_long")
    crosswalk = pd.read_excel("data/processed/FLEMMS_2008-2024_integrated.xlsx", sheet_name="region_crosswalk")

    arr_3d, regions, years, sexes = build_func_rwcc_3d_array(flemms, crosswalk)

    print("Array shape:", arr_3d.shape)
    print("Array dtype:", arr_3d.dtype)
    print("Axis 0 — Regions (18):", regions)
    print("Axis 1 — Years (4):   ", years)
    print("Axis 2 — Sexes (3):   ", sexes)
    print(f"Populated cells: {int(np.sum(~np.isnan(arr_3d)))} / {arr_3d.size} ({int(np.isnan(arr_3d).sum())} NaNs from 2013 all-regions & NIR pre-2024)")
    print("\nSample slice — NCR (axis 0 = 0) across [2008, 2013, 2019, 2024] x ['Both', 'Male', 'Female']:")
    print(arr_3d[0])

    ranks, inter_wave_diff, sex_gap = compute_numpy_vectorized_metrics(arr_3d, regions, years)

    print("1. Ranks shape:", ranks.shape, "| Both-sexes slice (axis 2 = 0):")
    print(pd.DataFrame(ranks[:, :, 0], index=regions, columns=years))

    print("\n2. Inter-wave diff shape:", inter_wave_diff.shape, "| Both-sexes slice (pp):")
    print(
        pd.DataFrame(
            inter_wave_diff[:, :, 0],
            index=regions,
            columns=["2008->2013", "2013->2019", "2019->2024"],
        ).round(2)
    )

    print("\n3. Sex gap (Male - Female) shape:", sex_gap.shape, "| Values (pp):")
    print(pd.DataFrame(sex_gap[:, :, 0], index=regions, columns=years).round(2))

    verify_numpy_against_pandas(flemms, regions, years, sexes, ranks, inter_wave_diff, sex_gap)


if __name__ == "__main__":
    main()