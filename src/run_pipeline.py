"""Single entry point: configures logging once, then runs the full FLEMMS pipeline."""
import argparse
import logging
from pathlib import Path
import subprocess
import sys

import config
from clean_flemms import main as run_cleaning

SRC_DIR = Path(__file__).resolve().parent
REPO_ROOT = SRC_DIR.parent

DOWNSTREAM_STAGES = [
    ("Validation", [SRC_DIR / "validator.py"]),
    ("Wave Aggregation", [SRC_DIR / "aggregate_waves.py"]),
    ("2008–2024 Integration", [SRC_DIR / "integrate_flemms.py", "--data-dir", "data/processed"]),
    ("Statistical & Regional Analysis", [SRC_DIR / "analysis.py"]),
    ("Visualization", [SRC_DIR / "viz.py"]),
]


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="FLEMMS 2008–2024 end-to-end pipeline")
    p.add_argument("--raw-dir", type=Path, default=config.RAW_DIR)
    p.add_argument("--out-dir", type=Path, default=config.CLEAN_DIR)
    p.add_argument("--log-level", default=config.LOG_LEVEL)
    p.add_argument(
        "--clean-only",
        action="store_true",
        help="Run only the initial data cleaning stage",
    )
    return p.parse_args()


def main() -> None:
    args = parse_args()
    logging.basicConfig(level=args.log_level.upper(), format=config.LOG_FORMAT)

    logging.info("Stage 1/6: Running FLEMMS cleaning")
    run_cleaning(args.raw_dir, args.out_dir)

    if args.clean_only:
        return

    for idx, (label, cmd_args) in enumerate(DOWNSTREAM_STAGES, start=2):
        script = Path(cmd_args[0])
        if not script.exists():
            raise FileNotFoundError(f"Missing pipeline stage script: {script}")
        logging.info("Stage %d/6: Running %s (%s)", idx, label, script.name)
        subprocess.run([sys.executable, *(str(a) for a in cmd_args)], cwd=REPO_ROOT, check=True)

    logging.info("Full FLEMMS pipeline completed successfully.")


if __name__ == "__main__":
    main()