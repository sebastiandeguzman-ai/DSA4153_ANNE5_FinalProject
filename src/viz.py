from __future__ import annotations

import argparse
import logging
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

try:
    from src import theme
except ImportError:
    import theme

logger = logging.getLogger(__name__)


DEFAULT_TABLES_DIR = Path("outputs/tables")
DEFAULT_FIGURES_DIR = Path("outputs/figures")


def _fail(msg: str, exc_cls: type[Exception] = ValueError) -> None:
    logger.error(msg)
    raise exc_cls(msg)


def _validate(df: pd.DataFrame, cols: list[str], name: str,
              need_geo: bool = False, key_cols: list[str] | None = None) -> str:
    """Validate non-empty DataFrame, required columns, and optional unique key columns."""
    if df is None or not isinstance(df, pd.DataFrame) or df.empty:
        _fail(f"{name}: DataFrame is empty or None.")
    geo = ""
    if need_geo:
        geo = next((c for c in ("geography_code", "region_code") if c in df.columns), "")
        if not geo:
            _fail(f"{name}: missing 'geography_code' or 'region_code'.")
    missing = [c for c in cols if c not in df.columns]
    if missing:
        _fail(f"{name}: missing required columns {missing}.")
    if need_geo or key_cols is not None:
        keys = ([geo] if need_geo else []) + (key_cols or [])
        if keys and df.duplicated(subset=keys).any():
            _fail(f"{name}: duplicate keys found on {keys}.")
    return geo

def _check_bounds(values, lo: float, hi: float, name: str) -> None:
    try:
        arr = pd.Series(np.asarray(values, dtype=float)).dropna()
    except (TypeError, ValueError) as exc:
        _fail(f"{name}: non-numeric values detected ({exc}).")
    if ((arr < lo) | (arr > hi)).any():
        _fail(f"{name}: values outside [{lo}, {hi}].")


def _wide(prefix: str) -> list[str]:
    return [f"{prefix}_{y}" for y in theme.YEARS]


def _finish(fig, out_path, extra: list[str] | None = None,
            categorical: bool = False, top: float = 1.0, pad: float = 0.0):
    lines = [theme.SOURCE] + (extra or [])
    if categorical:
        lines.append("Columns are survey waves drawn equally spaced; actual gaps are 5, 6 and 5 years.")
    fig.text(0.01, 0.012, "\n".join(lines), ha="left", va="bottom", fontsize=7.5, color=theme.MUTED)
    fig.tight_layout(rect=[0, 0.02 + 0.021 * len(lines) + pad, 1, top])
    if out_path is not None:
        p = Path(out_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(p, dpi=300, bbox_inches="tight", facecolor=fig.get_facecolor())
        logger.info("Saved figure: %s", p)
    return fig


def _ref_line(ax, x: float, text: str, color: str, zorder: int = 4) -> None:
    ax.axvline(x, color=color, ls=(0, (4, 3)), lw=1.35, zorder=zorder)
    ax.text(x, 1.01, text, transform=ax.get_xaxis_transform(),
            ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=color)


def _draw_series(ax, years, values, color, lw=2.0, alpha=1.0, ms=5, zorder=2,
                 breaks=(theme.BREAK_SEG,)) -> None:
    yrs, vals = np.asarray(years, float), np.asarray(values, float)
    for i in range(len(yrs) - 1):
        if np.isnan(vals[i]) or np.isnan(vals[i + 1]):
            continue
        ls = (0, (4, 3)) if (int(yrs[i]), int(yrs[i + 1])) in breaks else "-"
        ax.plot(yrs[i:i + 2], vals[i:i + 2], color=color, lw=lw, alpha=alpha, ls=ls, zorder=zorder)
    ok = ~np.isnan(vals)
    ax.plot(yrs[ok], vals[ok], ls="none", marker="o", ms=ms, color=color, alpha=alpha, zorder=zorder + 1)


def _break_marker(ax) -> None:
    ax.axvline(theme.BREAK_X, color=theme.MUTED, ls=(0, (2, 3)), lw=1, zorder=0)
    ax.text(theme.BREAK_X, 1.01, theme.BREAK_LABEL, fontsize=7.5, color=theme.MUTED,
            va="bottom", ha="center", transform=ax.get_xaxis_transform())


def plot_region_ranking_2024(q1_df: pd.DataFrame, nat_df: pd.DataFrame | None = None,
                             out_path=None, highlight: str = "NIR", national_rate: float | None = None):
    geo = _validate(q1_df, ["rank", "FUNC_RWCC"], "q1_region_ranking_2024", need_geo=True)
    _check_bounds(q1_df["FUNC_RWCC"], 0, 100, "q1 FUNC_RWCC")
    data = q1_df.dropna(subset=["FUNC_RWCC"]).sort_values(["FUNC_RWCC", geo], ascending=[True, False]).reset_index(drop=True)
    if data.empty:
        _fail("q1_region_ranking_2024: no non-null FUNC_RWCC rows.")

    ph = national_rate
    if ph is None and nat_df is not None:
        _validate(nat_df, ["indicator", "year", "rate"], "national_series_2008_2024")
        s = nat_df[(nat_df["indicator"] == "FUNC_RWCC") & (nat_df["year"] == 2024)]
        if "sex" in s.columns:
            s = s[s["sex"] == "Both"]
        if not s["rate"].dropna().empty:
            ph = float(s["rate"].dropna().iloc[0])

    theme.set_style()
    fig, ax = plt.subplots(figsize=(10.5, 8.2))
    codes, rates = data[geo].astype(str).tolist(), data["FUNC_RWCC"].to_numpy(float)
    y = np.arange(len(data))
    ax.barh(y, rates, height=0.72,
            color=[theme.NIR_HIGHLIGHT if c == highlight else theme.REGION_DEFAULT for c in codes],
            edgecolor=[theme.SEX_COLORS["Male"] if c == highlight else "none" for c in codes],
            lw=1.1, zorder=3)
    if ph is not None:
        _ref_line(ax, ph, f"National (PH): {ph:.1f}%", theme.INK)

    top_i, bot_i = len(data) - 1, 0
    for i, (c, r) in enumerate(zip(codes, rates)):
        ax.text(r + 0.8, i, f"{r:.1f}%", va="center", ha="left", fontsize=8.5,
                fontweight="bold" if (c == highlight or i in (top_i, bot_i)) else "normal",
                color=theme.GAP_ACCENT if c == highlight else theme.INK, zorder=5, bbox=theme.BBOX)

    top_c, top_r, bot_c, bot_r, ay = codes[top_i], rates[top_i], codes[bot_i], rates[bot_i], -0.95
    if len(data) > 1:
        ax.plot([bot_r, bot_r], [-0.36, ay], color=theme.GAP_ACCENT, ls=":", lw=1.0, zorder=2)
        ax.plot([top_r, top_r], [top_i - 0.36, ay], color=theme.GAP_ACCENT, ls=":", lw=1.0, alpha=0.55, zorder=2)
        ax.annotate("", xy=(top_r, ay), xytext=(bot_r, ay),
                    arrowprops=dict(arrowstyle="<->", color=theme.GAP_ACCENT, lw=1.5), zorder=5)
        ax.text((bot_r + top_r) / 2, ay - 0.22,
                f"Top-bottom gap: {top_r - bot_r:.1f} pp ({top_c} {top_r:.1f}% vs. {bot_c} {bot_r:.1f}%)",
                ha="center", va="top", fontsize=8.5, fontweight="bold", color=theme.GAP_ACCENT,
                bbox=theme.BBOX, zorder=6)

    ax.set_yticks(y, codes)
    for tick, c in zip(ax.get_yticklabels(), codes):
        if c == highlight:
            tick.set(fontweight="bold", color=theme.GAP_ACCENT)
    ax.set(ylim=(-2.1, len(data) - 0.25), xlim=(0, min(105, max(rates.max(), ph or 0) + 12)),
           xlabel="2024 FUNC_RWCC rate (%)", ylabel="Region")
    ax.grid(axis="y", alpha=0)
    ax.set_title("2024 Regional Functional Literacy Rate (Both Sexes, Ages 10-64)", pad=24)

    handles = [Patch(facecolor=theme.REGION_DEFAULT, label="Region"),
               Patch(facecolor=theme.NIR_HIGHLIGHT, edgecolor=theme.SEX_COLORS["Male"], label=f"Highlighted ({highlight})")]
    if ph is not None:
        handles.append(Line2D([0], [0], color=theme.INK, lw=1.4, ls=(0, (4, 3)), label="National average (PH)"))
    ax.legend(handles=handles, loc="upper center", ncol=len(handles), fontsize=8.5, bbox_to_anchor=(0.5, -0.08))
    return _finish(fig, out_path, [
        "Bars start at 0%. Ranked descending using standard competition ranking (method='min').",
        "2024 rates reflect the revised PSA functional literacy definition (Board Resolution No. 13, s. 2024).",
    ], pad=0.02)


def plot_age_sex_2024(q2_nat_df: pd.DataFrame, out_path=None,
                      indicators: tuple[str, ...] = ("FUNC_RWCC", "BASIC_RW_10_64")):
    _validate(q2_nat_df, ["indicator", "age_group", "Male", "Female"], "q2_sex_age_national_2024")
    _check_bounds(q2_nat_df[["Male", "Female"]].to_numpy().ravel(), 0, 100, "q2 age/sex rates")

    theme.set_style()
    fig, axes = plt.subplots(1, len(indicators), figsize=(12.5, 5.6), sharey=True)
    titles = {"FUNC_RWCC": "Functional Literacy (FUNC_RWCC)", "BASIC_RW_10_64": "Basic Literacy (BASIC_RW_10_64)"}
    width, ranges = 0.38, []

    for ax, ind in zip(np.atleast_1d(axes), indicators):
        sub = q2_nat_df[q2_nat_df["indicator"] == ind].copy()
        if sub.empty:
            _fail(f"q2_sex_age_national_2024: no rows for '{ind}'.")
        sub = sub.assign(_s=sub["age_group"].astype(str).str.extract(r"(\d+)")[0].astype(int)).sort_values("_s")
        ages, x = sub["age_group"].astype(str).tolist(), np.arange(len(sub))
        ranges.append(f"{ind}: {ages[0]} to {ages[-1]}")
        for off, sex in ((-width / 2, "Male"), (width / 2, "Female")):
            for b in ax.bar(x + off, sub[sex].to_numpy(float), width=width, color=theme.SEX_COLORS[sex], zorder=3):
                if not np.isnan(b.get_height()):
                    ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.2, f"{b.get_height():.1f}",
                            ha="center", va="bottom", fontsize=7.0, rotation=90, color=theme.INK)
        ax.set_xticks(x, ages, rotation=25, ha="right", fontsize=8.5)
        ax.set(xlabel="Age group")
        ax.set_title(titles.get(ind, ind), pad=10)
        ax.grid(axis="x", alpha=0)

    np.atleast_1d(axes)[0].set(ylim=(0, 112), ylabel="2024 Literacy rate (%)")
    fig.legend(handles=[Patch(facecolor=theme.SEX_COLORS[s], label=s) for s in ("Male", "Female")],
               loc="upper right", ncol=2, fontsize=9, bbox_to_anchor=(0.98, 0.965))
    fig.suptitle("2024 National Literacy Rates by Age Group and Sex (Philippines)",
                 fontsize=14, fontweight="bold", x=0.01, ha="left")
    return _finish(fig, out_path, [
        "BASIC_RW_10_64 = basic literacy rate, ages 10-64. Bars start at 0% on a shared y-axis.",
        f"Age brackets in source table ({'; '.join(ranges)}). Age-disaggregated data is national (PH) only.",
    ], top=0.92)


def plot_regional_sex_gap_2024(q2_gap_df: pd.DataFrame, out_path=None):
    """Fig 3 (Q2): 2024 regional Male - Female FUNC_RWCC gap, sorted by |gap|."""
    geo = _validate(q2_gap_df, ["gap_2024"], "q2_region_sex_gap_by_year", need_geo=True)
    _check_bounds(q2_gap_df["gap_2024"], -100, 100, "gap_2024")
    ph_s = q2_gap_df[q2_gap_df[geo] == "PH"]["gap_2024"].dropna()
    ph = float(ph_s.iloc[0]) if not ph_s.empty else None
    reg = q2_gap_df[q2_gap_df[geo] != "PH"].dropna(subset=["gap_2024"]).copy()
    if reg.empty:
        _fail("q2_region_sex_gap_by_year: no regional gap_2024 rows.")
    reg = reg.assign(_abs=reg["gap_2024"].abs()).sort_values(["_abs", geo], ascending=[True, False]).reset_index(drop=True)

    theme.set_style()
    fig, ax = plt.subplots(figsize=(10.5, 7.6))
    codes, gaps, y = reg[geo].astype(str).tolist(), reg["gap_2024"].to_numpy(float), np.arange(len(reg))
    ax.barh(y, gaps, height=0.72, color=[theme.SEX_COLORS["Male" if g >= 0 else "Female"] for g in gaps], zorder=3)
    ax.axvline(0, color=theme.INK, lw=1.1, zorder=4)
    if ph is not None:
        _ref_line(ax, ph, f"National (PH): {ph:+.1f} pp", theme.MUTED, zorder=2)

    span, wid = max(float(np.max(np.abs(gaps))), abs(ph or 0.0), 1.0), len(reg) - 1
    for i, g in enumerate(gaps):
        ax.text(g + (span * 0.025 if g >= 0 else -span * 0.025), i, f"{g:+.1f} pp",
                va="center", ha="left" if g >= 0 else "right", fontsize=8.5,
                fontweight="bold" if i == wid else "normal", color=theme.INK, zorder=5, bbox=theme.BBOX)

    ax.set_yticks(y, codes)
    ax.get_yticklabels()[wid].set_fontweight("bold")
    pad = max(1.5, 0.24 * span)
    ax.set(xlim=(min(float(gaps.min()), ph or 0.0, 0.0) - pad, max(float(gaps.max()), ph or 0.0, 0.0) + pad),
           xlabel="Male - Female FUNC_RWCC gap (percentage points)", ylabel="Region (sorted widest to narrowest |gap|)")
    ax.grid(axis="y", alpha=0)
    ax.set_title("2024 Regional Functional Literacy Sex Gap (Male - Female)", pad=24)

    handles = [Patch(facecolor=theme.SEX_COLORS["Female"], label="Female higher (negative gap)"),
               Patch(facecolor=theme.SEX_COLORS["Male"], label="Male higher (positive gap)")]
    if ph is not None:
        handles.append(Line2D([0], [0], color=theme.MUTED, lw=1.3, ls=(0, (4, 3)), label="National gap (PH)"))
    ax.legend(handles=handles, loc="lower left", fontsize=8.5)
    return _finish(fig, out_path, [
        f"Gap = Male minus Female rate (pp); bars anchor at 0. Widest gap: {codes[wid]} ({gaps[wid]:+.2f} pp).",
        "Negative values indicate higher Female functional literacy. Regions sorted by abs(Male - Female).",
    ])


def plot_bump_chart(df: pd.DataFrame, out_path=None, bottom5=("R09", "ARMM", "R08"), top=("CAR", "NCR")):
    """Fig 4 (Q3): Regional FUNC_RWCC rank 2008-2024; Bottom-5 & leaders highlighted."""
    geo = _validate(df, _wide("rank") + _wide("rate"), "q3_rank_by_year", need_geo=True)
    _check_bounds(df[_wide("rate")].to_numpy().ravel(), 0, 100, "bump rates")
    theme.set_style()

    hi_set = set(bottom5) | set(top)
    rank_vals = df[_wide("rank")].to_numpy(float)
    if np.isnan(rank_vals).all():
        _fail("q3_rank_by_year: all rank values are NaN.")
    n_max = int(np.nanmax(rank_vals))

    fig, ax = plt.subplots(figsize=(11, 7.5))
    for _, r in df[~df[geo].isin(hi_set)].iterrows():
        _draw_series(ax, theme.YEARS, r[_wide("rank")].to_numpy(float), theme.GREY, lw=1.1, alpha=0.7, ms=3, zorder=1)
    for _, r in df[df[geo].isin(hi_set)].iterrows():
        code, ranks = r[geo], r[_wide("rank")].to_numpy(float)
        c = theme.HIGHLIGHT.get(code, theme.INK)
        _draw_series(ax, theme.YEARS, ranks, c, lw=2.8, ms=7, zorder=5)
        for yr, ha, dx in ((theme.YEARS[0], "right", -0.4), (theme.YEARS[-1], "left", 0.4)):
            v = ranks[theme.YEARS.index(yr)]
            if not np.isnan(v):
                ax.text(yr + dx, v, code, color=c, fontsize=10, fontweight="bold", va="center", ha=ha)

    ax.set(ylim=(n_max + 0.6, 0.4), yticks=range(1, n_max + 1), xlim=(2005.5, 2026.5),
           xticks=theme.YEARS, xlabel="FLEMMS survey year (true numeric axis)", ylabel="Rank (1 = highest FUNC_RWCC)")
    ax.grid(axis="x", alpha=0)
    _break_marker(ax)
    ax.set_title("Regional functional literacy rank, 2008-2024", pad=34)
    handles = [Line2D([0], [0], color=theme.INK, lw=2.5, label="Highlighted region"),
               Line2D([0], [0], color=theme.GREY, lw=1.5, label="Other regions"),
               Line2D([0], [0], color=theme.INK, lw=2.5, ls=(0, (4, 3)), label="Across definition reset")]
    ax.legend(handles=handles, loc="upper center", fontsize=8.5, ncol=3, bbox_to_anchor=(0.5, -0.09))
    return _finish(fig, out_path, [
        theme.R08_NOTE, theme.BREAK_NOTE,
        f"Highlighted: Bottom-5 ({', '.join(bottom5)}) and leaders ({', '.join(top)}). "
        f"Ranks use method='min'; 2013 has {int(df['rank_2013'].notna().sum())} ranked regions.",
    ])


def plot_heatmap(df: pd.DataFrame, out_path=None):
    """Fig 5 (Q3): Region x year heatmap of FUNC_RWCC; R08 2013 marked excluded."""
    geo = _validate(df, _wide("rate"), "q3_rank_by_year", need_geo=True)
    theme.set_style()
    plt.rcParams["axes.grid"] = False

    data = df.sort_values("rate_2024", ascending=False, na_position="last").reset_index(drop=True)
    _check_bounds(data[_wide("rate")].to_numpy().ravel(), 0, 100, "heatmap rates")
    mat = data[_wide("rate")].to_numpy(float)
    if np.isnan(mat).all():
        _fail("q3_rank_by_year: all heatmap rates are NaN.")
    cmap = plt.get_cmap("RdPu").copy()
    cmap.set_bad(theme.BAD_CELL)
    vmin, vmax = np.nanmin(mat), np.nanmax(mat)
    denom = (vmax - vmin) or 1.0

    fig, ax = plt.subplots(figsize=(8, 8.5))
    im = ax.imshow(np.ma.masked_invalid(mat), cmap=cmap, aspect="auto", vmin=vmin, vmax=vmax)
    for i in range(mat.shape[0]):
        for j, yr in enumerate(theme.YEARS):
            v = mat[i, j]
            if np.isnan(v):
                lbl = "excl." if (data.loc[i, geo] == "R08" and yr == 2013) else "n/a"
                ax.text(j, i, lbl, ha="center", va="center", fontsize=8.5, color=theme.MUTED, style="italic")
                ax.add_patch(plt.Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False, hatch="///", edgecolor=theme.HATCH_EDGE, lw=0))
            else:
                ax.text(j, i, f"{v:.1f}", ha="center", va="center", fontsize=8.5,
                        color="white" if (v - vmin) / denom > 0.55 else theme.INK)

    ax.axvline(2.5, color="black", lw=2, ls=(0, (4, 3)))
    ax.set_xticks(range(4), [str(y) if y != 2024 else "2024*" for y in theme.YEARS])
    ax.set_yticks(range(len(data)), data[geo])
    ax.xaxis.tick_top()
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.colorbar(im, ax=ax, fraction=0.045, pad=0.03).set_label("FUNC_RWCC rate (%)")
    ax.set_title("Functional literacy rate by region and survey year", pad=34)
    return _finish(fig, out_path, [
        "* 2024 follows the definition reset (PSA Board Resolution No. 13, s. 2024; dashed line).",
        "R08 2013 excluded (Typhoon Yolanda). Regions sorted by 2024 rate.",
    ], categorical=True)


def plot_national_trend(df: pd.DataFrame, out_path=None,
                        indicators=("FUNC_RWCC", "BASIC_RW"), sexes=("Both", "Male", "Female")):
    """Fig 6 (Q2/Q3): National FUNC_RWCC & BASIC_RW trend (by sex if available)."""
    _validate(df, ["indicator", "year", "rate"], "national_series_2008_2024")
    _check_bounds(df["rate"], 0, 100, "national rate")
    theme.set_style()

    plot_df = df.copy()
    has_sex = "sex" in plot_df.columns
    if not has_sex:
        plot_df["sex"], sexes = "Both", ("Both",)

    fig, axes = plt.subplots(1, len(indicators), figsize=(11, 5.2))
    for ax, ind in zip(np.atleast_1d(axes), indicators):
        sub = plot_df[plot_df["indicator"] == ind]
        if sub.empty:
            _fail(f"national_series: no rows for '{ind}'.")
        breaks = {theme.BREAK_SEG} if ind == "FUNC_RWCC" else set()
        if "age_base" in sub.columns:
            ab = sub.drop_duplicates("year").set_index("year")["age_base"].to_dict()
            breaks |= {(a, b) for a, b in zip(theme.YEARS[:-1], theme.YEARS[1:])
                       if pd.notna(ab.get(a)) and pd.notna(ab.get(b)) and ab[a] != ab[b]}
        for sex in sexes:
            s = sub[sub["sex"] == sex].set_index("year")["rate"].reindex(theme.YEARS)
            if not s.isna().all():
                _draw_series(ax, theme.YEARS, s.to_numpy(float), theme.SEX_COLORS[sex], lw=2.4, ms=6, breaks=breaks, zorder=3)
                if not np.isnan(s.iloc[-1]):
                    ax.text(2024.4, s.iloc[-1], sex, color=theme.SEX_COLORS[sex], fontsize=9, fontweight="bold", va="center")
        if ind == "FUNC_RWCC":
            _break_marker(ax)
        ax.set(xlim=(2006.5, 2027.5), xticks=theme.YEARS, xlabel="FLEMMS survey year", ylabel="Rate (%)")
        ax.set_title(ind, pad=30 if ind == "FUNC_RWCC" else 6)
        ax.grid(axis="x", alpha=0)

    fig.suptitle(f"National literacy trend {'by sex' if has_sex else '(Both Sexes)'}, 2008-2024",
                 fontsize=14, fontweight="bold", x=0.01, ha="left")
    return _finish(fig, out_path, [
        theme.BREAK_NOTE, "BASIC_RW: dashed segments = age base changes (6+, 10+, 5+); compare slopes, not heights.",
    ], top=0.96)


def plot_small_multiples(df: pd.DataFrame, out_path=None, n_rows=3, n_cols=6):
    """Fig 7 (Q3): 3x6 grid of regional FUNC_RWCC trajectories (2008-2024)."""
    geo = _validate(df, _wide("rate"), "q3_rank_by_year", need_geo=True)
    if len(df) > n_rows * n_cols:
        _fail(f"{len(df)} regions do not fit a {n_rows}x{n_cols} grid.")
    theme.set_style()

    data = df.sort_values("rate_2024", ascending=False, na_position="last")
    _check_bounds(data[_wide("rate")].to_numpy().ravel(), 0, 100, "small-multiple rates")
    allv = data[_wide("rate")].to_numpy(float)
    lo, hi = np.nanmin(allv) - 3, np.nanmax(allv) + 3

    fig, axes = plt.subplots(n_rows, n_cols, figsize=(14, 7.5), sharex=True, sharey=True)
    flat = axes.ravel()
    for ax, (_, r) in zip(flat, data.iterrows()):
        code, vals = r[geo], r[_wide("rate")].to_numpy(float)
        c = theme.HIGHLIGHT.get(code, theme.REGION_DEFAULT)
        _draw_series(ax, theme.YEARS, vals, c, lw=2, ms=4, zorder=3)
        ax.axvline(theme.BREAK_X, color=theme.HATCH_EDGE, ls=(0, (2, 3)), lw=0.8, zorder=0)
        if np.isnan(vals[1]):
            ax.text(2013, lo + 1.5, "excl." if code == "R08" else "n/a", ha="center", fontsize=7, color=theme.MUTED, style="italic")
        ax.set_title(code, fontsize=10, color=c if code in theme.HIGHLIGHT else theme.INK)
        ax.set_xticks(theme.YEARS, [f"'{str(y)[2:]}" for y in theme.YEARS], fontsize=7)
        ax.tick_params(axis="y", labelsize=7)
        ax.grid(axis="x", alpha=0)
    for ax in flat[len(data):]:
        ax.set_visible(False)

    axes[n_rows // 2, 0].set(ylim=(lo, hi), ylabel="FUNC_RWCC rate (%)")
    fig.suptitle("Functional literacy rate by region, 2008-2024", fontsize=14, fontweight="bold", x=0.01, ha="left")
    return _finish(fig, out_path, [
        theme.BREAK_NOTE, theme.R08_NOTE + " Panels sorted by 2024 rate; shared axes; highlighted as in Fig 4.",
    ], top=0.95)


def main(tables: str | Path = DEFAULT_TABLES_DIR, figures: str | Path = DEFAULT_FIGURES_DIR) -> None:
    t, f = Path(tables), Path(figures)
    files = {k: t / name for k, name in [
        ("q1", "q1_region_ranking_2024.csv"),
        ("q2_nat", "q2_sex_age_national_2024.csv"),
        ("q2_gap", "q2_region_sex_gap_by_year.csv"),
        ("q3", "q3_rank_by_year.csv"),
        ("nat", "national_series_2008_2024.csv"),
    ]}
    for p in files.values():
        if not p.exists():
            _fail(f"Missing analysis table: {p}", FileNotFoundError)

    d = {k: pd.read_csv(p) for k, p in files.items()}
    plot_region_ranking_2024(d["q1"], d["nat"], f / "fig1_region_ranking_2024.png")
    plot_age_sex_2024(d["q2_nat"], f / "fig2_age_sex_2024.png")
    plot_regional_sex_gap_2024(d["q2_gap"], f / "fig3_regional_sex_gap_2024.png")
    plot_bump_chart(d["q3"], f / "fig4_rank_bump_chart.png")
    plot_heatmap(d["q3"], f / "fig5_region_year_heatmap.png")
    plot_national_trend(d["nat"], f / "fig6_national_trend_by_sex.png")
    plot_small_multiples(d["q3"], f / "fig7_region_small_multiples.png")
    plt.close("all")
    logger.info("Saved 7 figures (300 DPI) to %s", f.resolve())


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="FLEMMS visualization suite (Figs 1-3 and Figs 4-7).")
    ap.add_argument("--tables", default=str(DEFAULT_TABLES_DIR))
    ap.add_argument("--figures", default=str(DEFAULT_FIGURES_DIR))
    a = ap.parse_args()
    main(a.tables, a.figures)