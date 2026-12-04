# Data Documentation: PSA FLEMMS (2008, 2013, 2019, and 2024)

## 1. Data Sources & Access Dates
- **Primary Agency:** Philippine Statistics Authority (PSA)
- **Survey Series:** Functional Literacy, Education and Mass Media Survey (FLEMMS) Public Use Files (PUFs)
- **Access Portal:** PSA Data Archive / OpenSTAT (`https://psa.gov.ph/statistics/education-mass-media/index`)
- **Access & Acquisition Window:** October–November 2026 (pipeline validation executed December 4, 2026)
- **Raw Data Snapshot (Uncompressed Sizes & Record Counts):**

| Survey Wave | Raw PUF CSV Files (`data/raw/`) | Combined Raw Size | Cleaned Member Rows (`data/processed/`) |
| :--- | :--- | ---: | ---: |
| **2008** | `RT01 - All Members.CSV` (13.3 MB), `RT02 - 10-64 Years Old.CSV` (14.5 MB) | 27.8 MB | 95,126 |
| **2013** | `UrbanRural RT01 - Household Members.CSV` (17.6 MB), `RT02 - Individual.CSV` (17.2 MB) | 34.8 MB | 94,450 |
| **2019** | `DEMOGRAPHIC CHARACTERISTICS.CSV` (48.3 MB), `HOUSEHOLD NAME.CSV` (32.8 MB), `HOUSEHOLD RECORD.CSV` (3.1 MB), `HOUSING CHARACTERISTICS.CSV` (7.9 MB) | 92.1 MB | 169,923 |
| **2024** | `Volume1 - HOUSEHOLD.CSV` (8.2 MB), `MEMBER.CSV` (92.4 MB), `RTF1.CSV` (27.5 MB), `RTF2.CSV` (56.2 MB) | 184.2 MB | 650,424 |
| **Total** | **12 Raw CSV Files** | **338.9 MB** | **1,009,923** |

*(Note: Because raw PSA PUFs are large and subject to PSA terms of use, they are omitted from Git tracking via `.gitignore`. A full reproducible snapshot of all 4 cleaned wave CSVs and the consolidated multi-sheet workbook `FLEMMS_2008-2024_integrated.xlsx` is stored in `data/processed/`.)*

---

## 2. Data Dictionary

### A. Harmonized Member-Level Schema (`data/processed/flemms_YYYY_clean.csv` — 22 Columns)
| Column Name | Data Type | Allowed Values / Range | Description |
| :--- | :--- | :--- | :--- |
| `survey_year` | `int64` | `{2008, 2013, 2019, 2024}` | FLEMMS survey round year. |
| `reg_orig` | `int64` | `1–19` (excl. 15) | Original PSGC region code recorded in the raw survey wave. |
| `reg_harmonized` | `int64` | `1–19` (excl. 15) | Standardized 18-region code with NIR assigned to `18`. |
| `reg_name` | `string` | Canonical region labels | Standardized region name (e.g., `Negros Island Region (NIR)`). |
| `is_nir` | `int64` | `{0, 1}` | Indicator (`1` if province/HUC belongs to NIR: codes `45, 302, 46, 61`). |
| `prov_code` | `int64` | PSGC province/HUC code | Province or Highly Urbanized City (HUC) geographic identifier. |
| `nir_prov_name` | `string` | Province/HUC name or `NaN` | Specific NIR constituent name (`Negros Occidental`, `City of Bacolod (HUC)`, `Negros Oriental`, `Siquijor`). |
| `urbanity` | `int64` | `{1, 2}` | Urban/rural classification (`1 = Urban`, `2 = Rural`). |
| `psu` | `int64` | Positive integer | Primary Sampling Unit identifier. |
| `hh_id` | `string` | Unique household key | Composite household identifier within survey year. |
| `line_no` | `int64` | Positive integer | Household member line number (`(hh_id, line_no)` forms primary key). |
| `sex` | `int64` | `{1, 2}` | Biological sex (`1 = Male`, `2 = Female`). |
| `age` | `int64` | `0–120` | Completed age in years at time of survey. |
| `highest_grade` | `float64` | PSA education codes | Highest educational attainment / grade completed. |
| `attending_school` | `float64` | `{0, 1}` or `NaN` | Current school attendance flag. |
| `employed` | `float64` | `{0, 1}` or `NaN` | Employment status indicator. |
| `basic_literate` | `float64` | `{0, 1}` or `NaN` | Basic literacy (`1` = can read and write a simple message in any language). |
| `func_literacy_level` | `float64` | `{1, 2, 3, 4}` or `NaN` | PSA functional literacy skill level (`1`=Illiterate, `2`=Low/Basic, `3`=Moderate, `4`=High). |
| `func_literate` | `float64` | `{0, 1}` or `NaN` | Binary functional literacy indicator (`1` = functionally literate). |
| `hh_electricity` | `float64` | `{0, 1}` or `NaN` | Household access to electricity indicator. |
| `pop_weight` | `float64` | `> 0` | Survey expansion weight for total population estimates. |
| `literacy_weight` | `float64` | `> 0` or `NaN` | Survey expansion weight for assessed functional literacy sample (ages 10–64). |

### B. Consolidated Longitudinal Workbook (`data/processed/FLEMMS_2008-2024_integrated.xlsx`)
Contains 8 sheets (`README`, `consolidated_merged` [402 data rows], `stacked_long` [993 data rows], `unmatched_records` [297 rows], `unmatched_summary`, `row_counts`, `checks`, `region_crosswalk`):
- **`indicator`**:
  - `FUNC_RWCC`: Functional literacy (Read, Write, Compute, and Comprehend), ages `10–64` (Primary indicator).
  - `FUNC_RWC`: Functional literacy (Read, Write, and Compute), ages `10–64` (2008/2013 bridge indicator).
  - `BASIC_RW`: Basic literacy (Read and Write a simple message), published age base (`6+` in 2008, `10+` in 2013, `5+` in 2019/2024).
  - `BASIC_RW_10_64`: Basic literacy restricted to ages `10–64` (harmonized 2019 vs. 2024 reference).
- **`geography_code`**: `PH` (Philippines) plus 18 canonical regional codes (`NCR`, `CAR`, `R01`–`R03`, `R04A`, `R04B`, `R05`–`R13`, `NIR`, `ARMM`).
- **`area`**, **`age_group`**, **`sex`**: Slice dimensions (`All`, `Urban`, `Rural`; `All`, `5-9`, `6-9`, `10-14`, `15-19`, `20-24`, `25-29`, `30-39`, `40-49`, `50-59`, `60-64`, `60+`; `Both`, `Male`, `Female`).
- **`population`**, **`count`**, **`rate`**: Weighted denominator, weighted literate numerator, and percentage rate (`count / population * 100`).

---

## 3. Quality & Integration Audit Summary
1. **Schema & Primary Key Integrity (`outputs/flemms_validation_checks.csv`):** All 4 cleaned datasets passed exact 22-column schema parity, zero duplicate `(hh_id, line_no)` primary keys, and strictly positive `pop_weight` across all 1,009,923 member records.
2. **Functional Literacy Level-2 Coding Alignment (`outputs/mistyped_or_missing_cells.csv`):** In raw 2008 and 2013 PUFs, respondents at `func_literacy_level == 2` were initially flagged `0` in binary fields despite PSA's 2008–2019 official definition grouping Levels 2, 3, and 4 as functionally literate. Stage 1 realigned **10,401 rows** (2008) and **10,523 rows** (2013), achieving exact reconciliation with published PSA benchmarks (`86.43%` vs. `86.4%` in 2008; `90.30%` vs. `90.3%` in 2013).
3. **2019 Undetermined Code 9 Handling:** 2,879 rows in 2019 with `func_literacy_level == 9` (Undetermined) were mapped to `NaN` in `func_literacy_level` while preserving valid `func_literate` flags.
4. **Integration Reconciliation (`checks` sheet):** All 20 automated integration assertions passed (`stacked_long = 993` rows = `246 + 255 + 246 + 246`; `consolidated_merged = 402` unique keys = `318 + 246 - 162` overlapping keys; maximum floating-point rate discrepancy `4.26e-14` percentage points).