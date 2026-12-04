#!/usr/bin/env python3
"""
Bridge Script: Aggregate 4 Clean FLEMMS Member-Level CSVs into Intermediate Workbooks
Reads:
  - data/processed/flemms_2008_clean.csv
  - data/processed/flemms_2013_clean.csv
  - data/processed/flemms_2019_clean.csv
  - data/processed/flemms_2024_clean.csv

Writes:
  - data/processed/FLEMMS_2008_2013_integrated.xlsx
  - data/processed/FLEMMS_2019_2024_Integrated.xlsx
"""

from __future__ import annotations

import argparse
from pathlib import Path
import numpy as np
import pandas as pd

# Exact geography codes & labels expected by integrated_flemms.py and analysis.py
REG_CODE_MAP: dict[int, str] = {
    1: "R01", 2: "R02", 3: "R03", 4: "R04A", 5: "R05", 6: "R06",
    7: "R07", 8: "R08", 9: "R09", 10: "R10", 11: "R11", 12: "R12",
    13: "NCR", 14: "CAR", 16: "R13", 17: "R04B", 18: "NIR", 19: "ARMM",
}

REG_NAME_MAP: dict[str, str] = {
    "PH": "Philippines",
    "NCR": "National Capital Region (NCR)",
    "CAR": "Cordillera Administrative Region (CAR)",
    "R01": "Region I - Ilocos Region",
    "R02": "Region II - Cagayan Valley",
    "R03": "Region III - Central Luzon",
    "R04A": "Region IV-A - CALABARZON",
    "R04B": "MIMAROPA Region",
    "R05": "Region V - Bicol Region",
    "R06": "Region VI - Western Visayas (Residual)",
    "R07": "Region VII - Central Visayas (Residual)",
    "R08": "Region VIII - Eastern Visayas",
    "R09": "Region IX - Zamboanga Peninsula",
    "R10": "Region X - Northern Mindanao",
    "R11": "Region XI - Davao Region",
    "R12": "Region XII - SOCCSKSARGEN",
    "R13": "Region XIII - Caraga",
    "NIR": "Negros Island Region (NIR)",
    "ARMM": "ARMM / BARMM",
}

LABEL_2008_MAP: dict[str, str] = {
    "PH": "Philippines",
    "NCR": "National Capital Region (NCR)",
    "CAR": "Cordillera Administrative Region (CAR)",
    "R01": "Region I - Ilocos Region",
    "R02": "Region II - Cagayan Valley",
    "R03": "Region III - Central Luzon",
    "R04A": "Region IV-A - CALABARZON",
    "R04B": "MIMAROPA Region",
    "R05": "Region V - Bicol Region",
    "R06": "Region VI - Western Visayas (Residual)",
    "R07": "Region VII - Central Visayas (Residual)",
    "R08": "Region VIII - Eastern Visayas",
    "R09": "Region IX - Zamboanga Peninsula",
    "R10": "Region X - Northern Mindanao",
    "R11": "Region XI - Davao Region",
    "R12": "Region XII - SOCCSKSARGEN",
    "R13": "Region XIII - Caraga",
    "NIR": "Negros Island Region (NIR)",
    "ARMM": "Autonomous Region in Muslim Mindanao (ARMM)",
}

INDICATOR_LABELS: dict[str, str] = {
    "BASIC_RW": "Basic literacy (can read and write a simple message)",
    "FUNC_RWC": "Functional literacy (read, write, compute; Levels 2-4)",
    "FUNC_RWCC": "Functional literacy with comprehension (Levels 3-4 / 2024 revised)",
    "LEVEL_ILLITERATE": "Literacy Level 0 - Illiterate",
    "LEVEL_LOW": "Literacy Level 1 - Can read and write only",
    "LEVEL_UNDET": "Literacy Level - Undetermined",
}

CROSSWALK_NOTES: dict[str, str] = {
    "ARMM": "ARMM in 2008/2013; BARMM in 2019/2024",
    "R08": "Excluded in 2013 due to Typhoon Yolanda",
    "NIR": "Reconstructed for 2008/2013/2019 from provinces 45, 302, 46, 61",
}


def assign_age_group(age: pd.Series, basic_5plus: bool = False) -> pd.Series:
    """Bin exact ages into FLEMMS standard reporting brackets."""
    if basic_5plus:
        bins = [4, 9, 14, 19, 24, 29, 39, 49, 59, 200]
        labels = ["5-9", "10-14", "15-19", "20-24", "25-29", "30-39", "40-49", "50-59", "60+"]
    else:
        bins = [9, 14, 19, 24, 29, 39, 49, 59, 64]
        labels = ["10-14", "15-19", "20-24", "25-29", "30-39", "40-49", "50-59", "60-64"]
    return pd.cut(age, bins=bins, labels=labels, right=True).astype(str).replace("nan", np.nan)


def weighted_slice(
    df: pd.DataFrame,
    val_col: str,
    wt_col: str,
    group_cols: list[str],
) -> pd.DataFrame:
    """Compute weighted population, weighted count, and percentage rate."""
    valid = df[df[val_col].notna() & df[wt_col].notna() & (df[wt_col] > 0)].copy()
    valid["_w_count"] = valid[val_col] * valid[wt_col]
    agg = (
        valid.groupby(group_cols, as_index=False)
        .agg(population=(wt_col, "sum"), count=("_w_count", "sum"))
    )
    agg["rate"] = (agg["count"] / agg["population"]) * 100.0
    return agg


def summarize_wave_0813(df: pd.DataFrame, year: int) -> pd.DataFrame:
    """Produce tidy summary rows for 2008 or 2013 matching FLEMMS_2008_2013_integrated.xlsx."""
    df = df.copy()
    df["geography_code"] = df["reg_harmonized"].map(REG_CODE_MAP)
    df["sex_lbl"] = df["sex"].map({1: "Male", 2: "Female"})
    df["area_lbl"] = df["urbanity"].map({1: "Urban", 2: "Rural"})

    # Official 2008-2019 PSA functional literacy includes Levels 2, 3, and 4 (FUNC_RWC)
    # Level 3-4 comprehension-only threshold is tracked as FUNC_RWCC
    df["func_rwc"] = np.where(
        df["func_literacy_level"].isin([2, 3, 4]),
        1.0,
        np.where(df["func_literacy_level"].isin([0, 1]), 0.0, np.nan),
    )
    df["func_rwcc"] = df["func_literate"].astype(float)

    rows: list[pd.DataFrame] = []

    def add_blocks(sub_df: pd.DataFrame, ind: str, val_col: str, wt_col: str, age_base: str, src: str) -> None:
        # 1. National (PH) & Regional totals (All area, All age_group) by Both / Male / Female
        for geo_col, geo_val in [(None, "PH"), ("geography_code", None)]:
            for sex_mode in ["Both", "BySex"]:
                gcols = ([] if geo_col is None else [geo_col]) + ([] if sex_mode == "Both" else ["sex_lbl"])
                if gcols:
                    res = weighted_slice(sub_df, val_col, wt_col, gcols)
                else:
                    valid = sub_df[sub_df[val_col].notna() & sub_df[wt_col].notna() & (sub_df[wt_col] > 0)]
                    pop = valid[wt_col].sum()
                    cnt = (valid[val_col] * valid[wt_col]).sum()
                    res = pd.DataFrame([{"population": pop, "count": cnt, "rate": cnt / pop * 100.0}])
                res["geography_code"] = res["geography_code"] if geo_col else geo_val
                res["sex"] = res["sex_lbl"] if sex_mode == "BySex" else "Both"
                res["area"] = "All"
                res["age_group"] = "All"
                res["indicator"] = ind
                res["age_base"] = age_base
                res["source"] = src
                rows.append(
                    res[
                        [
                            "indicator", "geography_code", "area", "age_group", "sex",
                            "population", "count", "rate", "age_base", "source",
                        ]
                    ]
                )

        # 2. National Age-Group breakdown (PH only, All area)
        age_col = "age_grp_basic" if ind == "BASIC_RW" else "age_grp_10_64"
        sub_age = sub_df[sub_df[age_col].notna()]
        for sex_mode in ["Both", "BySex"]:
            gcols = [age_col] + ([] if sex_mode == "Both" else ["sex_lbl"])
            res = weighted_slice(sub_age, val_col, wt_col, gcols)
            res["geography_code"] = "PH"
            res["area"] = "All"
            res["age_group"] = res[age_col]
            res["sex"] = res["sex_lbl"] if sex_mode == "BySex" else "Both"
            res["indicator"] = ind
            res["age_base"] = age_base
            res["source"] = src
            rows.append(
                res[
                    [
                        "indicator", "geography_code", "area", "age_group", "sex",
                        "population", "count", "rate", "age_base", "source",
                    ]
                ]
            )

        # 3. 2013 Urban/Rural slice (PH & Regions)
        if year == 2013 and sub_df["area_lbl"].notna().any():
            for geo_col, geo_val in [(None, "PH"), ("geography_code", None)]:
                gcols = ["area_lbl"] if geo_col is None else [geo_col, "area_lbl"]
                res = weighted_slice(sub_df, val_col, wt_col, gcols)
                res["geography_code"] = res["geography_code"] if geo_col else geo_val
                res["area"] = res["area_lbl"]
                res["age_group"] = "All"
                res["sex"] = "Both"
                res["indicator"] = ind
                res["age_base"] = age_base
                res["source"] = src
                rows.append(
                    res[
                        [
                            "indicator", "geography_code", "area", "age_group", "sex",
                            "population", "count", "rate", "age_base", "source",
                        ]
                    ]
                )

    # Basic Literacy (2008: 6+, 2013: 10+)
    min_basic_age = 6 if year == 2008 else 10
    df_basic = df[df["age"] >= min_basic_age].copy()
    if year == 2008:
        bins = [5, 9, 14, 19, 24, 29, 39, 49, 59, 200]
        labels = ["6-9", "10-14", "15-19", "20-24", "25-29", "30-39", "40-49", "50-59", "60+"]
    else:
        bins = [9, 14, 19, 24, 29, 39, 49, 59, 200]
        labels = ["10-14", "15-19", "20-24", "25-29", "30-39", "40-49", "50-59", "60+"]
    df_basic["age_grp_basic"] = pd.cut(df_basic["age"], bins=bins, labels=labels, right=True).astype(str).replace("nan", np.nan)

    add_blocks(df_basic, "BASIC_RW", "basic_literate", "pop_weight", f"{min_basic_age}+", f"PUF_{year}_RT01")

    # Functional Literacy (10-64)
    df_func = df[df["age"].between(10, 64)].copy()
    df_func["age_grp_10_64"] = assign_age_group(df_func["age"], basic_5plus=False)
    add_blocks(df_func, "FUNC_RWC", "func_rwc", "literacy_weight", "10-64", f"PUF_{year}_RT02")
    add_blocks(df_func, "FUNC_RWCC", "func_rwcc", "literacy_weight", "10-64", f"PUF_{year}_RT02")

    out = pd.concat(rows, ignore_index=True)
    # In 2013, regional FUNC_RWCC is omitted to match PSA published 2013 regional series design
    if year == 2013:
        out = out[~((out["indicator"] == "FUNC_RWCC") & (out["geography_code"] != "PH"))].reset_index(drop=True)
    return out


def build_0813_workbook(df_08: pd.DataFrame, df_13: pd.DataFrame, out_path: Path) -> None:
    """Generate FLEMMS_2008_2013_integrated.xlsx with exact sheets expected by integrated_flemms.py."""
    s08 = summarize_wave_0813(df_08, 2008).rename(
        columns={
            "population": "population_2008",
            "count": "count_2008",
            "rate": "rate_2008",
            "age_base": "age_base_2008",
            "source": "source_2008",
        }
    )
    s13 = summarize_wave_0813(df_13, 2013).rename(
        columns={
            "population": "population_2013",
            "count": "count_2013",
            "rate": "rate_2013",
            "age_base": "age_base_2013",
            "source": "source_2013",
        }
    )

    key = ["indicator", "geography_code", "area", "age_group", "sex"]
    merged = pd.merge(s08, s13, on=key, how="outer")
    merged["indicator_label"] = merged["indicator"].map(INDICATOR_LABELS)

    in_08 = merged["rate_2008"].notna()
    in_13 = merged["rate_2013"].notna()
    merged["match_status"] = np.select([in_08 & in_13, in_08], ["both", "2008_only"], default="2013_only")
    merged["unmatched_reason"] = np.where(
        merged["match_status"] == "both",
        "",
        np.where(merged["geography_code"] == "R08", "Region VIII excluded in 2013 (Typhoon Yolanda)", "Wave-specific slice"),
    )

    all_codes = [
        "PH", "NCR", "CAR", "R01", "R02", "R03", "R04A", "R04B", "R05",
        "R06", "R07", "R08", "R09", "R10", "R11", "R12", "R13", "NIR", "ARMM",
    ]
    cw = pd.DataFrame(
        {
            "code": all_codes,
            "name": [REG_NAME_MAP[c] for c in all_codes],
            "label_2008": [LABEL_2008_MAP[c] for c in all_codes],
            "label_2013": [LABEL_2008_MAP[c] for c in all_codes],
            "note": [CROSSWALK_NOTES.get(c, "") for c in all_codes],
        }
    )

    row_counts = pd.DataFrame(
        [
            {"item": "merged total rows", "rows": len(merged)},
            {"item": "2008 rows after cleaning (duplicates removed)", "rows": len(s08)},
            {"item": "2013 rows after age harmonisation", "rows": len(s13)},
        ]
    )

    with pd.ExcelWriter(out_path, engine="openpyxl") as xw:
        merged.to_excel(xw, sheet_name="merged", index=False)
        row_counts.to_excel(xw, sheet_name="row_counts", index=False)
        cw.to_excel(xw, sheet_name="region_crosswalk", index=False)


def summarize_wave_1924(df: pd.DataFrame, year: int) -> pd.DataFrame:
    """Produce tidy summary rows for 2019 or 2024 matching FLEMMS_2019_2024_Integrated.xlsx."""
    df = df.copy()
    df["reg_label"] = df["reg_harmonized"].map(REG_CODE_MAP).map(LABEL_2008_MAP)
    df.loc[df["reg_harmonized"] == 19, "reg_label"] = "Bangsamoro Autonomous Region in Muslim Mindanao (BARMM)"
    df["sex_lbl"] = df["sex"].map({1: "Male", 2: "Female"})

    rows: list[pd.DataFrame] = []

    def add_1924_blocks(sub_df: pd.DataFrame, ind_name: str, val_col: str, wt_col: str, src_tbl: str) -> None:
        # 1. National (PH)
        for sex_mode in ["Both", "BySex"]:
            if sex_mode == "Both":
                valid = sub_df[sub_df[val_col].notna() & sub_df[wt_col].notna() & (sub_df[wt_col] > 0)]
                pop = valid[wt_col].sum()
                cnt = (valid[val_col] * valid[wt_col]).sum()
                res = pd.DataFrame(
                    [
                        {
                            "geo_level": "National",
                            "area": "Philippines",
                            "sex": "Both Sexes",
                            "population": pop,
                            "count": cnt,
                            "rate": cnt / pop * 100.0,
                        }
                    ]
                )
            else:
                res = weighted_slice(sub_df, val_col, wt_col, ["sex_lbl"])
                res["geo_level"] = "National"
                res["area"] = "Philippines"
                res["sex"] = res["sex_lbl"]
            res["indicator"] = ind_name
            res["year"] = year
            res["source_table"] = src_tbl
            rows.append(res[["year", "indicator", "geo_level", "area", "sex", "population", "count", "rate", "source_table"]])

        # 2. Regions
        for sex_mode in ["Both", "BySex"]:
            gcols = ["reg_label"] + ([] if sex_mode == "Both" else ["sex_lbl"])
            res = weighted_slice(sub_df, val_col, wt_col, gcols)
            res["geo_level"] = "Region"
            res["area"] = res["reg_label"]
            res["sex"] = res["sex_lbl"] if sex_mode == "BySex" else "Both Sexes"
            res["indicator"] = ind_name
            res["year"] = year
            res["source_table"] = src_tbl
            rows.append(res[["year", "indicator", "geo_level", "area", "sex", "population", "count", "rate", "source_table"]])

        # 3. Age groups (National PH only)
        age_col = "age_grp_5plus" if ind_name == "basic_5plus" else "age_grp_10_64"
        sub_age = sub_df[sub_df[age_col].notna()]
        for sex_mode in ["Both", "BySex"]:
            gcols = [age_col] + ([] if sex_mode == "Both" else ["sex_lbl"])
            res = weighted_slice(sub_age, val_col, wt_col, gcols)
            res["geo_level"] = "Age group"
            res["area"] = res[age_col].replace({"60+": "60 and over"})
            res["sex"] = res["sex_lbl"] if sex_mode == "BySex" else "Both Sexes"
            res["indicator"] = ind_name
            res["year"] = year
            res["source_table"] = src_tbl
            rows.append(res[["year", "indicator", "geo_level", "area", "sex", "population", "count", "rate", "source_table"]])

    # 1. basic_5plus
    df_b5 = df[df["age"] >= 5].copy()
    df_b5["age_grp_5plus"] = assign_age_group(df_b5["age"], basic_5plus=True)
    add_1924_blocks(df_b5, "basic_5plus", "basic_literate", "pop_weight", f"PUF_{year}_BASIC_5PLUS")

    # 2. basic_10_64 & functional_10_64
    df_1064 = df[df["age"].between(10, 64)].copy()
    df_1064["age_grp_10_64"] = assign_age_group(df_1064["age"], basic_5plus=False)
    add_1924_blocks(df_1064, "basic_10_64", "basic_literate", "pop_weight", f"PUF_{year}_BASIC_10_64")
    add_1924_blocks(df_1064, "functional_10_64", "func_literate", "literacy_weight", f"PUF_{year}_FUNC_10_64")

    return pd.concat(rows, ignore_index=True)


def build_1924_workbook(df_19: pd.DataFrame, df_24: pd.DataFrame, out_path: Path) -> None:
    """Generate FLEMMS_2019_2024_Integrated.xlsx with exact sheets expected by integrated_flemms.py."""
    s19 = summarize_wave_1924(df_19, 2019)
    s24 = summarize_wave_1924(df_24, 2024)
    stacked = pd.concat([s19, s24], ignore_index=True)

    # Note: integrated_flemms.py multiplies pop_2019/pop_2024 and num_2019/num_2024 by 1000.0
    key = ["indicator", "geo_level", "area", "sex"]
    w19 = s19[key + ["population", "count", "rate"]].rename(
        columns={"population": "pop_2019", "count": "num_2019", "rate": "rate_2019"}
    )
    w24 = s24[key + ["population", "count", "rate"]].rename(
        columns={"population": "pop_2024", "count": "num_2024", "rate": "rate_2024"}
    )
    for col in ("pop_2019", "num_2019"):
        w19[col] = w19[col] / 1000.0
    for col in ("pop_2024", "num_2024"):
        w24[col] = w24[col] / 1000.0

    merged_1924 = pd.merge(w19, w24, on=key, how="outer")

    checks = pd.DataFrame(
        [
            {"check": "Merged rows = |2019 keys ∪ 2024 keys|", "expected": len(merged_1924)},
        ]
    )

    with pd.ExcelWriter(out_path, engine="openpyxl") as xw:
        merged_1924.to_excel(xw, sheet_name="Merged_2019_2024", index=False)
        stacked.to_excel(xw, sheet_name="Stacked_Long", index=False)
        checks.to_excel(xw, sheet_name="Checks", index=False)


def main(data_dir: str = "data/processed") -> None:
    base = Path(data_dir)
    required = [
        "flemms_2008_clean.csv",
        "flemms_2013_clean.csv",
        "flemms_2019_clean.csv",
        "flemms_2024_clean.csv",
    ]
    for fname in required:
        if not (base / fname).exists():
            raise FileNotFoundError(f"Missing clean dataset: {base / fname}")

    df_08 = pd.read_csv(base / "flemms_2008_clean.csv", low_memory=False)
    df_13 = pd.read_csv(base / "flemms_2013_clean.csv", low_memory=False)
    df_19 = pd.read_csv(base / "flemms_2019_clean.csv", low_memory=False)
    df_24 = pd.read_csv(base / "flemms_2024_clean.csv", low_memory=False)

    out_0813 = base / "FLEMMS_2008_2013_integrated.xlsx"
    out_1924 = base / "FLEMMS_2019_2024_Integrated.xlsx"

    build_0813_workbook(df_08, df_13, out_0813)
    print(f"Saved {out_0813}")

    build_1924_workbook(df_19, df_24, out_1924)
    print(f"Saved {out_1924}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Aggregate 4 clean FLEMMS CSVs into 2008/2013 and 2019/2024 Excel workbooks.")
    parser.add_argument("--data-dir", default="data/processed", help="Directory containing clean FLEMMS CSVs")
    args = parser.parse_args()
    main(data_dir=args.data_dir)