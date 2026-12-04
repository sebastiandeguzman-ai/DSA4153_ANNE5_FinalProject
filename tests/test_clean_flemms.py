import numpy as np
import pandas as pd
import pytest

from clean_flemms import harmonize_region_and_nir, read_csv_checked, to_clean_numeric


# ---------------- to_clean_numeric ----------------
def test_to_clean_numeric_converts_strings_and_strips_whitespace():
    out = to_clean_numeric(pd.Series(["1", "2.5", " 3 "]))
    assert out.tolist() == [1.0, 2.5, 3.0]


def test_to_clean_numeric_blank_and_invalid_become_nan():
    out = to_clean_numeric(pd.Series(["", "nan", "None", None, "abc", "4"]))
    assert out.isna().sum() == 5
    assert out.iloc[-1] == 4.0


def test_to_clean_numeric_na_codes_become_nan():
    out = to_clean_numeric(pd.Series(["1", "9", "2"]), na_codes={9})
    pd.testing.assert_series_equal(out, pd.Series([1.0, np.nan, 2.0]))


def test_to_clean_numeric_keeps_code_when_not_listed():
    assert to_clean_numeric(pd.Series(["9"])).iloc[0] == 9.0


# ---------------- read_csv_checked ----------------
def test_read_csv_checked_reads_valid_file(tmp_path):
    p = tmp_path / "ok.csv"
    p.write_text("region,nir\n1,10\n2,20\n")
    df = read_csv_checked(p, required_cols=["region", "nir"])
    assert list(df.columns) == ["region", "nir"]
    assert len(df) == 2


def test_read_csv_checked_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        read_csv_checked(tmp_path / "nope.csv", required_cols=["a"])


def test_read_csv_checked_empty_file(tmp_path):
    p = tmp_path / "empty.csv"
    p.write_text("region,nir\n")          # header only
    with pytest.raises(ValueError, match="empty"):
        read_csv_checked(p, required_cols=["region"])


def test_read_csv_checked_missing_columns(tmp_path):
    p = tmp_path / "bad.csv"
    p.write_text("foo,bar\n1,2\n")
    with pytest.raises(KeyError, match="missing required columns"):
        read_csv_checked(p, required_cols=["region", "nir"])


def test_read_csv_checked_passes_kwargs(tmp_path):
    p = tmp_path / "semi.csv"
    p.write_text("a;b\n1;2\n")
    df = read_csv_checked(p, required_cols=["a", "b"], sep=";")
    assert df.loc[0, "b"] == 2


# ---------------- harmonize_region_and_nir ----------------
def test_harmonize_nir_provinces_become_region_18():
    reg = pd.Series([6, 7, 7, 7])
    prov = pd.Series([45, 302, 46, 61])
    out = harmonize_region_and_nir(reg, prov)
    assert (out["reg_harmonized"] == 18).all()
    assert (out["is_nir"] == 1).all()
    assert out["reg_name"].iloc[0] == "Negros Island Region (NIR)"
    assert out["nir_prov_name"].iloc[1] == "City of Bacolod (HUC)"


def test_harmonize_legacy_region_codes():
    out = harmonize_region_and_nir(pd.Series([41, 42, 15]), pd.Series([10, 10, 10]))
    assert out["reg_harmonized"].tolist() == [4, 17, 19]
    assert (out["is_nir"] == 0).all()


def test_harmonize_leaves_other_regions_unchanged():
    out = harmonize_region_and_nir(pd.Series([1, 13]), pd.Series([1, 1]))
    assert out["reg_harmonized"].tolist() == [1, 13]
    assert out["nir_prov_name"].isna().all()


def test_harmonize_keeps_missing_region_as_na():
    out = harmonize_region_and_nir(pd.Series([np.nan]), pd.Series([np.nan]))
    assert out["reg_harmonized"].isna().all()
    assert out["is_nir"].iloc[0] == 0


def test_harmonize_preserves_index_and_columns():
    reg = pd.Series([1, 2], index=[10, 11])
    out = harmonize_region_and_nir(reg, pd.Series([1, 1], index=[10, 11]))
    assert out.index.tolist() == [10, 11]
    assert list(out.columns) == [
        "reg_orig", "reg_harmonized", "reg_name", "is_nir", "prov_code", "nir_prov_name",
    ]


def test_harmonize_does_not_mutate_inputs():
    reg, prov = pd.Series([41, 6]), pd.Series([10, 45])
    reg_before, prov_before = reg.copy(), prov.copy()
    harmonize_region_and_nir(reg, prov)
    pd.testing.assert_series_equal(reg, reg_before)
    pd.testing.assert_series_equal(prov, prov_before)