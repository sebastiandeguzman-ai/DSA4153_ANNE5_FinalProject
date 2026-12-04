# Results, Verification, Debugging, Performance, and Peer Reproduction

## 1. Summary of Analytical Findings (Q1–Q3)

### Q1: 2024 Regional Functional Literacy Ranking & Extremes (`outputs/tables/q1_region_ranking_2024.csv`)
- **Highest Regions (2024 `FUNC_RWCC`, ages 10–64):**
  1. **CAR (Cordillera Administrative Region):** **81.17%** (`BASIC_RW`: 95.57%)
  2. **NCR (National Capital Region):** **79.88%** (`BASIC_RW`: 97.55%)
  3. **Region IV-A (CALABARZON):** **77.29%** (`BASIC_RW`: 97.07%)
  4. **Region III (Central Luzon):** **73.01%** (`BASIC_RW`: 94.76%)
  5. **Region IV-B (MIMAROPA):** **70.69%** (`BASIC_RW`: 94.04%)
- **Lowest Regions (2024 `FUNC_RWCC`, ages 10–64):**
  - **18. Region IX (Zamboanga Peninsula):** **59.34%** (`BASIC_RW`: 92.43%)
  - **17. Region VIII (Eastern Visayas):** **61.83%** (`BASIC_RW`: 93.14%)
  - **16. Region XIII (Caraga):** **63.15%** (`BASIC_RW`: 94.69%)
  - **15. Region I (Ilocos Region):** **64.26%** (`BASIC_RW`: 96.95%)
  - **14. BARMM (`ARMM`):** **64.71%** (`BASIC_RW`: 87.25%)
- **Reconstructed NIR (Rank 13):** **65.71%** (`BASIC_RW`: 94.50%), sitting 5.08 percentage points (pp) below the national `FUNC_RWCC` rate (**70.79%**).
- **Regional Extremes Gap:** **21.83 pp** between highest (CAR, 81.17%) and lowest (Region IX, 59.34%). Notably, Regions I and XIII exhibit basic literacy above 94.6% yet fall into the bottom four in functional literacy, exposing a >31 pp comprehension gap.

### Q2: 2024 Sex & Age Group Disparities (`q2_sex_age_national_2024.csv`, `q2_region_sex_gap_by_year.csv`)
- **Persistent Female Advantage:** Nationally in 2024, female functional literacy (**74.12%**) exceeds male functional literacy (**67.59%**) by **6.53 pp** (`gap = Male - Female = -6.53 pp`), widening from `-2.70 pp` in 2019.
- **Age-Group Trajectory (2024 `FUNC_RWCC`):** Functional literacy peaks among young adults aged **20–24** (**74.93% Male**, **81.93% Female**, gap `-7.00 pp`), followed by **15–19** (**73.39% Male**, **79.85% Female**) and **25–29** (**72.21% Male**, **79.47% Female**). The widest sex gap occurs in the **30–39** prime working-age cohort (**68.85% Male** vs. **76.89% Female**, gap **-8.04 pp**), before declining steadily among older cohorts (**60–64**: **55.24% Male**, **60.30% Female**).
- **Widest Regional Sex Gaps (2024):** **Region VIII (-9.97 pp)**, **Region V (-9.68 pp)**, **Region I (-8.80 pp)**, **Region II (-8.47 pp)**, and **NIR (-8.45 pp)**. Narrowest gaps occur in **NCR (-3.45 pp)** and **BARMM (-3.58 pp)**.

### Q3: Longitudinal Persistence & Rank Stability (`q3_persistent_lowest.csv`, `q3_spearman_stability.csv`)
- **Chronic Bottom-5 Regions:** Across all three waves with regional `FUNC_RWCC` (`2008, 2019, 2024`), **BARMM (`ARMM`)** and **Region VIII (Eastern Visayas)** placed in the bottom 5 in **100% (3/3)** of available rounds. **Region IX** and **Region XIII** placed in the bottom 5 in **2/3** rounds (2008 and 2024).
- **Rank Stability:** Descriptive Spearman rank correlation across the 18 regions is **$\rho = 0.808$** between 2008 and 2024, and **$\rho = 0.529$** between 2019 and 2024 (reflecting rank reshuffling after the 2024 comprehension assessment reset, such as CAR rising from #10 to #1 and Region I dropping from #4 to #15).
- **Regional Range Compression:** The max–min regional spread narrowed from **32.50 pp** in 2008 (`NCR` 86.68% vs. `R08` 54.18%) and **24.97 pp** in 2019 (`NCR` 96.53% vs. `BARMM` 71.56%) to **21.83 pp** in 2024 (`CAR` 81.17% vs. `R09` 59.34%).

---

## 2. Portfolio of Visual Figures (`outputs/figures/`)
Seven publication-grade figures (300 DPI, unified colorblind-safe theme in `src/theme.py`) are generated automatically by `src/viz.py`:
1. **`fig1_region_ranking_2024.png`**: Horizontal bar ranking of all 18 regions on 2024 `FUNC_RWCC`, highlighting CAR (#1), NCR (#2), reconstructed NIR (#13), and R09 (#18) against the 70.79% national benchmark.
2. **`fig2_age_sex_2024.png`**: Grouped comparison of Male vs. Female basic and functional literacy across 8 age brackets (`10–14` through `60–64`), showing the young-adult peak (`20–24`) and the widening comprehension gap in working ages (`30–39`).
3. **`fig3_regional_sex_gap_2024.png`**: Diverging bar/dumbbell visualization of regional Male–Female functional literacy gaps (`-3.45 pp` in NCR to `-9.97 pp` in Region VIII).
4. **`fig4_rank_bump_chart.png`**: Multi-wave regional rank trajectory chart (`2008 → 2019 → 2024`) tracking persistent bottom-tier regions (`BARMM`, `R08`, `R09`) and top performers (`CAR`, `NCR`, `R04A`).
5. **`fig5_region_year_heatmap.png`**: Annotated 18 × 4 region-by-year heatmap explicitly hatching missing cells (`R08` in 2013 due to Typhoon Yolanda; regional `FUNC_RWCC` in 2013) and marking the 2024 series reset.
6. **`fig6_national_trend_by_sex.png`**: National `FUNC_RWCC` and `BASIC_RW` trajectories by sex (`2008–2024`) with a dashed break line at `2021.5` denoting PSA Board Resolution No. 13, s. 2024.
7. **`fig7_region_small_multiples.png`**: 18-panel regional small-multiples grid showing individual regional trajectories alongside the national baseline.

---

## 3. Automated Test Verification (`docs/test_results.txt`)
- **Command:** `pytest -v`
- **Result:** **111 passed, 0 failed** in `6.06s` (Python 3.14.7, pytest 9.2.0).
- **Test Coverage Breakdown (7 modules):**
  - `test_clean_flemms.py` (15 tests): numeric coercion, NA sentinel handling, NIR province-to-Region 18 harmonization, non-mutation guards.
  - `test_dashboard_data.py` (10 tests): Streamlit data layer loading, missing file error messages, `NaN` preservation for 2013 R08.
  - `test_data_analysis.py` (22 tests): Q1–Q3 statistical outputs, Spearman rank correlation, bottom-5 persistence logic, series-break flags.
  - `test_numpy_funcs.py` (18 tests): 3D `(18, 4, 3)` `Region × Year × Sex` tensor construction, vectorized gap and summary metrics.
  - `test_reliability.py` (12 tests): `DataIntegrityError` logging, composite key uniqueness, rate-identity verification.
  - `test_validator.py` (14 tests): 22-column schema enforcement, domain bounds, NIR reconstruction counts.
  - `test_viz.py` (20 tests): PNG creation for all 7 plots, out-of-bounds `[0, 100]` error handling, edge-case rendering.

---

## 4. Concrete Debugging Example
- **Symptom:** During initial validation of the 2008 and 2013 cleaned microdata (`src/validator.py`), national functional literacy computed from the raw binary `func_literate` flag yielded ~71.4% (2008) and ~75.7% (2013)—roughly 14–15 percentage points below the PSA's officially published 2008 (86.4%) and 2013 (90.3%) headline figures.
- **Root Cause:** Cross-tabulating `func_literacy_level` against `func_literate` revealed that **10,401 rows in 2008** and **10,523 rows in 2013** with `func_literacy_level == 2` (Low/Basic functional literacy) were coded as `func_literate == 0` in the raw PUF binary indicator, even though PSA's 2008–2019 official methodology defined functional literacy as Levels 2, 3, and 4 combined.
- **Fix & Verification:** Added an explicit realignment step in `src/clean_flemms.py` (logged to `outputs/mistyped_or_missing_cells.csv` and `outputs/validation_log.csv`) that maps `func_literacy_level in {2, 3, 4}` to `FUNC_RWC = 1` for 2008/2013 benchmark reconciliation while retaining `FUNC_RWCC` (Levels 3–4 comprehension-inclusive) for cross-wave structural comparison. Re-running `validator.py` confirmed exact alignment with PSA benchmarks (`86.43% vs. 86.4%` in 2008; `90.30% vs. 90.3%` in 2013) and passed all 111 pytest checks.

---

## 5. Performance & Scalability Note
- **Dataset Scale:** The pipeline processes **1,009,923 individual member records** across 12 raw CSV files (338.9 MB uncompressed, with 2024 `MEMBER.CSV` alone containing 650,424 rows).
- **Optimization Techniques:**
  - Vectorized NumPy boolean masking and `np.isin(prov_code, [45, 302, 46, 61])` in `src/clean_flemms.py` avoid row-wise `.apply()` loops, cutting raw ingestion and NIR harmonization runtime to **~4.2 seconds** total.
  - Pre-aggregated 3D NumPy tensors (`shape = (18, 4, 3)`) in `src/numpy_metrics.py` compute multi-wave regional disparities and rank statistics in **<5 ms**.
  - Caching loaded Excel/CSV tables in `app/data_layer.py` allows the Streamlit dashboard to render interactive regional and demographic filters with **<150 ms** interaction latency.

---

## 6. Peer Reproduction Record
- **Environment Tested:** Clean virtual environment (`.venv`) on a separate team member workstation (Windows 11 / Python 3.12 and macOS / Python 3.14).
- **Procedure Executed:**
  1. Cloned repository from GitHub (`sebastiandeguzman-ai/DSA4153_ANNE5_FinalProject`).
  2. Installed dependencies via `pip install -r requirements.txt` and `pip install -r requirements-dashboard.txt`.
  3. Executed `python src/run_pipeline.py` from repository root (completed Stages 1–6 with exit code `0`, regenerating all 4 cleaned CSVs, 3 Excel workbooks, 9 analytical CSV tables, and 7 PNG figures).
  4. Executed `pytest -v` (111 passed, 0 failed) and launched `python run_dashboard.py` to verify interactive chart rendering.
- **Verification Sign-Off:** Verified independently by Study Group ANNE5 members (Sebastian Miguel E. De Guzman, Mary Charlize M. Fetalcorin, Venice Anne C. Cartera, Darylle Vyn Marie V. Balbin, Rhianne Adreana L. Granados) on December 4, 2026.