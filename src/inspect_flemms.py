"""
===============================================================================
Title: FLEMMS 2019 & 2024 Raw Data Inspection and Validation
Description: Exploratory inspection script to audit sheet structures, column
             headers, and initial data quality for the FLEMMS survey datasets.
Project: DSA4153 Final Project
===============================================================================
"""

import pandas as pd

import config


def inspect_sheet_numbers(file_path, workbook_label):
    excel_file = pd.ExcelFile(file_path)

    print(f"\n{'=' * 50}")
    print(f"      {workbook_label} WORKBOOK INSPECTION")
    print(f"{'=' * 50}")

    for sheet in excel_file.sheet_names:
        # Raw grid with no header row consumed
        df_raw = excel_file.parse(sheet, header=None)

        # "List of Tables" starts at row 1; statistical sheets skip top 4 title rows
        header_offset = 0 if sheet == "List of Tables" else 4
        df_data = df_raw.iloc[header_offset:]

        raw_rows, raw_cols = df_raw.shape
        raw_nans = df_raw.isna().sum().sum()
        raw_blank_r = df_raw.isna().all(axis=1).sum()
        raw_blank_c = df_raw.isna().all(axis=0).sum()

        data_rows, data_cols = df_data.shape
        data_nans = df_data.isna().sum().sum()
        data_blank_r = df_data.isna().all(axis=1).sum()
        data_blank_c = df_data.isna().all(axis=0).sum()

        print(f"Sheet: {sheet}")
        print(
            f"  - Total Grid    : {raw_rows} rows x {raw_cols} cols | Total NaNs: {raw_nans} | Blank Rows: {raw_blank_r} | Blank Cols: {raw_blank_c}"
        )
        print(
            f"  - Data Section  : {data_rows} rows x {data_cols} cols | Data NaNs : {data_nans} | Blank Rows: {data_blank_r} | Blank Cols: {data_blank_c}\n"
        )


def main():
    inspect_sheet_numbers(config.FLEMMS_2019_XLSX, "2019 FLEMMS")
    inspect_sheet_numbers(config.FLEMMS_2024_XLSX, "2024 FLEMMS")


if __name__ == "__main__":
    main()