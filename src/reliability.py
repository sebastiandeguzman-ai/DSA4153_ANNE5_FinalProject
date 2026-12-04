import logging
import time
import numpy as np
import pandas as pd

import logging

logger = logging.getLogger(__name__)

class DataIntegrityError(Exception):
    """Raised when input schemas, expected counts, or recomputed analytical identities fail.

    The error is logged at ERROR level when created, so every raise leaves a log record.
    """

    def __init__(self, message: str) -> None:
        super().__init__(message)
        logger.error("DataIntegrityError: %s", message)

YEARS = [2008, 2013, 2019, 2024]
WORKBOOK_PATH = "data/processed/FLEMMS_2008-2024_integrated.xlsx"
COMPOSITE_KEY = ["geography_code", "area", "age_group", "sex", "indicator", "year"]

# Checklist counts of regions per wave (R08 absent in 2013) vs. what the integrated file holds.
CHECKLIST_REGION_COUNTS = {2008: 18, 2013: 17, 2019: 18, 2024: 18}
# Regression guard on the structure of stacked_long (regional, area/age_group/sex = All/All/Both).
# NIR exists only in 2024; R08 has no 2013 rows; FUNC_RWCC has no regional 2013 rows at all.
EXPECTED_REGION_COUNTS = {
    "FUNC_RWCC": {2008: 17, 2013: 0, 2019: 17, 2024: 18},
    "BASIC_RW": {2008: 17, 2013: 16, 2019: 17, 2024: 18},
}


def load_integrated_data(
    filepath: str = WORKBOOK_PATH,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    logger.info("Loading workbook from %s", filepath)
    try:
        flemms = pd.read_excel(filepath, sheet_name="stacked_long")
        region_crosswalk = pd.read_excel(filepath, sheet_name="region_crosswalk")
    except Exception as exc:
        logger.exception("Failed to read workbook: %s", filepath)
        raise DataIntegrityError(f"Unable to load '{filepath}': {exc}") from exc
    return flemms, region_crosswalk


# ------------------------------------------------------------------------------
# Core Validation & Transformation Helpers
def validate_rate_domain_and_keys(df: pd.DataFrame) -> None:
    """Ensure all non-null rates lie in [0, 100] and composite keys are unique."""
    valid_rates = df["rate"].dropna()
    if ((valid_rates < 0) | (valid_rates > 100)).any():
        bad = df[(df["rate"] < 0) | (df["rate"] > 100)]
        raise DataIntegrityError(
            f"Out-of-range rate(s) outside [0, 100] detected ({len(bad)} row(s)): "
            f"{bad[['geography_code', 'year', 'indicator', 'rate']].to_dict(orient='records')}"
        )

    dup_mask = df.duplicated(subset=COMPOSITE_KEY, keep=False)
    if dup_mask.any():
        dups = df.loc[dup_mask, COMPOSITE_KEY]
        raise DataIntegrityError(
            f"Duplicate composite key(s) detected ({int(dup_mask.sum())} row(s)): "
            f"{dups.drop_duplicates().to_dict(orient='records')}"
        )


def rank_regional_slice(df_slice: pd.DataFrame) -> pd.DataFrame:
    """Validate and rank a single-year regional slice using standard competition ranking (method='min')."""
    validate_rate_domain_and_keys(df_slice)
    for col in ("year", "indicator", "sex", "area", "age_group"):
        n_unique = df_slice[col].nunique(dropna=True)
        if n_unique > 1:
            raise DataIntegrityError(
                f"rank_regional_slice expects a single-{col} slice; got {n_unique} distinct values: "
                f"{sorted(df_slice[col].dropna().unique().tolist())}"
            )
    reg_only = df_slice[df_slice["geography_code"] != "PH"].copy()
    reg_only["rank"] = (
        reg_only["rate"].rank(ascending=False, method="min").astype("Int64")
    )
    return reg_only.sort_values(["rank", "geography_code"], na_position="last").reset_index(drop=True)


# ------------------------------------------------------------------------------
#1
def assert_region_and_year_counts(
    flemms: pd.DataFrame, region_crosswalk: pd.DataFrame
) -> None:
    logger.info("Running region (18 + PH) and year (4) count assertions...")

    required_cols = {
        "geography_code",
        "geography_name",
        "area",
        "age_group",
        "sex",
        "indicator",
        "year",
        "rate",
    }
    missing = required_cols - set(flemms.columns)
    if missing:
        raise DataIntegrityError(f"stacked_long missing required columns: {sorted(missing)}")
    if "code" not in region_crosswalk.columns:
        raise DataIntegrityError("region_crosswalk missing required 'code' column.")

    cw_codes = set(region_crosswalk["code"].dropna().unique())
    if "PH" not in cw_codes or len(cw_codes) != 19:
        raise DataIntegrityError(
            f"Expected 18 regions + PH (19 codes) in region_crosswalk; got {len(cw_codes)}: {sorted(cw_codes)}"
        )

    data_geos = set(flemms["geography_code"].dropna().unique())
    if data_geos != cw_codes:
        raise DataIntegrityError(
            f"Geography mismatch vs region_crosswalk. "
            f"Missing: {sorted(cw_codes - data_geos)}; Extra: {sorted(data_geos - cw_codes)}"
        )

    n_regions = len(data_geos - {"PH"})
    if n_regions != 18 or "PH" not in data_geos:
        raise DataIntegrityError(f"Expected 18 regions + PH; got {n_regions} regions.")
    logger.info("Region count assertion passed: %d regions + PH.", n_regions)

    data_years = sorted(flemms["year"].dropna().unique().tolist())
    if data_years != YEARS or len(data_years) != 4:
        raise DataIntegrityError(f"Expected 4 survey years {YEARS}; got {data_years}")

    logger.info("Year count assertion passed: %d waves %s.", len(data_years), data_years)

    # Per-wave regional counts (area == All, age_group == All, sex == Both)
    reg = flemms[
        (flemms["geography_code"] != "PH")
        & (flemms["area"] == "All")
        & (flemms["age_group"] == "All")
        & (flemms["sex"] == "Both")
        & flemms["rate"].notna()
    ]
    for ind, expected in EXPECTED_REGION_COUNTS.items():
        observed = (
            reg[reg["indicator"] == ind].groupby("year")["geography_code"].nunique()
            .reindex(YEARS, fill_value=0).to_dict()
        )
        if observed != expected:
            raise DataIntegrityError(
                f"Per-wave region counts for {ind} changed: expected {expected}, got {observed}"
            )
        differs = {y: (observed[y], CHECKLIST_REGION_COUNTS[y]) for y in YEARS
                   if observed[y] != CHECKLIST_REGION_COUNTS[y]}
        if differs:
            logger.warning(
                "%s per-wave region counts differ from the checklist (year: (data, checklist)): %s",
                ind, differs,
            )
    if (flemms.loc[flemms["geography_code"] == "R08", "year"] == 2013).any():
        raise DataIntegrityError("R08 should have no 2013 rows (Typhoon Yolanda exclusion).")
    nir_years = sorted(flemms.loc[flemms["geography_code"] == "NIR", "year"].unique().tolist())
    if nir_years != [2024]:
        raise DataIntegrityError(f"NIR expected in 2024 only; found in {nir_years}")
    logger.info("Per-wave region counts, R08 (no 2013) and NIR (2024 only) checks passed.")


def _rate_from_counts(df: pd.DataFrame) -> pd.Series:
    """Independent recomputation of the rate from its components: count / population * 100."""
    return df["count"] / df["population"] * 100.0


def check_rate_equals_count_over_population(df: pd.DataFrame, atol: float = 1e-6) -> None:
    """Rate identity: rate == count / population * 100 wherever all three are present."""
    d = df.dropna(subset=["rate", "count", "population"])
    d = d[d["population"] > 0]
    diff = (_rate_from_counts(d) - d["rate"]).abs()
    bad = d[diff > atol]
    if len(bad) > 0:
        raise DataIntegrityError(
            f"rate != count/population*100 in {len(bad)} of {len(d)} row(s): "
            f"{bad[['geography_code', 'year', 'indicator', 'sex', 'age_group', 'rate']].head(10).to_dict(orient='records')}"
        )
    logger.info("Rate identity passed: rate == count/population*100 in %d row(s).", len(d))


def check_both_between_male_female(df: pd.DataFrame, atol: float = 1e-9) -> None:
    """Sex identity: the 'Both' rate must lie between the Male and Female rates."""
    p = df[df["sex"].isin(["Both", "Male", "Female"])].pivot_table(
        index=["geography_code", "area", "age_group", "indicator", "year"],
        columns="sex", values="rate",
    ).dropna()
    lo = p[["Male", "Female"]].min(axis=1)
    hi = p[["Male", "Female"]].max(axis=1)
    bad = p[(p["Both"] < lo - atol) | (p["Both"] > hi + atol)]
    if len(bad) > 0:
        raise DataIntegrityError(
            f"'Both' rate outside [min(Male, Female), max(Male, Female)] in {len(bad)} case(s): "
            f"{bad.head(10).reset_index().to_dict(orient='records')}"
        )
    logger.info("Sex identity passed: Both within [Male, Female] in %d case(s).", len(p))


def _gap_from_counts(sub: pd.DataFrame, index_cols: list[str]) -> pd.Series:
    """Male - Female gap recomputed from count/population (independent of the stored rate)."""
    d = sub.assign(rate_recalc=_rate_from_counts(sub))
    w = d.pivot_table(index=index_cols, columns="sex", values="rate_recalc")
    return w["Male"] - w["Female"]


def _compare_gaps(stored: pd.Series, recomputed: pd.Series, label: str, atol: float = 1e-6) -> None:
    a, b = stored.align(recomputed, join="outer")
    both = a.notna() & b.notna()
    if (a.notna() != b.notna()).any() or not np.allclose(a[both], b[both], atol=atol):
        raise DataIntegrityError(f"{label} failed recomputed (count/population) Male - Female identity.")


def verify_sex_gap_and_rate_identities(flemms: pd.DataFrame) -> None:
    logger.info("Running recomputed sex-gap and rate-identity checks...")

    validate_rate_domain_and_keys(flemms)
    check_rate_equals_count_over_population(flemms)
    check_both_between_male_female(flemms)

    # 1. Q1 regional range identity: spread from the raw slice == top rank - bottom rank
    #    of the independently ranked slice.
    q1_sub = flemms[
        (flemms["year"] == 2024)
        & (flemms["geography_code"] != "PH")
        & (flemms["area"] == "All")
        & (flemms["age_group"] == "All")
        & (flemms["sex"] == "Both")
        & (flemms["indicator"] == "FUNC_RWCC")
    ]
    max_rate = float(q1_sub["rate"].max())
    min_rate = float(q1_sub["rate"].min())
    gap_pp = max_rate - min_rate
    ranked = rank_regional_slice(q1_sub)
    top = float(ranked.loc[ranked["rank"] == ranked["rank"].min(), "rate"].iloc[0])
    bottom = float(ranked.loc[ranked["rank"] == ranked["rank"].max(), "rate"].iloc[0])
    if not np.isclose(gap_pp, top - bottom, atol=1e-9) or gap_pp < 0:
        raise DataIntegrityError(f"Q1 spread {gap_pp} disagrees with ranked top-bottom {top - bottom}.")
    logger.info("Q1 rate-spread identity passed (max=%.2f, min=%.2f, gap=%.2f pp).", max_rate, min_rate, gap_pp)

    # 2. Q2 National age-disaggregated sex-gap: stored-rate gap == count/population gap
    nat_sub = flemms[
        (flemms["year"] == 2024)
        & (flemms["geography_code"] == "PH")
        & (flemms["area"] == "All")
        & (flemms["age_group"] != "All")
        & (flemms["sex"].isin(["Male", "Female"]))
        & (flemms["indicator"].isin(["FUNC_RWCC", "BASIC_RW_10_64", "BASIC_RW"]))
    ]
    q2_nat = nat_sub.pivot_table(index=["indicator", "age_group"], columns="sex", values="rate")
    q2_nat["sex_gap"] = q2_nat["Male"] - q2_nat["Female"]
    _compare_gaps(q2_nat["sex_gap"], _gap_from_counts(nat_sub, ["indicator", "age_group"]),
                  "Q2 national sex_gap")

    # 3. Q2 Regional sex-gap & absolute-gap: |stored gap| == |count/population gap|
    reg_sub = flemms[
        (flemms["year"] == 2024)
        & (flemms["geography_code"] != "PH")
        & (flemms["area"] == "All")
        & (flemms["age_group"] == "All")
        & (flemms["indicator"] == "FUNC_RWCC")
        & (flemms["sex"].isin(["Male", "Female"]))
    ]
    q2_reg = reg_sub.pivot(index="geography_code", columns="sex", values="rate")
    q2_reg["sex_gap"] = q2_reg["Male"] - q2_reg["Female"]
    q2_reg["abs_gap"] = q2_reg["sex_gap"].abs()
    _compare_gaps(q2_reg["abs_gap"], _gap_from_counts(reg_sub, ["geography_code"]).abs(),
                  "Q2 regional abs_gap")

    # 4. Q2 Historical net-change identity: change in stored gap == change in count/population gap
    hist_sub = flemms[
        (flemms["year"].isin(YEARS))
        & (flemms["area"] == "All")
        & (flemms["age_group"] == "All")
        & (flemms["indicator"] == "FUNC_RWCC")
        & (flemms["sex"].isin(["Male", "Female"]))
    ]
    q2_hist = hist_sub.pivot_table(index=["geography_code", "year"], columns="sex", values="rate")
    gap_wide = (q2_hist["Male"] - q2_hist["Female"]).unstack("year").reindex(columns=YEARS)
    gap_wide_rc = _gap_from_counts(hist_sub, ["geography_code", "year"]).unstack("year").reindex(columns=YEARS)
    _compare_gaps(gap_wide[2024] - gap_wide[2008], gap_wide_rc[2024] - gap_wide_rc[2008],
                  "Q2 net change 2008->2024")
    _compare_gaps(gap_wide[2024] - gap_wide[2019], gap_wide_rc[2024] - gap_wide_rc[2019],
                  "Q2 net change 2019->2024")

    logger.info("All Q1 and Q2 sex-gap / rate-identity checks passed.")

# ------------------------------------------------------------------------------
# 2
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
        raised = False
        try:
            rank_regional_slice(df_bad)
        except DataIntegrityError:
            raised = True
        assert raised, f"Expected DataIntegrityError for out-of-range rate={bad_rate}"
    logger.info("[PASS] test_invalid_out_of_range_rates")


def test_invalid_duplicate_keys() -> None:
    df_dup = _make_slice_df([
        ("NCR", 2024, "FUNC_RWCC", 78.4),
        ("NCR", 2024, "FUNC_RWCC", 79.1),
        ("R08", 2024, "FUNC_RWCC", 64.2),
    ])
    raised = False
    try:
        rank_regional_slice(df_dup)
    except DataIntegrityError:
        raised = True
    assert raised, "Expected DataIntegrityError for duplicate composite keys"
    logger.info("[PASS] test_invalid_duplicate_keys")


def test_invalid_multi_year_slice() -> None:
    df_multi = _make_slice_df([
        ("NCR", 2008, "FUNC_RWCC", 85.0),
        ("NCR", 2024, "FUNC_RWCC", 80.0),
        ("R09", 2024, "FUNC_RWCC", 59.0),
    ])
    raised = False
    try:
        rank_regional_slice(df_multi)
    except DataIntegrityError:
        raised = True
    assert raised, "Expected DataIntegrityError for a slice spanning more than one year"
    logger.info("[PASS] test_invalid_multi_year_slice")


# Hand-off table for the testing owner: every case, its input, and the expected outcome.
TEST_CASE_TABLE = [
    ("test_normal_18_region_slice", "normal", "18 regions, 2024 FUNC_RWCC, rates 80.0 down to 63.0 in steps of 1",
     "18 rows; ranks 1..18; no NaN rates"),
    ("test_edge_ties_competition_ranking", "edge: ties", "NCR 82.0; CAR 75.5; R03 75.5; R08 61.0",
     "ranks [1, 2, 2, 4] (method='min')"),
    ("test_edge_r08_nan_handling", "edge: R08 NaN", "2013 BASIC_RW; R08 rate = NaN; 3 valid regions",
     "4 rows; R08 rate and rank NaN; others ranked [1, 2, 3]"),
    ("test_edge_single_year_slice", "edge: single year", "2024 slice containing PH + NCR + R09",
     "PH excluded; 2 rows; ranks [1, 2]; year == 2024"),
    ("test_invalid_out_of_range_rates", "invalid", "rate = -0.5 and rate = 100.01",
     "DataIntegrityError for each"),
    ("test_invalid_duplicate_keys", "invalid", "NCR 2024 FUNC_RWCC appears twice",
     "DataIntegrityError"),
    ("test_invalid_multi_year_slice", "invalid", "slice mixing 2008 and 2024",
     "DataIntegrityError (ranking requires one year/indicator/sex slice)"),
]


def log_test_case_table() -> pd.DataFrame:
    table = pd.DataFrame(TEST_CASE_TABLE, columns=["test", "category", "input", "expected"])
    logger.info("Test cases handed to the testing owner:\n%s", table.to_string(index=False))
    return table


def run_test_suite() -> None:
    logger.info("Running test suite (normal, edge, and invalid input cases)...")
    test_normal_18_region_slice()
    test_edge_ties_competition_ranking()
    test_edge_r08_nan_handling()
    test_edge_single_year_slice()
    test_invalid_out_of_range_rates()
    test_invalid_duplicate_keys()
    test_invalid_multi_year_slice()
    logger.info("All %d test cases passed.", len(TEST_CASE_TABLE))

# ------------------------------------------------------------------------------
# 3
def rank_python_loop(values: list[float]) -> list[int]:
    n = len(values)
    indexed = sorted(enumerate(values), key=lambda item: item[1], reverse=True)
    ranks = [0] * n
    for pos, (orig_idx, val) in enumerate(indexed):
        if pos > 0 and val == indexed[pos - 1][1]:
            ranks[orig_idx] = ranks[indexed[pos - 1][0]]
        else:
            ranks[orig_idx] = pos + 1
    return ranks


def rank_numpy_argsort(arr: np.ndarray) -> np.ndarray:
    neg = -arr
    order = np.argsort(neg, kind="mergesort")
    sorted_neg = neg[order]
    # First index where each value appears in sorted order gives 0-based min rank
    first_pos = np.searchsorted(sorted_neg, sorted_neg, side="left")
    ranks = np.empty_like(order, dtype=np.int64)
    ranks[order] = first_pos + 1
    return ranks


def benchmark_ranking_efficiency(
    flemms: pd.DataFrame, n_repeats: int = 5000
) -> pd.DataFrame:
    logger.info("Running Efficiency Benchmark: Python loop vs. vectorized np.argsort...")

    # 1. Actual 2024 18-region FUNC_RWCC vector
    rates_2024 = (
        flemms[
            (flemms["year"] == 2024)
            & (flemms["geography_code"] != "PH")
            & (flemms["area"] == "All")
            & (flemms["age_group"] == "All")
            & (flemms["sex"] == "Both")
            & (flemms["indicator"] == "FUNC_RWCC")
        ]["rate"]
        .dropna()
        .to_numpy(dtype=np.float64)
    )

    # 2. Scaled synthetic array (N = 10,000 with ties) to illustrate asymptotic scaling
    rng = np.random.default_rng(seed=42)
    rates_scaled = np.round(rng.uniform(50.0, 95.0, size=10_000), 2)

    results = []
    for label, arr in [
        ("2024 Regional Slice (N=18)", rates_2024),
        ("Scaled Benchmark (N=10,000)", rates_scaled),
    ]:
        py_list = arr.tolist()
        # The pure-Python version is slow at N=10,000, so scale the repeat count down with size.
        reps = n_repeats if len(arr) <= 100 else max(1, n_repeats // 250)

        # Verify exact output equivalence against pandas reference (including ties)
        expected_ranks = (
            pd.Series(arr).rank(ascending=False, method="min").to_numpy(dtype=np.int64)
        )
        loop_out = np.asarray(rank_python_loop(py_list), dtype=np.int64)
        vec_out = rank_numpy_argsort(arr)

        if not (np.array_equal(loop_out, expected_ranks) and np.array_equal(vec_out, expected_ranks)):
            raise DataIntegrityError(f"Ranking output mismatch during efficiency check on {label}.")

        # Time pure-Python loop
        t0 = time.perf_counter()
        for _ in range(reps):
            rank_python_loop(py_list)
        t_loop_sec = time.perf_counter() - t0

        # Time vectorized np.argsort
        t0 = time.perf_counter()
        for _ in range(reps):
            rank_numpy_argsort(arr)
        t_vec_sec = time.perf_counter() - t0

        speedup = t_loop_sec / t_vec_sec if t_vec_sec > 0 else np.nan
        results.append(
            {
                "dataset": label,
                "n_elements": len(arr),
                "repeats": reps,
                "python_loop_total_ms": round(t_loop_sec * 1000, 3),
                "np_argsort_total_ms": round(t_vec_sec * 1000, 3),
                "speedup_x": round(speedup, 2),
            }
        )

    bench_df = pd.DataFrame(results)
    logger.info("Efficiency benchmark results:\n%s", bench_df.to_string(index=False))
    small, large = bench_df.iloc[0], bench_df.iloc[1]
    logger.info(
        "Interpretation: Both implementations produce identical competition ranks. "
        "At N=%d the vectorized np.argsort version is %s (speedup %.2fx; both well under a "
        "millisecond per call), so optimization is not warranted for single-wave reporting. "
        "At N=%d it is %.2fx faster than the pure-Python (sorted()-based, not naive) loop.",
        small["n_elements"], "slower" if small["speedup_x"] < 1 else "faster", small["speedup_x"],
        large["n_elements"], large["speedup_x"],
    )
    return bench_df


# ------------------------------------------------------------------------------
# Main Entrypoint
# ------------------------------------------------------------------------------
def run_all_checks() -> None:
    try:
        log_test_case_table()
        run_test_suite()
        flemms, region_crosswalk = load_integrated_data()
        assert_region_and_year_counts(flemms, region_crosswalk)
        verify_sex_gap_and_rate_identities(flemms)
        benchmark_ranking_efficiency(flemms, n_repeats=5000)
    except Exception:
        logger.exception("Validation run failed.")
        raise
    logger.info("All validation checks, unit tests, and efficiency benchmarks completed.")


if __name__ == "__main__":
    run_all_checks()
