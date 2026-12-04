"""Unit tests for app/data_layer.py (normal, edge and invalid inputs)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import data_layer as dl  # noqa: E402

REGS = ["NCR", "CAR", "R08", "R09", "ARMM", "NIR"]


@pytest.fixture
def tables():
    rate24 = [90.0, 85.0, 80.0, 75.0, 75.0, 70.0]
    q3 = pd.DataFrame({"region_code": REGS})
    for y, off in zip(dl.YEARS, (-3, -2, -1, 0)):
        q3[f"rate_{y}"] = np.array(rate24) + off
    q3.loc[q3.region_code == "R08", "rate_2013"] = np.nan
    q3.loc[q3.region_code == "NIR", ["rate_2008", "rate_2013", "rate_2019"]] = np.nan
    for y in dl.YEARS:
        q3[f"rank_{y}"] = q3[f"rate_{y}"].rank(ascending=False, method="min")
    nat = pd.DataFrame([{"indicator": "FUNC_RWCC", "sex": s, "year": y, "rate": 80 + o + i}
                        for s, o in (("Both", 0), ("Male", -1), ("Female", 1)) for i, y in enumerate(dl.YEARS)])
    q2n = pd.DataFrame({"indicator": ["FUNC_RWCC"] * 2, "age_group": ["10-14", "15-19"], "Male": [80.0, 85.0], "Female": [82.0, 88.0]})
    gap = pd.DataFrame({"geography_code": REGS + ["PH"], "gap_2024": [-1.0, -2.0, -0.5, 1.0, 2.0, -1.5, -1.2]})
    q1 = pd.DataFrame({"geography_code": REGS, "FUNC_RWCC": rate24})
    return {"q1": q1, "q2_nat": q2n, "q2_gap": gap, "q3": q3, "nat": nat}


def _write(tables, d):
    for k, name in dl.TABLE_FILES.items():
        tables[k].to_csv(Path(d) / name, index=False)


def test_load_tables_roundtrip(tables, tmp_path):
    _write(tables, tmp_path)
    loaded = dl.load_tables(tmp_path)
    assert set(loaded) == set(dl.TABLE_FILES) and len(loaded["q3"]) == len(REGS)


def test_load_tables_missing_file_names_it(tables, tmp_path):
    _write(tables, tmp_path)
    (tmp_path / dl.TABLE_FILES["q3"]).unlink()
    with pytest.raises(dl.MissingTablesError, match="q3_rank_by_year.csv"):
        dl.load_tables(tmp_path)


def test_load_tables_adds_sex_when_absent(tables, tmp_path):
    tables["nat"] = tables["nat"][tables["nat"].sex == "Both"].drop(columns="sex")
    _write(tables, tmp_path)
    assert set(dl.load_tables(tmp_path)["nat"]["sex"]) == {"Both"}


def test_regional_long_shape_and_nan(tables):
    rl = dl.regional_long(tables["q3"])
    assert len(rl) == len(REGS) * 4
    assert np.isnan(rl[(rl.region == "R08") & (rl.year == 2013)]["rate"].iloc[0])


def test_regional_long_requires_rate_columns():
    with pytest.raises(KeyError):
        dl.regional_long(pd.DataFrame({"region_code": ["NCR"]}))


def test_geo_col_invalid():
    with pytest.raises(KeyError):
        dl.geo_col(pd.DataFrame({"x": [1]}))


def test_kpis_values(tables):
    k = dl.kpis(tables)
    assert k["top"] == ("NCR", 90.0) and k["bottom"] == ("NIR", 70.0)
    assert k["spread_pp"] == pytest.approx(20.0)
    assert k["national_gap_pp"] == pytest.approx(-2.0)  # Male 79+3 vs Female 81+3 -> -2
    assert k["n_regions_2024"] == len(REGS)


def test_regional_changes_columns_and_sign(tables):
    ch = dl.regional_changes(dl.regional_long(tables["q3"]))
    ncr = ch[ch.Region == "NCR"].iloc[0]
    assert ncr["change_2008_2019"] == pytest.approx(2.0) and ncr["change_2019_2024"] == pytest.approx(1.0)


def test_quality_checks_all_pass(tables):
    qc = dl.quality_checks(tables)
    assert "FAIL" not in set(qc["Result"]) and "INFO" in set(qc["Result"])


def test_quality_checks_catch_bad_rate(tables):
    tables["q3"].loc[0, "rate_2024"] = 100.5
    qc = dl.quality_checks(tables)
    assert qc.loc[qc.Check.str.startswith("All rates"), "Result"].iloc[0] == "FAIL"


def test_quality_checks_catch_rank_mismatch(tables):
    tables["q3"].loc[0, "rank_2024"] = 5.0
    qc = dl.quality_checks(tables)
    assert qc.loc[qc.Check.str.startswith("Ranks match"), "Result"].iloc[0] == "FAIL"


def test_quality_checks_catch_duplicate_national_keys(tables):
    tables["nat"] = pd.concat([tables["nat"], tables["nat"].iloc[[0]]], ignore_index=True)
    qc = dl.quality_checks(tables)
    assert qc.loc[qc.Check.str.startswith("No duplicate"), "Result"].iloc[0] == "FAIL"


def test_file_inventory_flags_missing(tables, tmp_path):
    _write(tables, tmp_path)
    (tmp_path / dl.TABLE_FILES["q1"]).unlink()
    inv = dl.file_inventory(tmp_path).set_index("File")
    assert inv.loc[dl.TABLE_FILES["q1"], "SHA-256 (first 12)"] == "missing"
    assert inv.loc[dl.TABLE_FILES["q3"], "Rows"] == len(REGS)


def test_checksum_changes_when_file_changes(tables, tmp_path):
    _write(tables, tmp_path)
    before = dl.file_inventory(tmp_path).set_index("File").loc[dl.TABLE_FILES["q3"], "SHA-256 (first 12)"]
    tables["q3"].loc[0, "rate_2024"] += 0.1
    _write(tables, tmp_path)
    after = dl.file_inventory(tmp_path).set_index("File").loc[dl.TABLE_FILES["q3"], "SHA-256 (first 12)"]
    assert before != after


def test_read_text_if_exists(tmp_path):
    assert dl.read_text_if_exists(tmp_path / "nope.txt") is None
    p = tmp_path / "t.txt"
    p.write_text("x" * 50)
    assert dl.read_text_if_exists(p, max_chars=10).endswith("(truncated)")


def test_env_versions_has_python():
    assert dl.env_versions()["Python"].count(".") >= 1


def test_region_label_fallback():
    assert dl.region_label("NCR").startswith("NCR - ") and dl.region_label("ZZZ") == "ZZZ"
