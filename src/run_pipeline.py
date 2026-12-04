"""Single entry point: configures logging once, then runs the pipeline."""
import argparse
import logging
from pathlib import Path

import config
from clean_flemms import main as run_cleaning


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="FLEMMS cleaning pipeline")
    p.add_argument("--raw-dir", type=Path, default=config.RAW_DIR)
    p.add_argument("--out-dir", type=Path, default=config.CLEAN_DIR)
    p.add_argument("--log-level", default=config.LOG_LEVEL)
    return p.parse_args()


def main() -> None:
    args = parse_args()
    logging.basicConfig(level=args.log_level.upper(), format=config.LOG_FORMAT)
    run_cleaning(args.raw_dir, args.out_dir)


if __name__ == "__main__":
    main()