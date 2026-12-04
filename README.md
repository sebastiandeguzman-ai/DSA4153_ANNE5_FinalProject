# DSA4153_ANNE5_FinalProject
DSA4153 Final Project: A reproducible Python workflow for acquiring, cleaning, integrating, analyzing, and visualizing Philippine-context datasets.

# Functional Literacy of Filipinos by Region, Sex, and Age Group: A 2008, 2013, 2019, and 2024 Comparison

## Study Group & Repository Info
- **Study Group:** ANNE5 (Course: DSA4153)
- **Repository URL:** https://github.com/sebastiandeguzman-ai/DSA4153_ANNE5_FinalProject
- **Final Commit Hash:** [`<REPLACE_WITH_git_rev-parse_HEAD_AFTER_FINAL_PUSH>`](https://github.com/sebastiandeguzman-ai/DSA4153_ANNE5_FinalProject/commit/fe83bc2e0ab96ba66c0bfdfd56b59efd5ffdcad8#diff-c833e08466edbfc7cbfca0935f56f7b2bf7334ed018978b30628c9e9236a544c)

## Overview
While national literacy statistics often present a single unified figure for the Philippines, this broad metric obscures critical sub-national disparities. This project analyzes functional literacy rates across the country by breaking down data across three core dimensions: **Region**, **Sex**, and **Age Group**, comparing results between **2008** to **2024**.

By identifying specific regions and demographic groups experiencing lower functional literacy levels, this analysis aims to provide actionable insights for decision-makers, educators, and policy advocates.

---

## Project Context & Problem Statement
- **Functional Literacy Definition:** The ability of a person to read, write, compute, and comprehend. In addition to basic literacy skills, functional literacy includes a higher level of comprehension skills, such as integrating two or more pieces of information and making inferences based on the given information.
- **Problem:** Literacy in the Philippines is often described with a single national figure, but this hides large differences between regions, sexes, and age groups. Education practitioners and Department of Education (DepEd) staff need to see where literacy is lowest in order to decide which areas and groups need the most attention, yet this information is not easy to see or compare across years.
- **Target Audience:** Students, Education Practitioners, and Department of Education (DepEd) Employees.

---

## Key Analytical Questions
1. Which regions have the highest and lowest functional literacy rates in 2024, and how large is the gap between them?
2. How does functional literacy differ by sex and age group in 2024, and in which regions is the gap between males and females widest?
3. Which regions stay among the lowest in all four rounds, and how does the gap between the highest and lowest region change over time?

---

## Step-by-Step Guide: Running the Project on a New Laptop

### Prerequisites
- **Python 3.10 or higher** installed (`python --version` or `python3 --version`; verified on Python 3.14.7)
- **Git** installed (`git --version`)
- **Core Packages (`requirements.txt`):** `pandas>=2.2.0`, `numpy>=1.26.0`, `openpyxl>=3.1.2`, `matplotlib>=3.8.0`, `scipy>=1.12.0`, `pytest>=8.0.0`
- **Dashboard Packages (`requirements-dashboard.txt`):** `streamlit>=1.40.0`, `plotly>=5.24.0`
- **Raw PSA FLEMMS Datasets** for 2008, 2013, 2019, and 2024 placed inside the `data/raw/` directory (as configured in `src/config.py`)

### Step 1: Clone the Repository
Open your terminal (Terminal on macOS/Linux, or Command Prompt / PowerShell on Windows) and clone the project:

```bash
git clone [https://github.com/sebastiandeguzman-ai/DSA4153_ANNE5_FinalProject.git](https://github.com/sebastiandeguzman-ai/DSA4153_ANNE5_FinalProject.git)
cd DSA4153_ANNE5_FinalProject
```

### Step 2: Create and Activate a Virtual Environment
- **macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

- **Windows (Command Prompt):**
```cmd
python -m venv .venv
.venv\Scripts\activate
```

- **Windows (PowerShell):**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### Step 3: Install Required Dependencies
```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -r requirements-dashboard.txt
```

*(If `requirements.txt` or `requirements-dashboard.txt` are unavailable, install the packages directly: `pip install pandas numpy openpyxl matplotlib seaborn scipy pytest streamlit plotly`)*

### Step 4: Verify Raw Data Placement
Raw Public Use Files (PUFs) are obtained from the **Philippine Statistics Authority (PSA)** (`https://psa.gov.ph/statistics/education-mass-media/index`). Because the 12 uncompressed raw CSVs (~338.9 MB) exceed GitHub file-size limits, they are excluded from Git via `.gitignore`. Place the raw 2008, 2013, 2019, and 2024 FLEMMS files inside `data/raw/` and verify:

```bash
ls data/raw/
```

*(Note: Pre-cleaned wave CSVs and `data/processed/FLEMMS_2008-2024_integrated.xlsx` are already included in `data/processed/`, so Stages 5–6, `pytest`, and the Streamlit dashboard can also run immediately without re-downloading raw PUFs.)*

### Step 5: Execute the Full End-to-End Pipeline
Run the single entry point from the repository root to execute all 6 stages in order (**Cleaning → Validation → Wave Aggregation → 2008–2024 Integration → Statistical & Regional Analysis → Visualization**):

```bash
python src/run_pipeline.py
```

Optional CLI flags:
- Run only the initial cleaning stage: `python src/run_pipeline.py --clean-only`
- Specify custom input/output directories or log level: `python src/run_pipeline.py --raw-dir data/raw --out-dir data/processed --log-level INFO`

### Step 6: Run Automated Tests
Verify that all unit and integration tests pass:

```bash
pytest -v
```

Expected result: **111 passed** (0 failed).

### Step 7: Run the Interactive Dashboard
Launch the Streamlit web application to explore regional, demographic, and multi-wave comparisons interactively:

```bash
python run_dashboard.py
```

*(Alternatively, run `streamlit run app/dashboard.py`. Open the local URL shown in your terminal—typically `http://localhost:8501`—and press `Ctrl + C` in the terminal to stop the server.)*

### Step 8: Inspect Generated Outputs
- **`data/processed/`**: Cleaned wave CSVs (`flemms_2008_clean.csv`–`flemms_2024_clean.csv`) and consolidated workbooks (`FLEMMS_2008-2024_integrated.xlsx`)
- **`outputs/`**: Validation reports (`flemms_validation_checks.csv`, `flemms_validation_summary.csv`, `validation_log.csv`, `mistyped_or_missing_cells.csv`, `row_counts.csv`)
- **`outputs/tables/`**: Analytical summary CSVs (`coverage_matrix.csv`, `national_series_2008_2024.csv`, `q1_region_ranking_2024.csv`, `q2_sex_age_national_2024.csv`, `q2_region_sex_gap_by_year.csv`, `q3_rank_by_year.csv`, `q3_persistent_lowest.csv`, `q3_spearman_stability.csv`, `summary_stats_by_year.csv`)
- **`outputs/figures/`**: Publication-ready `.png` charts and heatmaps (`fig1_region_ranking_2024.png`–`fig7_region_small_multiples.png`)
- **`notebooks/`**: Executed Jupyter notebook (`flemms_analysis.ipynb`) and self-contained HTML export (`flemms_analysis.html`)
- **`docs/`**: Technical report (`Technical_Report.pdf`), presentation slides (`Presentation_Slides.pdf`), data documentation (`DATA_DOCUMENTATION.md`), results & verification (`RESULTS_AND_VERIFICATION.md`), collaboration & AI disclosure (`COLLABORATION_DISCLOSURE.md`), and pytest log (`test_results.txt`)

---

## Repository Structure
```text
DSA4153_ANNE5_FinalProject/
├── app/
│   ├── dashboard.py           # Interactive Streamlit + Plotly web application
│   └── data_layer.py          # Pure-pandas data loader, KPI calculations, & live checks
├── data/
│   ├── raw/                   # Raw PSA FLEMMS PUF CSVs (excluded from Git via .gitignore)
│   └── processed/             # Cleaned wave CSVs & consolidated 2008–2024 Excel workbooks
├── docs/
│   ├── COLLABORATION_DISCLOSURE.md
│   ├── DATA_DOCUMENTATION.md
│   ├── Presentation_Slides.pdf
│   ├── RESULTS_AND_VERIFICATION.md
│   ├── Technical_Report.pdf
│   └── test_results.txt
├── notebooks/
│   ├── flemms_analysis.html   # Exported self-contained HTML notebook
│   └── flemms_analysis.ipynb  # Executed Jupyter notebook
├── outputs/
│   ├── figures/               # Generated charts and heatmaps (.png)
│   ├── tables/                # Analytical summary CSV tables
│   ├── flemms_validation_checks.csv
│   ├── flemms_validation_summary.csv
│   ├── mistyped_or_missing_cells.csv
│   ├── row_counts.csv
│   └── validation_log.csv
├── src/
│   ├── config.py              # Centralized file paths, constants, and logging settings
│   ├── clean_flemms.py        # Stage 1: Raw FLEMMS cleaning & NIR harmonization
│   ├── validator.py           # Stage 2: Automated dataset quality & schema checks
│   ├── aggregate_waves.py     # Stage 3: Wave-level indicator aggregation
│   ├── integrate_flemms.py    # Stage 4: Multi-wave Excel consolidation
│   ├── analysis.py            # Stage 5: Statistical & regional analysis (Q1–Q3)
│   ├── viz.py                 # Stage 6: Figure and chart generation
│   ├── theme.py               # Shared visualization palette & styling
│   ├── numpy_metrics.py       # Vectorized 3D NumPy tensor metrics
│   ├── reliability.py         # Defensive data integrity & schema guards
│   ├── inspect_flemms.py      # Exploratory raw workbook inspection utility
│   └── run_pipeline.py        # Single entry point executing Stages 1–6
├── tests/                     # Automated pytest suite (111 tests)
├── pytest.ini                 # Pytest configuration (testpaths = tests, pythonpath = src tests)
├── requirements.txt           # Core pipeline & testing dependencies
├── requirements-dashboard.txt # Streamlit & Plotly dashboard dependencies
├── run_dashboard.py           # Single entry point to launch the interactive dashboard
└── README.md                  # Project documentation & execution instructions
```

---

## Methodological Limitations
1. **2024 Functional Literacy Definition Reset (Series Break):** Under **PSA Board Resolution No. 13, s. 2024**, the PSA removed automatic qualification for high school graduates and required passing higher-level comprehension items. Consequently, national `FUNC_RWCC` (ages 10–64) reset from **91.55%** (2019) to **70.79%** (2024); direct rate comparisons across 2019–2024 must be treated as **indicative**.
2. **2013 Regional & Indicator Coverage Gaps:** Region VIII (`R08`, Eastern Visayas) was excluded by PSA from the 2013 survey following Super Typhoon Yolanda. Additionally, the 2013 PUF records regional functional literacy under `FUNC_RWC` (reading, writing, computing) rather than `FUNC_RWCC`.
3. **Retrospective Negros Island Region (NIR) Reconstruction:** NIR (`Region 18`, established under RA 12000 in 2024) is reconstructed retrospectively across all four waves from PSGC province/HUC codes `45` (Negros Occidental), `302` (City of Bacolod HUC), `46` (Negros Oriental), and `61` (Siquijor), with Regions VI and VII labeled as residual regions.
4. **ARMM to BARMM Transition:** Code `ARMM` unifies ARMM (2008/2013) and BARMM (2019/2024), reflecting the 2019 plebiscite boundary expansion.
5. **Basic Literacy Age-Base Shifts:** Published `BASIC_RW` covers ages `6+` (2008), `10+` (2013), and `5+` (2019/2024); `BASIC_RW_10_64` is provided for strict 2019 vs. 2024 comparability.

---

## Datasets & References
- **Datasets:**
  - 2024 FLEMMS Public Use Files & Statistical Tables (PSA)
  - 2019 FLEMMS Public Use Files & Statistical Tables (PSA)
  - 2013 FLEMMS Public Use Files & Statistical Tables (PSA)
  - 2008 FLEMMS Public Use Files & Statistical Tables (PSA)
- **References:**
  - [For every 10 Filipinos, 9 have Basic Literacy, while 7 have Functional Literacy (PSA)](https://psa.gov.ph/statistics/education-mass-media/node/1684075992)
  - [Functional Literacy Rate is Estimated at 91.6 Percent in 2019 (PSA)](https://psa.gov.ph/statistics/education-mass-media/node/163646)
  - [On literacy rate tests conducted by EDCOM](https://edcom2.gov.ph/improvements-seen-but-half-of-learners-still-below-grade-level-in-literacy/)
  - [More Datasets on Literacy Rate (PSA)](https://psa.gov.ph/statistics/education-mass-media/index)

---

## Team Members (Study Group ANNE5)
- Sebastian Miguel E. De Guzman
- Mary Charlize M. Fetalcorin
- Venice Anne C. Cartera
- Darylle Vyn Marie V. Balbin
- Rhianne Adreana L. Granados
