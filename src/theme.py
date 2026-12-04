from __future__ import annotations

import matplotlib.pyplot as plt

YEARS = [2008, 2013, 2019, 2024]
BREAK_SEG = (2019, 2024)
BREAK_X = 2021.5
BREAK_LABEL = "Definition reset\n(PSA Board Res. No. 13, s. 2024)"

# Core palette (synced across Figures 1-7)
BG = "#fff5f9"
INK = "#3d1f33"
MUTED = "#7a5a6b"
GREY = "#c9a9bd"
GRID_COLOR = "#e8c4d6"
BAD_CELL = "#f3e1ea"
HATCH_EDGE = "#b08aa0"

REGION_DEFAULT = "#8d6e82"
NIR_HIGHLIGHT = "#f0509a"
GAP_ACCENT = "#b0124f"

SEX_COLORS = {
    "Male": "#6a1b6e",
    "Female": "#f0509a",
    "Both": "#8d6e82",
}

BOTTOM5_COLORS = {
    "R09": "#b0124f",
    "ARMM": "#ec407a",
    "R08": "#ff8fb8",
}

TOP_COLORS = {
    "CAR": "#4a148c",
    "NCR": "#a64ca6",
}

HIGHLIGHT = {**BOTTOM5_COLORS, **TOP_COLORS}
BBOX = dict(facecolor=BG, edgecolor="none", pad=0.8, alpha=0.85)

SOURCE = (
    "Source: PSA FLEMMS 2008, 2013, 2019, 2024 PUFs. "
    "FUNC_RWCC = functional literacy rate, ages 10-64."
)
R08_NOTE = "R08 not surveyed in 2013 (Typhoon Yolanda); its line is broken."
BREAK_NOTE = (
    "Dashed segment / vertical line = 2019-2024 definition reset "
    "(PSA Board Resolution No. 13, s. 2024); 2024 values are INDICATIVE."
)


def set_style() -> None:
    """Apply consistent theme across all figures."""
    plt.rcParams.update({
        "figure.dpi": 100,
        "savefig.dpi": 300,
        "figure.facecolor": BG,
        "axes.facecolor": BG,
        "savefig.facecolor": BG,
        "text.color": INK,
        "axes.labelcolor": INK,
        "axes.edgecolor": INK,
        "xtick.color": INK,
        "ytick.color": INK,
        "grid.color": GRID_COLOR,
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "grid.linewidth": 0.6,
        "legend.frameon": False,
    })