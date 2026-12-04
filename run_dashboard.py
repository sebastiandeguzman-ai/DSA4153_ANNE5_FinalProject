"""Launch the dashboard with the project theme:  python run_dashboard.py"""
from __future__ import annotations

import sys
from pathlib import Path

from streamlit.web import cli as stcli

APP = Path(__file__).resolve().parent / "app" / "dashboard.py"
THEME = {
    "base": "light",
    "primaryColor": "#b0124f",
    "backgroundColor": "#fff5f9",
    "secondaryBackgroundColor": "#fbe4ef",
    "textColor": "#3d1f33",
}


def main() -> None:
    args = ["streamlit", "run", str(APP), "--browser.gatherUsageStats=false"]
    args += [f"--theme.{k}={v}" for k, v in THEME.items()]
    sys.argv = args
    sys.exit(stcli.main())


if __name__ == "__main__":
    main()
