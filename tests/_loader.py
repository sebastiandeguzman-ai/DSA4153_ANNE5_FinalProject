"""Load the top-level functions from the project's scripts WITHOUT running them.

numpy_metrics.py and analysis.py run the whole analysis at import time (they read
the Excel file, print tables, write CSVs, assert). A plain `import analysis` would
therefore need the real data and the right working directory. Instead we parse the
file, keep only the top-level `def`s, and exec those in a clean namespace.
"""
import ast
import pathlib

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _find_source(filename):
    for base in (ROOT / "src", ROOT):
        path = base / filename
        if path.exists():
            return path
    raise FileNotFoundError(f"{filename} not found in {ROOT / 'src'} or {ROOT}")


def load_functions(filename):
    path = _find_source(filename)
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    funcs = [node for node in tree.body if isinstance(node, ast.FunctionDef)]
    module = ast.Module(body=funcs, type_ignores=[])
    namespace = {"np": np, "pd": pd}
    exec(compile(module, str(path), "exec"), namespace)
    return namespace
