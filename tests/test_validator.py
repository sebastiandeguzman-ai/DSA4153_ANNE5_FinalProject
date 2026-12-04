import logging
import re

import numpy as np
import pandas as pd
import pytest

from src.validator import (
    DomainValidationError,
    IntegrityValidationError,
    NIRHarmonizationError,
    SchemaValidationError,
    _make_valid_sample_df,
    validate_literacy_consistency,
    validate_nir_harmonization,
    validate_primary_keys,
    validate_schema,
    validate_value_domains,
    validate_wave_dataset,
)

@pytest.fixture
def valid_df():
    """Valid 3-row sample for survey year 2024."""
    return _make_valid_sample_df(2024)

# Normal case
def test_valid_sample_passes_all_checks(valid_df):
    validate_schema(valid_df)
    validate_primary_keys(valid_df, 2024)
    validate_value_domains(valid_df)
    assert validate_nir_harmonization(valid_df) == {"Negros Occidental": 1, "Negros Oriental": 1}
    assert validate_literacy_consistency(valid_df, strict=True) == []

#-errorss--
# SchemaValidationError
def test_schema_missing_column(valid_df):
    bad_df = valid_df.drop(columns=["is_nir"])
    with pytest.raises(SchemaValidationError, match=re.escape("Missing=['is_nir']")):
        validate_schema(bad_df)


def test_schema_wrong_column_order(valid_df):
    cols = list(valid_df.columns)
    cols[0], cols[1] = cols[1], cols[0]
    with pytest.raises(SchemaValidationError, match="OrderMatch=False"):
        validate_schema(valid_df[cols])

#IntegrityValidationError
def test_integrity_duplicate_key(valid_df):
    dup_df = pd.concat([valid_df, valid_df.iloc[[0]]], ignore_index=True)
    with pytest.raises(IntegrityValidationError, match="Found 1 duplicate records"):
        validate_primary_keys(dup_df, 2024)


def test_integrity_wrong_year(valid_df):
    with pytest.raises(IntegrityValidationError, match=re.escape("Expected survey_year=[2019], found [2024]")):
        validate_primary_keys(valid_df, 2019)


def test_integrity_empty_dataframe(valid_df):
    with pytest.raises(IntegrityValidationError, match="Dataset is empty"):
        validate_schema(valid_df.iloc[0:0])

# DomainValidationError
def test_domain_zero_pop_weight(valid_df):
    valid_df.loc[1, "pop_weight"] = 0.0
    with pytest.raises(DomainValidationError, match="non-positive pop_weight"):
        validate_value_domains(valid_df)


def test_domain_invalid_sex_code(valid_df):
    valid_df.loc[0, "sex"] = 3
    with pytest.raises(DomainValidationError, match="Invalid sex codes found"):
        validate_value_domains(valid_df)


@pytest.mark.parametrize("age", [0, 120])
def test_domain_age_limits_are_valid(valid_df, age):
    valid_df.loc[0, "age"] = age
    validate_value_domains(valid_df)


def test_domain_strict_literacy_2013(valid_df):
    df_2013 = _make_valid_sample_df(2013)
    with pytest.raises(DomainValidationError, match="Strict literacy validation failed"):
        validate_literacy_consistency(df_2013, strict=True)

# NIRHarmonizationError
def test_nir_province_not_flagged(valid_df):
    valid_df.loc[0, ["reg_harmonized", "is_nir"]] = [6, 0]
    with pytest.raises(NIRHarmonizationError, match=re.escape("Mismatch (1 rows) between prov_code and is_nir flag")):
        validate_nir_harmonization(valid_df)


def test_nir_missing_province_name(valid_df):
    valid_df.loc[0, "nir_prov_name"] = np.nan
    with pytest.raises(NIRHarmonizationError, match="Missing nir_prov_name"):
        validate_nir_harmonization(valid_df)


def test_nir_no_nir_rows_gives_empty_result(valid_df):
    assert validate_nir_harmonization(valid_df.iloc[[2]]) == {}

#Logging with caplog --
# validate_wave_dataset reads a CSV, so tests save sample to tmp_path first
def test_logs_pass_message(valid_df, tmp_path, caplog):
    csv_path = tmp_path / "flemms_2024_clean.csv"
    valid_df.to_csv(csv_path, index=False)

    with caplog.at_level(logging.INFO, logger="src.validator"):
        validate_wave_dataset(csv_path, expected_year=2024)

    assert "PASS | flemms_2024_clean.csv | rows=3" in caplog.text


def test_logs_literacy_warning(tmp_path, caplog):
    csv_path = tmp_path / "flemms_2013_clean.csv"
    _make_valid_sample_df(2013).to_csv(csv_path, index=False)

    with caplog.at_level(logging.WARNING, logger="src.validator"):
        validate_wave_dataset(csv_path, expected_year=2013, strict=False)

    assert "[2013] 1 rows have func_literacy_level==2" in caplog.text

def test_logs_error_when_validation_fails(valid_df, tmp_path, caplog):
    csv_path = tmp_path / "flemms_2024_clean.csv"
    valid_df.drop(columns=["is_nir"]).to_csv(csv_path, index=False)

    with caplog.at_level(logging.ERROR, logger="src.validator"):
        with pytest.raises(SchemaValidationError):
            validate_wave_dataset(csv_path, expected_year=2024)

    assert "Schema mismatch" in caplog.text