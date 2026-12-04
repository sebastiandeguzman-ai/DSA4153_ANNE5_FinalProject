"""Pure-pandas data layer for the FLEMMS dashboard (no Streamlit or Plotly imports).

Everything the dashboard shows is read from the analysis tables in outputs/tables/.
Nothing is recomputed here except small presentation measures (changes, KPIs) and the
live data-quality checks. Keeping this layer free of UI code makes it unit-testable.
"""
from __future__ import annotations

import hashlib
import platform
import sys
from datetime import datetime
from importlib import metadata
from pathlib import Path

import numpy as np
import pandas as pd

YEARS = [2008, 2013, 2019, 2024]
BREAK_SEG = (2019, 2024)  # definition reset: PSA Board Resolution No. 13, s. 2024

TABLE_FILES = {
    "q1": "q1_region_ranking_2024.csv",
    "q2_nat": "q2_sex_age_national_2024.csv",
    "q2_gap": "q2_region_sex_gap_by_year.csv",
    "q3": "q3_rank_by_year.csv",
    "nat": "national_series_2008_2024.csv",
}

REGION_NAMES = {
    "NCR": "National Capital Region", "CAR": "Cordillera Administrative Region",
    "R01": "Ilocos Region", "R02": "Cagayan Valley", "R03": "Central Luzon",
    "R04A": "CALABARZON", "R04B": "MIMAROPA", "R05": "Bicol Region",
    "R06": "Western Visayas", "R07": "Central Visayas", "R08": "Eastern Visayas",
    "R09": "Zamboanga Peninsula", "R10": "Northern Mindanao", "R11": "Davao Region",
    "R12": "SOCCSKSARGEN", "R13": "Caraga", "ARMM": "ARMM / BARMM",
    "NIR": "Negros Island Region", "PH": "Philippines",
}


class MissingTablesError(FileNotFoundError):
    """Raised when one or more analysis tables are not in the tables folder."""


def load_tables(tables_dir: str | Path) -> dict[str, pd.DataFrame]:
    d = Path(tables_dir)
    missing = [n for n in TABLE_FILES.values() if not (d / n).exists()]
    if missing:
        raise MissingTablesError(f"Missing analysis table(s) in {d}: {', '.join(missing)}")
    tables = {k: pd.read_csv(d / n) for k, n in TABLE_FILES.items()}
    if "sex" not in tables["nat"].columns:
        tables["nat"] = tables["nat"].assign(sex="Both")
    return tables


def tables_stamp(tables_dir: str | Path) -> float:
    """Latest modification time of the tables (0.0 if none); used as a cache key."""
    d = Path(tables_dir)
    times = [(d / n).stat().st_mtime for n in TABLE_FILES.values() if (d / n).exists()]
    return max(times) if times else 0.0


def geo_col(df: pd.DataFrame) -> str:
    for c in ("region_code", "geography_code"):
        if c in df.columns:
            return c
    raise KeyError("Expected a 'region_code' or 'geography_code' column.")


def region_label(code: str) -> str:
    return f"{code} - {REGION_NAMES[code]}" if code in REGION_NAMES else str(code)


def regional_long(q3: pd.DataFrame) -> pd.DataFrame:
    """Wide q3 (rate_YYYY / rank_YYYY columns) -> long frame: region, year, rate, rank."""
    geo = geo_col(q3)
    parts = []
    for y in YEARS:
        rc, kc = f"rate_{y}", f"rank_{y}"
        if rc not in q3.columns:
            continue
        part = pd.DataFrame({"region": q3[geo].to_numpy(), "year": y, "rate": q3[rc].to_numpy(float)})
        part["rank"] = q3[kc].to_numpy(float) if kc in q3.columns else np.nan
        parts.append(part)
    if not parts:
        raise KeyError("q3 table has no rate_YYYY columns.")
    return pd.concat(parts, ignore_index=True)


def national_value(nat: pd.DataFrame, indicator: str, sex: str, year: int) -> float:
    m = nat[(nat["indicator"] == indicator) & (nat["sex"] == sex) & (nat["year"] == year)]
    return float(m["rate"].iloc[0]) if len(m) else float("nan")


def regional_changes(long_df: pd.DataFrame) -> pd.DataFrame:
    """Per-region change: 2008->2019 (comparable definition) and 2019->2024 (indicative)."""
    wide = long_df.pivot(index="region", columns="year", values="rate")
    out = pd.DataFrame(index=wide.index)
    for y in YEARS:
        out[f"{y}"] = wide[y] if y in wide.columns else np.nan
    out["change_2008_2019"] = out["2019"] - out["2008"]
    out["change_2019_2024"] = out["2024"] - out["2019"]
    return out.reset_index().rename(columns={"region": "Region"})


def kpis(tables: dict[str, pd.DataFrame], indicator: str = "FUNC_RWCC") -> dict:
    nat, long_df = tables["nat"], regional_long(tables["q3"])
    r24 = long_df[(long_df["year"] == 2024)].dropna(subset=["rate"]).sort_values("rate", ascending=False)
    nat24 = national_value(nat, indicator, "Both", 2024)
    nat19 = national_value(nat, indicator, "Both", 2019)
    gap = national_value(nat, indicator, "Male", 2024) - national_value(nat, indicator, "Female", 2024)
    out = {"national_2024": nat24, "national_2019": nat19, "change_pp": nat24 - nat19,
           "national_gap_pp": gap, "n_regions_2024": int(len(r24))}
    if len(r24):
        top, bot = r24.iloc[0], r24.iloc[-1]
        out.update(top=(str(top["region"]), float(top["rate"])), bottom=(str(bot["region"]), float(bot["rate"])),
                   spread_pp=float(top["rate"] - bot["rate"]))
    else:
        out.update(top=("n/a", float("nan")), bottom=("n/a", float("nan")), spread_pp=float("nan"))
    return out


def quality_checks(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Live checks on the tables the dashboard is showing. Result: PASS / FAIL / INFO."""
    rows: list[tuple[str, str, str]] = []
    q3, nat, q2n, gap = tables["q3"], tables["nat"], tables["q2_nat"], tables["q2_gap"]

    rate_cols = [c for c in q3.columns if c.startswith("rate_")]
    vals = np.concatenate([q3[rate_cols].to_numpy(float).ravel(), nat["rate"].to_numpy(float),
                           q2n[[c for c in ("Male", "Female") if c in q2n.columns]].to_numpy(float).ravel()])
    vals = vals[~np.isnan(vals)]
    ok = bool(len(vals)) and vals.min() >= 0 and vals.max() <= 100
    rows.append(("All rates lie in [0, 100]", "PASS" if ok else "FAIL",
                 f"min {vals.min():.2f}, max {vals.max():.2f}" if len(vals) else "no values"))

    gcol = [c for c in gap.columns if c.startswith("gap")]
    if gcol:
        g = gap[gcol[0]].dropna().to_numpy(float)
        rows.append(("Sex gaps lie in [-100, 100] pp", "PASS" if len(g) and abs(g).max() <= 100 else "FAIL",
                     f"max |gap| {abs(g).max():.2f} pp" if len(g) else "no values"))

    rows.append(("Survey years present in national series",
                 "PASS" if set(YEARS) <= set(nat["year"].unique()) else "FAIL",
                 f"found {sorted(nat['year'].unique().tolist())}"))
    dups = int(nat.duplicated(["indicator", "sex", "year"]).sum())
    rows.append(("No duplicate (indicator, sex, year) keys", "PASS" if dups == 0 else "FAIL", f"{dups} duplicates"))
    geo = geo_col(q3)
    dreg = int(q3[geo].duplicated().sum())
    rows.append(("Each region appears once in the ranking table", "PASS" if dreg == 0 else "FAIL",
                 f"{q3[geo].nunique()} regions, {dreg} duplicates"))

    bad = []
    for y in YEARS:
        rc, kc = f"rate_{y}", f"rank_{y}"
        if rc in q3.columns and kc in q3.columns:
            m = q3[rc].notna()
            exp = q3[rc].rank(ascending=False, method="min")
            if not np.allclose(exp[m].to_numpy(float), q3.loc[m, kc].to_numpy(float)):
                bad.append(y)
    rows.append(("Ranks match competition ranking (method='min')", "PASS" if not bad else "FAIL",
                 "all years agree" if not bad else f"mismatch in {bad}"))

    q1 = tables["q1"]
    if "FUNC_RWCC" in q1.columns and "rate_2024" in q3.columns:
        a = q1.set_index(geo_col(q1))["FUNC_RWCC"]
        b = q3.set_index(geo)["rate_2024"]
        common = a.index.intersection(b.index)
        agree = bool(len(common)) and np.allclose(a[common].to_numpy(float), b[common].to_numpy(float), equal_nan=True)
        rows.append(("Q1 table agrees with Q3 table for 2024", "PASS" if agree else "FAIL", f"{len(common)} regions compared"))

    miss = {y: int(q3[f"rate_{y}"].isna().sum()) for y in YEARS if f"rate_{y}" in q3.columns}
    rows.append(("Regions with no rate, by year (documented gaps)", "INFO",
                 "; ".join(f"{y}: {n}" for y, n in miss.items())))
    return pd.DataFrame(rows, columns=["Check", "Result", "Detail"])


def file_inventory(tables_dir: str | Path) -> pd.DataFrame:
    d, rows = Path(tables_dir), []
    for name in TABLE_FILES.values():
        p = d / name
        if not p.exists():
            rows.append((name, None, None, "missing", ""))
            continue
        df = pd.read_csv(p)
        digest = hashlib.sha256(p.read_bytes()).hexdigest()[:12]
        rows.append((name, len(df), df.shape[1], digest, datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y-%m-%d %H:%M")))
    return pd.DataFrame(rows, columns=["File", "Rows", "Columns", "SHA-256 (first 12)", "Modified"])


def env_versions() -> dict[str, str]:
    out = {"Python": sys.version.split()[0], "Platform": platform.platform()}
    for pkg in ("pandas", "numpy", "matplotlib", "plotly", "streamlit", "pytest"):
        try:
            out[pkg] = metadata.version(pkg)
        except metadata.PackageNotFoundError:
            out[pkg] = "not installed"
    return out


def read_text_if_exists(path: str | Path, max_chars: int = 6000) -> str | None:
    p = Path(path)
    if not p.exists():
        return None
    text = p.read_text(encoding="utf-8", errors="replace")
    return text if len(text) <= max_chars else text[:max_chars] + "\n... (truncated)"
