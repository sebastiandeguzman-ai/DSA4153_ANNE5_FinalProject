"""Central place for paths and settings."""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]   # config.py lives in src/

DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"             # FLEMMS PUF *.CSV files
CLEAN_DIR = DATA_DIR / "processed"     # flemms_YYYY_clean.csv outputs
OUTPUT_DIR = PROJECT_ROOT / "outputs"

# Excel workbooks used by inspect_flemms.py
FLEMMS_2019_XLSX = RAW_DIR / "2019 FLEMMS.xlsx"
FLEMMS_2024_XLSX = RAW_DIR / "2024 FLEMMS.xlsx"

LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
