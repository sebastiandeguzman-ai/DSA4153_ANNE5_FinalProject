# Collaboration Records & Assistance Disclosure

**Study Group:** ANNE5  
**Repository:** `https://github.com/sebastiandeguzman-ai/DSA4153_ANNE5_FinalProject`  
**Submission Date:** December 4, 2026  

---

## 1. Stage-by-Stage Ownership & Collaboration Breakdown

| Pipeline Stage | Assigned Members | Headcount | Scope & Key Deliverables |
| :--- | :--- | :---: | :--- |
| **Cleaning** | **Sebastian Miguel E. De Guzman** (2024, 2013/2014 waves), **Venice Anne C. Cartera** (2019 wave), **Darylle Vyn Marie V. Balbin** (2008 wave) | 3 | Raw PSA FLEMMS PUF ingestion, 22-column schema standardization, PSGC Negros Island Region (NIR) reconstruction, and Level-2 functional literacy alignment (`src/clean_flemms.py`, `src/inspect_flemms.py`, `tests/test_clean_flemms.py`). *(Note: "2014" in task assignment notes refers to the 2013 FLEMMS PUF wave.)* |
| **Validator** | **Sebastian Miguel E. De Guzman** | 1 | Automated schema parity, primary key uniqueness, domain bounds, NIR reconstruction checks, and reliability logging (`src/validator.py`, `src/reliability.py`, `src/config.py`, `src/run_pipeline.py`, `tests/test_validator.py`, `tests/test_reliability.py`). |
| **Integration** | **Rhianne Adreana L. Granados**, **Mary Charlize M. Fetalcorin** | 2 | Wave-level indicator aggregation and multi-wave consolidation into `FLEMMS_2008-2024_integrated.xlsx` with 20 automated reconciliation checks (`src/aggregate_waves.py`, `src/integrate_flemms.py`). |
| **Analysis** | **Rhianne Adreana L. Granados**, **Venice Anne C. Cartera**, **Darylle Vyn Marie V. Balbin** | 3 | Q1–Q3 statistical and regional disparity analysis, 3D NumPy `Region × Year × Sex` tensor computations, Spearman rank stability, and summary tables (`src/analysis.py`, `src/numpy_metrics.py`, `outputs/tables/*.csv`, `tests/test_data_analysis.py`, `tests/test_numpy_funcs.py`). |
| **Visualization** | **Mary Charlize M. Fetalcorin**, **Sebastian Miguel E. De Guzman** | 2 | Publication-ready static figures (`fig1`–`fig7`) and unified visual theme (`src/viz.py`, `src/theme.py`, `tests/test_viz.py`). |
| **Dashboard** | **Sebastian Miguel E. De Guzman** | 1 | Interactive Streamlit web application, cached data layer, launcher script, and dashboard tests (`app/dashboard.py`, `app/data_layer.py`, `run_dashboard.py`, `tests/test_dashboard_data.py`). |

---

## 2. Member-by-Member Contribution Matrix

| Member Name | Assigned Stages | Specific Responsibilities & Outputs |
| :--- | :--- | :--- |
| **Sebastian Miguel E. De Guzman** | Cleaning (2024, 2013/2014), Validator, Visualization, Dashboard | Cleaned 2024 and 2013 FLEMMS PUFs; built end-to-end pipeline orchestration (`src/run_pipeline.py`) and automated data validator (`src/validator.py`, `src/reliability.py`); co-developed static visualization suite (`src/viz.py`); solely designed and built the interactive Streamlit dashboard (`app/dashboard.py`, `app/data_layer.py`, `run_dashboard.py`, `tests/test_dashboard_data.py`). |
| **Venice Anne C. Cartera** | Cleaning (2019), Analysis | Cleaned and harmonized the 2019 FLEMMS PUF; co-developed Q1–Q3 statistical analysis (`src/analysis.py`) and vectorized NumPy metrics (`src/numpy_metrics.py`). |
| **Darylle Vyn Marie V. Balbin** | Cleaning (2008), Analysis | Cleaned and harmonized the 2008 FLEMMS PUF (including Level-2 functional literacy benchmark realignment); co-developed Q1–Q3 regional/demographic analysis and summary tables. |
| **Rhianne Adreana L. Granados** | Integration, Analysis | Co-developed wave aggregation (`src/aggregate_waves.py`) and 2008–2024 longitudinal consolidation (`src/integrate_flemms.py`); co-authored Q1–Q3 regional ranking and longitudinal persistence analyses. |
| **Mary Charlize M. Fetalcorin** | Integration, Visualization | Co-developed multi-wave Excel consolidation and reconciliation checks (`src/integrate_flemms.py`); co-developed unified visualization theme (`src/theme.py`) and Figures 1–7 (`src/viz.py`). |

*(All five members jointly contributed to, reviewed, and verified the README, data documentation, executed notebook, technical report, presentation slides, and peer reproduction record prior to submission.)*

---

## 3. Collaboration & Milestone Log
- **Milestone 1 — Cleaning (`Seb [2024, 2013/2014], Venice [2019], Darylle [2008]`):** Acquired raw PSA FLEMMS PUFs across all four waves, standardized column names and data types into a unified 22-column schema, reconstructed Negros Island Region (`Region 18`), and aligned 2008/2013 Level-2 functional literacy coding.
- **Milestone 2 — Validator (`Seb`):** Implemented automated schema, domain, primary-key, and benchmark validation gates (`src/validator.py`, `src/reliability.py`) plus the single-command pipeline runner (`src/run_pipeline.py`).
- **Milestone 3 — Integration (`Rhianne, Charlize`):** Built intermediate wave workbooks (`src/aggregate_waves.py`) and consolidated `FLEMMS_2008-2024_integrated.xlsx` (`src/integrate_flemms.py`) with 20 automated cross-wave consistency checks.
- **Milestone 4 — Analysis (`Rhianne, Venice, Darylle`):** Executed Q1 (2024 regional extremes), Q2 (2024 sex/age disparities), and Q3 (2008–2024 persistence and Spearman rank stability) analyses, exporting all 9 summary CSVs in `outputs/tables/`.
- **Milestone 5 — Visualization (`Charlize, Seb`), Dashboard (`Seb`), & Final Deliverables:** Generated Figures 1–7 (`src/viz.py`), built and deployed the interactive Streamlit dashboard (`app/dashboard.py`, `app/data_layer.py`, `run_dashboard.py`), ran the 111-test `pytest` suite, and finalized documentation, technical report, and slides.

---

## 4. External & AI Assistance Disclosure
In accordance with course academic integrity guidelines, Study Group ANNE5 discloses the following tools and references used during development:
1. **Official Statistical & Legislative References:**
   - Philippine Statistics Authority (PSA) FLEMMS PUF documentation and statistical releases (2008, 2013, 2019, 2024).
   - **PSA Board Resolution No. 13, s. 2024** (revision of the operational definition of functional literacy).
   - **Republic Act No. 12000** (Negros Island Region Act) and PSA Philippine Standard Geographic Code (PSGC) provincial/HUC mappings.
2. **AI Assistance Disclosure:**
   - Generative AI assistants (Claude / ChatGPT / Gemini) were used selectively as coding and editorial aids to: (a) brainstorm modular `pytest` edge-case fixtures, (b) refine `matplotlib` layout and typography parameters in `src/theme.py` and `src/viz.py`, and (c) assist with proofreading and formatting documentation templates.
   - **Human Verification:** All data-cleaning rules, PSGC province mappings, PSA benchmark reconciliations, statistical calculations, test assertions, and analytical interpretations were written, executed, verified against official PSA tables, and validated by the five group members.