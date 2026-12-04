# DSA4153_ANNE5_FinalProject
DSA4153 Final Project: A reproducible Python workflow for acquiring, cleaning, integrating, analyzing, and visualizing Philippine-context datasets.

# Functional Literacy of Filipinos by Region, Sex, and Age Group: A 2008, 2013, 2019, and 2024 Comparison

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
- **Python 3.10 or higher** installed (`python --version` or `python3 --version`)
- **Git** installed (`git --version`)
- **Raw PSA FLEMMS Datasets** for 2008, 2013, 2019, and 2024 placed inside the `data/` directory (as configured in `src/config.py`)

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
```

*(If `requirements.txt` is unavailable, install the packages directly: `pip install pandas numpy openpyxl matplotlib seaborn scipy pytest`)*

### Step 4: Verify Raw Data Placement
Ensure the raw 2008, 2013, 2019, and 2024 FLEMMS files are inside the `data/` directory:

```bash
ls data/
```

### Step 5: Execute the Full End-to-End Pipeline
Run the single entry point from the repository root to execute all 6 stages in order (**Cleaning → Validation → Wave Aggregation → 2008–2024 Integration → Statistical & Regional Analysis → Visualization**):

```bash
python src/run_pipeline.py
```

Optional CLI flags:
- Run only the initial cleaning stage: `python src/run_pipeline.py --clean-only`
- Specify custom input/output directories or log level: `python src/run_pipeline.py --raw-dir data --out-dir data/processed --log-level INFO`

### Step 6: Run Automated Tests
Verify that all unit and integration tests pass:

```bash
pytest -v
```

Expected result: **94 passed** (0 failed).

### Step 7: Inspect Generated Outputs
- **`data/processed/`**: Cleaned wave CSVs (`flemms_2008_clean.csv`–`flemms_2024_clean.csv`) and consolidated workbooks (`FLEMMS_2008-2024_integrated.xlsx`)
- **`outputs/`**: Validation reports (`flemms_validation_checks.csv`, `flemms_validation_summary.csv`)
- **`outputs/tables/`**: Analytical summary CSVs (`coverage_matrix.csv`, `national_series_2008_2024.csv`, `q1_region_ranking_2024.csv`, `q2_sex_age_national_2024.csv`, `q2_region_sex_gap_by_year.csv`, etc.)
- **`outputs/figures/`**: Publication-ready `.png` charts and heatmaps

---

## Repository Structure
```text
DSA4153_ANNE5_FinalProject/
├── data/
│   └── processed/          # Cleaned wave CSVs & consolidated 2008–2024 Excel workbooks
├── outputs/
│   ├── figures/            # Generated charts and heatmaps (.png)
│   ├── tables/             # Analytical summary CSV tables
│   ├── flemms_validation_checks.csv
│   └── flemms_validation_summary.csv
├── src/
│   ├── config.py           # Centralized file paths, constants, and logging settings
│   ├── clean_flemms.py     # Stage 1: Raw FLEMMS cleaning & NIR harmonization
│   ├── validator.py        # Stage 2: Automated dataset quality & schema checks
│   ├── aggregate_waves.py  # Stage 3: Wave-level indicator aggregation
│   ├── integrate_flemms.py # Stage 4: Multi-wave Excel consolidation
│   ├── analysis.py         # Stage 5: Statistical & regional analysis (Q1–Q4)
│   ├── viz.py              # Stage 6: Figure and chart generation
│   └── run_pipeline.py     # Single entry point executing Stages 1–6
├── tests/                  # Automated pytest suite (94 tests)
├── pytest.ini              # Pytest configuration (testpaths = tests, pythonpath = src tests)
└── README.md               # Project documentation & execution instructions
```

---

## Datasets & References
- **Datasets:**
  - 2024 FLEMMS Statistical Table
  - 2019 FLEMMS Statistical Table
  - 2013 FLEMMS Statistical Table
  - 2008 FLEMMS Statistical Table
- **References:**
  - [For every 10 Filipinos, 9 have Basic Literacy, while 7 have Functional Literacy (PSA)](https://psa.gov.ph/statistics/education-mass-media/node/1684075992)
  - [Functional Literacy Rate is Estimated at 91.6 Percent in 2019 (PSA)](https://psa.gov.ph/statistics/education-mass-media/node/163646)
  - [On literacy rate tests conducted by EDCOM](https://edcom2.gov.ph/improvements-seen-but-half-of-learners-still-below-grade-level-in-literacy/)
  - [More Datasets on Literacy Rate (PSA)](https://psa.gov.ph/statistics/education-mass-media/index)

---

## Team Members
- Sebastian Miguel E. De Guzman
- Mary Charlize M. Fetalcorin
- Venice Anne C. Cartera
- Darylle Vyn Marie V. Balbin
- Rhianne Adreana L. Granados
