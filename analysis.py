import os
import numpy as np
import pandas as pd

pd.set_option("display.width", 250)
pd.set_option("display.max_columns", None)
pd.set_option("display.max_rows", None)

OUT_DIR = os.path.join("outputs", "tables")
os.makedirs(OUT_DIR, exist_ok=True)

YEARS = [2008, 2013, 2019, 2024]
EXPECTED_N = {2008: 18, 2013: 17, 2019: 18, 2024: 18}
ROLE = {"FUNC_RWCC": "primary", "BASIC_RW": "reference", "FUNC_RWC": "bridge"}
NAT_IND = ["FUNC_RWCC", "FUNC_RWC", "BASIC_RW", "BASIC_RW_10_64"]
BASIC_RW_BASE = {2008: "6+", 2013: "10+", 2019: "5+", 2024: "5+"}


def save_table(df, filename):
    path = os.path.join(OUT_DIR, filename)
    df.to_csv(path, index=False)
    print(f"[saved] {path} ({len(df)} rows)")


def iqr(x):
    return x.quantile(0.75) - x.quantile(0.25)


def coverage_table(df, indicator, geos, sexes, ages, area="All"):
    key = ["geography_code", "sex", "age_group", "year"]
    d = df[(df["indicator"] == indicator) & (df["area"] == area)]
    status = d.groupby(key)["rate"].agg(lambda x: "ok" if x.notna().any() else "NaN")
    full = pd.MultiIndex.from_product([geos, sexes, ages, YEARS], names=key)
    status = status.reindex(full).fillna("absent")
    return status.unstack("year")


def flag(ind, yr, rate):
    f = []
    if ind == "BASIC_RW":
        f.append(f"age base {BASIC_RW_BASE[yr]}")
    if ind == "FUNC_RWCC" and yr == 2024:
        f.append("series reset (PSA Board Resolution No. 13)")
    if pd.isna(rate):
        f.append("no data")
    return "; ".join(f)


# ----------------------------------------------------------------------------
# Data Audit, Coverage Matrix & National Baseline Series
# ----------------------------------------------------------------------------
def run_data_audit_and_stats(
    flemms: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    reg = flemms[
        (flemms["geography_code"] != "PH")
        & (flemms["area"] == "All")
        & (flemms["age_group"] == "All")
        & (flemms["sex"] == "Both")
        & (flemms["indicator"].isin(ROLE))
    ]
    all_regions = sorted(reg["geography_code"].unique())

    audit_rows = []
    for ind in ROLE:
        for yr in YEARS:
            sub = reg[(reg["indicator"] == ind) & (reg["year"] == yr)]
            nan_codes = sorted(sub.loc[sub["rate"].isna(), "geography_code"])
            absent = sorted(set(all_regions) - set(sub["geography_code"]))
            n_valid = sub["rate"].notna().sum()
            audit_rows.append({
                "indicator": ind, "year": yr,
                "n_rows": len(sub), "n_valid": n_valid,
                "expected": EXPECTED_N[yr], "diff": n_valid - EXPECTED_N[yr],
                "rate_is_NaN": ", ".join(nan_codes) or "-",
                "row_absent": ", ".join(absent) or "-",
                "dup_rows": len(sub) - sub["geography_code"].nunique(),
            })
    audit = pd.DataFrame(audit_rows)

    stats = (
        reg.dropna(subset=["rate"])
        .groupby(["indicator", "year"])["rate"]
        .agg(count="count", mean="mean", median="median", std="std",
             min="min", max="max", iqr=iqr)
    )
    full_idx = pd.MultiIndex.from_product([list(ROLE), YEARS], names=["indicator", "year"])
    stats = stats.reindex(full_idx)
    stats["count"] = stats["count"].fillna(0).astype(int)
    stats.insert(0, "role", stats.index.get_level_values("indicator").map(ROLE))
    stats["note"] = np.where(stats["count"] == 0, "NO DATA for this indicator-year", "")

    prim, brg = stats.loc["FUNC_RWCC"], stats.loc["FUNC_RWC"]
    gap_years = prim.index[prim["count"] == 0]
    combined = pd.concat([prim.drop(index=gap_years), brg.loc[gap_years]]).sort_index()
    combined["series_used"] = np.where(
        combined.index.isin(gap_years),
        "FUNC_RWC (bridge, not FUNC_RWCC)",
        "FUNC_RWCC",
    )

    geos = sorted(flemms["geography_code"].unique())
    sexes = sorted(flemms["sex"].unique())
    ages = sorted(flemms["age_group"].unique())
    coverage = {
        ind: coverage_table(flemms, ind, geos, sexes, ages)
        for ind in ROLE | {"BASIC_RW_10_64": None}
    }
    coverage_matrix = pd.concat(
        {ind: tbl[(tbl != "absent").any(axis=1)] for ind, tbl in coverage.items()},
        names=["indicator"],
    ).reset_index()
    coverage_matrix.columns = [
        f"status_{c}" if isinstance(c, (int, np.integer)) else c
        for c in coverage_matrix.columns
    ]

    nat = flemms[
        (flemms["geography_code"] == "PH")
        & (flemms["area"] == "All")
        & (flemms["age_group"] == "All")
        & (flemms["sex"] == "Both")
        & (flemms["indicator"].isin(NAT_IND))
    ]
    assert not nat.duplicated(["indicator", "year"]).any(), "duplicate indicator-year rows"

    cols = ["rate"] + (["age_base"] if "age_base" in nat.columns else [])
    grid = pd.MultiIndex.from_product([NAT_IND, YEARS], names=["indicator", "year"])
    nat_long = nat.set_index(["indicator", "year"])[cols].reindex(grid)
    nat_long["flag"] = [flag(i, y, r) for (i, y), r in zip(nat_long.index, nat_long["rate"])]

    return audit, stats, combined, coverage_matrix, nat_long


# ----------------------------------------------------------------------------
# Q1: 2024 Regional Ranking (FUNC_RWCC & BASIC_RW)
# ----------------------------------------------------------------------------
def analyze_q1_regional_ranking(flemms: pd.DataFrame) -> pd.DataFrame:
    q1_filter = flemms[
        (flemms["year"] == 2024)
        & (flemms["geography_code"] != "PH")
        & (flemms["area"] == "All")
        & (flemms["age_group"] == "All")
        & (flemms["sex"] == "Both")
        & (flemms["indicator"].isin(["FUNC_RWCC", "BASIC_RW"]))
    ]
    q1 = q1_filter.pivot(index="geography_code", columns="indicator", values="rate")
    q1["rank"] = q1["FUNC_RWCC"].rank(ascending=False, method="min").astype(int)
    q1 = q1.sort_values("rank")[["rank", "FUNC_RWCC", "BASIC_RW"]].reset_index()
    return q1


# ----------------------------------------------------------------------------
# Q2: Sex Gaps (National Age-Group 2024, Regional 2024, Historical 2008-2024)
# ----------------------------------------------------------------------------
def analyze_q2_sex_gaps(
    flemms: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    # 1. National Male - Female gap by age group (2024)
    q2_nat = flemms[
        (flemms["year"] == 2024)
        & (flemms["geography_code"] == "PH")
        & (flemms["area"] == "All")
        & (flemms["age_group"] != "All")
        & (flemms["sex"].isin(["Male", "Female"]))
        & (flemms["indicator"].isin(["FUNC_RWCC", "BASIC_RW_10_64", "BASIC_RW"]))
    ]
    q2_nat = q2_nat.pivot_table(index=["indicator", "age_group"], columns="sex", values="rate").reset_index()
    q2_nat["sex_gap"] = q2_nat["Male"] - q2_nat["Female"]
    q2_nat["age_start"] = q2_nat["age_group"].str.extract(r"(\d+)")[0].astype(int)
    q2_nat = q2_nat.sort_values(["indicator", "age_start"]).drop(columns="age_start")

    # 2. Regional Male - Female gap in 2024 (ranked by abs gap)
    q2_reg = flemms[
        (flemms["year"] == 2024)
        & (flemms["geography_code"] != "PH")
        & (flemms["area"] == "All")
        & (flemms["age_group"] == "All")
        & (flemms["indicator"] == "FUNC_RWCC")
        & (flemms["sex"].isin(["Male", "Female"]))
    ]
    q2_reg = q2_reg.pivot(index="geography_code", columns="sex", values="rate")
    q2_reg["sex_gap"] = q2_reg["Male"] - q2_reg["Female"]
    q2_reg["abs_gap"] = q2_reg["sex_gap"].abs()
    q2_reg["rank"] = q2_reg["abs_gap"].rank(ascending=False, method="min")
    q2_reg = q2_reg.sort_values("abs_gap", ascending=False).reset_index()

    # 3. Historical Male - Female gap (2008, 2013, 2019, 2024)
    q2_hist = flemms[
        (flemms["year"].isin(YEARS))
        & (flemms["area"] == "All")
        & (flemms["age_group"] == "All")
        & (flemms["indicator"] == "FUNC_RWCC")
        & (flemms["sex"].isin(["Male", "Female"]))
    ]
    q2_hist = q2_hist.pivot_table(index=["geography_code", "year"], columns="sex", values="rate")
    gap = (q2_hist["Male"] - q2_hist["Female"]).unstack("year").reindex(columns=YEARS)
    gap["change_2008_2024"] = gap[2024] - gap[2008]
    gap["change_2019_2024"] = gap[2024] - gap[2019]

    for start in [2008, 2019]:
        abs_change = (gap[2024].abs() - gap[start].abs()).round(2)
        gap[f"status_{start}_2024"] = np.select(
            [abs_change.isna(), abs_change > 0, abs_change < 0],
            ["Not available", "Widening", "Narrowing"],
            default="Unchanged",
        )
    gap = gap.reset_index()

    return q2_nat, q2_reg, gap


# ----------------------------------------------------------------------------
# Q3: Longitudinal Regional Rankings, Persistence, Stability & Rate Changes
# ----------------------------------------------------------------------------
def compute_regional_longitudinal_ranks(
    flemms: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    years = [2008, 2013, 2019, 2024]

    q3_filter = flemms[
        (flemms["year"].isin(years))
        & (flemms["geography_code"] != "PH")
        & (flemms["area"] == "All")
        & (flemms["age_group"] == "All")
        & (flemms["sex"] == "Both")
        & (flemms["indicator"].isin(["FUNC_RWCC", "BASIC_RW"]))
    ].copy()

    geo_names = (
        q3_filter[["geography_code", "geography_name"]]
        .dropna()
        .drop_duplicates(subset=["geography_code"])
    )

    q3_long = q3_filter.pivot(
        index=["geography_code", "year"],
        columns="indicator",
        values="rate",
    )

    full_idx = pd.MultiIndex.from_product(
        [geo_names["geography_code"], years],
        names=["geography_code", "year"],
    )
    q3_long = q3_long.reindex(full_idx).reset_index()
    q3_long = geo_names.merge(q3_long, on="geography_code", how="right")

    q3_long["rank_FUNC_RWCC"] = (
        q3_long.groupby("year")["FUNC_RWCC"]
        .rank(ascending=False, method="min")
        .astype("Int64")
    )

    q3_long["comparability_tag"] = np.where(
        q3_long["year"] == 2024,
        "INDICATIVE (2024 PSA comprehension-assessment revision)",
        "Pre-2024 baseline (INDICATIVE longitudinal series)",
    )

    rate_wide = q3_long.pivot(index=["geography_code", "geography_name"], columns="year", values="FUNC_RWCC")
    rank_wide = q3_long.pivot(index=["geography_code", "geography_name"], columns="year", values="rank_FUNC_RWCC")
    basic_wide = q3_long.pivot(index=["geography_code", "geography_name"], columns="year", values="BASIC_RW")

    return q3_long, rate_wide, rank_wide, basic_wide


def compute_rank_changes(rank_wide: pd.DataFrame) -> pd.DataFrame:
    rank_changes = rank_wide.reset_index().copy()
    rank_changes.columns.name = None

    rank_changes["change_2008_2013"] = rank_changes[2008] - rank_changes[2013]
    rank_changes["change_2013_2019"] = rank_changes[2013] - rank_changes[2019]
    rank_changes["change_2019_2024"] = rank_changes[2019] - rank_changes[2024]
    rank_changes["change_2008_2024"] = rank_changes[2008] - rank_changes[2024]
    rank_changes["change_2008_2019"] = rank_changes[2008] - rank_changes[2019]

    nir_2024_rank = rank_changes.loc[rank_changes["geography_code"] == "NIR", 2024].iloc[0]
    rank_changes["nir_2024_entry_note"] = np.where(
        rank_changes["geography_code"] == "NIR",
        f"New in 2024 ranking (rank #{int(nir_2024_rank)}; not ranked in 2008/2013/2019)",
        np.where(
            rank_changes[2024] > nir_2024_rank,
            f"Affected by NIR entering at #{int(nir_2024_rank)} in 2024 (shifted down 1 place without real change)",
            f"Ranked above NIR (#{int(nir_2024_rank)}) in 2024; rank not displaced by NIR entry",
        ),
    )

    rank_changes["pair_2013_status"] = (
        "2013 FUNC_RWCC unavailable regionally (<NA> for 2008->2013 and 2013->2019)"
    )

    return rank_changes


def analyze_bottom5_persistence(
    flemms: pd.DataFrame, indicator: str = "FUNC_RWCC"
) -> tuple[pd.DataFrame, pd.DataFrame]:
    years = [2008, 2013, 2019, 2024]

    sub = flemms[
        (flemms["year"].isin(years))
        & (flemms["geography_code"] != "PH")
        & (flemms["area"] == "All")
        & (flemms["age_group"] == "All")
        & (flemms["sex"] == "Both")
        & (flemms["indicator"] == indicator)
    ].copy()

    sub["n_regions"] = sub.groupby("year")["rate"].transform("count")
    sub["rank"] = sub.groupby("year")["rate"].rank(ascending=False, method="min").astype("Int64")
    sub["bottom_pos"] = (sub["n_regions"] - sub["rank"] + 1).astype("Int64")
    sub["is_bottom5"] = (sub["bottom_pos"] <= 5).fillna(False)

    geo_names = (
        sub[["geography_code", "geography_name"]]
        .dropna()
        .drop_duplicates(subset=["geography_code"])
    )

    summary = (
        sub.groupby("geography_code", as_index=False)
        .agg(
            available_waves=("rate", "count"),
            bottom5_waves=("is_bottom5", "sum"),
            waves_in_bottom5=(
                "year",
                lambda s: [int(y) for y, flag in zip(s, sub.loc[s.index, "is_bottom5"]) if flag],
            ),
        )
    )
    summary = geo_names.merge(summary, on="geography_code", how="right")

    summary["every_available_wave"] = (summary["available_waves"] > 0) & (
        summary["bottom5_waves"] == summary["available_waves"]
    )
    summary["at_least_3_waves"] = summary["bottom5_waves"] >= 3

    summary = summary.sort_values(
        by=["bottom5_waves", "available_waves", "geography_code"],
        ascending=[False, False, True],
    ).reset_index(drop=True)

    return sub, summary


def compute_descriptive_spearman(piv_rank: pd.DataFrame) -> pd.DataFrame:
    pairs = [(2008, 2013), (2013, 2019), (2019, 2024), (2008, 2024)]
    rows = []

    for y1, y2 in pairs:
        valid = piv_rank[[y1, y2]].dropna()
        n_overlap = len(valid)
        rho = valid[y1].corr(valid[y2], method="spearman") if n_overlap >= 3 else np.nan
        note = (
            "n = 0 (2013 regional data unavailable)"
            if n_overlap == 0
            else f"n = {n_overlap} overlapping regions (descriptive rho only; no significance test)"
        )
        rows.append(
            {
                "pair": f"{y1} vs. {y2}",
                "n_regions_overlap": n_overlap,
                "spearman_rho": rho,
                "note": note,
            }
        )

    return pd.DataFrame(rows)


def analyze_rank_stability(
    flemms: pd.DataFrame, indicator: str = "FUNC_RWCC"
) -> tuple[pd.DataFrame, pd.DataFrame]:
    years = [2008, 2013, 2019, 2024]

    sub = flemms[
        (flemms["year"].isin(years))
        & (flemms["geography_code"] != "PH")
        & (flemms["area"] == "All")
        & (flemms["age_group"] == "All")
        & (flemms["sex"] == "Both")
        & (flemms["indicator"] == indicator)
    ].copy()

    geo_names = (
        sub[["geography_code", "geography_name"]]
        .dropna()
        .drop_duplicates(subset=["geography_code"])
    )

    piv_rate = sub.pivot(index="geography_code", columns="year", values="rate").reindex(
        index=geo_names["geography_code"], columns=years
    )
    piv_rank = piv_rate.rank(ascending=False, method="min")

    corr_df = compute_descriptive_spearman(piv_rank)

    rank_summary = piv_rank.astype("Int64").copy()
    rank_summary["best_rank"] = piv_rank.min(axis=1).astype("Int64")
    rank_summary["worst_rank"] = piv_rank.max(axis=1).astype("Int64")
    rank_summary["rank_range"] = (rank_summary["worst_rank"] - rank_summary["best_rank"]).astype("Int64")
    rank_summary["waves_ranked"] = piv_rank.notna().sum(axis=1)

    rank_summary = (
        geo_names.merge(rank_summary.reset_index(), on="geography_code", how="right")
        .sort_values(by=["rank_range", "best_rank", "geography_code"], ascending=[False, True, True])
        .reset_index(drop=True)
    )

    return corr_df, rank_summary


def analyze_regional_rate_changes(
    flemms: pd.DataFrame,
    region_crosswalk: pd.DataFrame,
    indicator: str = "FUNC_RWCC",
) -> pd.DataFrame:
    years = [2008, 2013, 2019, 2024]

    sub = flemms[
        (flemms["year"].isin(years))
        & (flemms["geography_code"] != "PH")
        & (flemms["area"] == "All")
        & (flemms["age_group"] == "All")
        & (flemms["sex"] == "Both")
        & (flemms["indicator"] == indicator)
    ].copy()

    geo_names = (
        sub[["geography_code", "geography_name"]]
        .dropna()
        .drop_duplicates(subset=["geography_code"])
    )

    piv = sub.pivot(index="geography_code", columns="year", values="rate").reindex(
        index=geo_names["geography_code"], columns=years
    )

    out = geo_names.merge(piv.reset_index(), on="geography_code", how="right")

    out["chg_pp_2008_2013"] = out[2013] - out[2008]
    out["chg_pp_2013_2019"] = out[2019] - out[2013]
    out["chg_pp_2019_2024"] = out[2024] - out[2019]
    out["chg_pp_2008_2024"] = out[2024] - out[2008]
    out["chg_pp_2008_2019"] = out[2019] - out[2008]

    for tag, n_years in [("2008_2013", 5), ("2013_2019", 6), ("2019_2024", 5),
                         ("2008_2019", 11), ("2008_2024", 16)]:
        out[f"pp_per_yr_{tag}"] = out[f"chg_pp_{tag}"] / n_years

    out["reset_flag_2019_2024"] = (
        "INDICATIVE: Crosses 2024 PSA definition reset (Board Resolution No. 13, s. 2024)"
    )

    cw_notes = (
        region_crosswalk.dropna(subset=["note"])
        .set_index("code")["note"]
        .to_dict()
    )

    def get_boundary_note(code: str) -> str:
        source_note = cw_notes.get(code)
        if code == "ARMM":
            return (
                f"Source workbook note ({source_note}): ARMM (2008/2013) and BARMM (2019/2024) "
                "share one code, but boundaries differ (specific territorial changes such as "
                "Cotabato City/SGA addition or Sulu exclusion are not detailed in the source file)"
            )
        if code in {"R06", "R07", "NIR"}:
            nir_note = cw_notes.get("NIR", "NIR did not exist before 2024")
            return (
                f"Boundary shift in 2024 ({nir_note}): NIR was carved out in 2024 "
                "(2019 values counted in R06 and R07)"
            )
        if code == "R08":
            if indicator == "BASIC_RW":
                return f"Source workbook note ({source_note}): R08 is the only region missing 2013 data for BASIC_RW"
            return (
                f"No regional 2013 data for any region under {indicator} "
                f"(note: source workbook also records '{source_note}' for R08 across 2013 tables)"
            )
        return source_note if source_note else "Consistent regional boundary"

    out["boundary_note"] = out["geography_code"].map(get_boundary_note)
    return out


# ----------------------------------------------------------------------------
# Entry Point: File I/O, Function Calls, Console Prints & CSV Exports
# ----------------------------------------------------------------------------
def main():
    xlsx_path = os.path.join("data", "processed", "FLEMMS_2008-2024_integrated.xlsx")
    if not os.path.exists(xlsx_path):
        xlsx_path = os.path.join("data", "FLEMMS_2008-2024_integrated.xlsx")

    flemms = pd.read_excel(xlsx_path, sheet_name="stacked_long")
    region_crosswalk = pd.read_excel(xlsx_path, sheet_name="region_crosswalk")

    # Audit & National Baseline
    audit, stats, combined, coverage_matrix, nat_long = run_data_audit_and_stats(flemms)
    print(audit.to_string(index=False))
    print(stats.round(2).to_string())
    save_table(stats.reset_index(), "summary_stats_by_year.csv")
    print(combined.round(2).to_string())
    save_table(coverage_matrix, "coverage_matrix.csv")

    print(nat_long["rate"].unstack("indicator")[NAT_IND].round(2).to_string())
    print(nat_long["flag"].unstack("indicator")[NAT_IND].to_string())
    if "age_base" in nat_long.columns:
        print(nat_long["age_base"].unstack("indicator")[NAT_IND].to_string())
    save_table(nat_long.reset_index(), "national_series_2008_2024.csv")

    # Q1
    q1 = analyze_q1_regional_ranking(flemms)
    print(q1.to_string(index=False))
    save_table(q1, "q1_region_ranking_2024.csv")

    # Q2
    q2_nat, q2_reg, gap = analyze_q2_sex_gaps(flemms)
    print(q2_nat[["indicator", "age_group", "Male", "Female", "sex_gap"]].to_string(index=False))
    save_table(q2_nat[["indicator", "age_group", "Male", "Female", "sex_gap"]], "q2_sex_age_national_2024.csv")
    print(q2_reg[["rank", "geography_code", "Male", "Female", "sex_gap", "abs_gap"]].to_string(index=False))
    print(gap.to_string(index=False))
    save_table(gap.rename(columns={y: f"gap_{y}" for y in YEARS}), "q2_region_sex_gap_by_year.csv")

    # Q3.1 & Q3.2
    q3_long, rate_wide, rank_wide, basic_wide = compute_regional_longitudinal_ranks(flemms)
    print("\n=== Q3.1: FUNC_RWCC Rate Wide ===")
    print(rate_wide.to_string())
    print("\n=== Q3.1: FUNC_RWCC Descending Rank Wide ===")
    print(rank_wide.to_string())

    rank_changes = compute_rank_changes(rank_wide)
    print("\n=== Q3.2: Regional Rank Changes ===")
    print(rank_changes.to_string(index=False))

    # Q3.3
    wave_func, summary_func = analyze_bottom5_persistence(flemms, indicator="FUNC_RWCC")
    print("\n=== Q3.3: FUNC_RWCC Bottom-5 Persistence ===")
    print(summary_func[summary_func["bottom5_waves"] > 0].to_string(index=False))
    q3_persistent_lowest = summary_func.assign(
        waves_in_bottom5=summary_func["waves_in_bottom5"].apply(lambda w: "; ".join(str(y) for y in w)),
        lowest_definition="Bottom 5 = n_regions - rank + 1 <= 5",
    )
    save_table(q3_persistent_lowest, "q3_persistent_lowest.csv")

    wave_basic, summary_basic = analyze_bottom5_persistence(flemms, indicator="BASIC_RW")
    print("\n=== Q3.3: BASIC_RW Bottom-5 Persistence ===")
    print(summary_basic[summary_basic["bottom5_waves"] > 0].to_string(index=False))

    # Q3.4
    corr_func, range_func = analyze_rank_stability(flemms, indicator="FUNC_RWCC")
    print("\n=== Q3.4: FUNC_RWCC Descriptive Pairwise Spearman Correlations ===")
    print(corr_func.to_string(index=False))
    save_table(corr_func, "q3_spearman_stability.csv")
    print("\n=== Q3.4: FUNC_RWCC Regional Rank Range ===")
    print(range_func.to_string(index=False))

    _rates = rate_wide.copy()
    _rates.columns = [f"rate_{y}" for y in _rates.columns]
    _ranks = rank_wide.copy()
    _ranks.columns = [f"rank_{y}" for y in _ranks.columns]
    _chg = rank_changes.set_index("geography_code")[
        [c for c in rank_changes.columns if str(c).startswith("change_")]
    ]
    _rng = range_func.set_index("geography_code")[["best_rank", "worst_rank", "rank_range", "waves_ranked"]]
    _b5 = (
        wave_func.assign(is_bottom_5=wave_func["is_bottom5"].where(wave_func["rate"].notna()))
        .pivot(index="geography_code", columns="year", values="is_bottom_5")
        .reindex(columns=YEARS)
        .astype("boolean")
    )
    _b5.columns = [f"is_bottom_5_{y}" for y in _b5.columns]
    q3_rank_by_year = (
        _rates.join(_ranks).reset_index().set_index("geography_code")
        .join(_chg).join(_rng).join(_b5)
        .reset_index()
        .sort_values("rank_2024")
    )
    q3_rank_by_year.insert(
        2, "indicator_tag",
        "FUNC_RWCC (INDICATIVE: 2024 PSA comprehension-assessment revision)",
    )
    save_table(q3_rank_by_year, "q3_rank_by_year.csv")

    corr_basic, _ = analyze_rank_stability(flemms, indicator="BASIC_RW")
    print("\n=== Q3.4: BASIC_RW Descriptive Pairwise Spearman Correlations ===")
    print(corr_basic.to_string(index=False))

    # Q3.5
    rc_func = analyze_regional_rate_changes(flemms, region_crosswalk, indicator="FUNC_RWCC")
    print("\n=== Q3.5: FUNC_RWCC Regional Rate Changes (pp) ===")
    print(rc_func.to_string(index=False))

    rc_basic = analyze_regional_rate_changes(flemms, region_crosswalk, indicator="BASIC_RW")
    print("\n=== Q3.5: BASIC_RW Regional Rate Changes (pp) ===")
    print(rc_basic.to_string(index=False))


if __name__ == "__main__":
    main()