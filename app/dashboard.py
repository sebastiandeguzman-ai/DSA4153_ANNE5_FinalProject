"""FLEMMS Functional Literacy Dashboard (Streamlit + Plotly, pure Python).

A thin, read-only presentation layer over outputs/tables/*.csv. Nothing is recomputed
here beyond small presentation measures (see data_layer.py). Launch with:

    python run_dashboard.py            (applies the project theme)
    streamlit run app/dashboard.py     (default Streamlit theme + the CSS below)
"""
from __future__ import annotations

import inspect
import re
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import data_layer as dl

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TABLES = ROOT / "outputs" / "tables"
TEST_RESULTS = ROOT / "docs" / "test_results.txt"

# ---- Palette (mirrors viz.py so the dashboard and the PNG figures match) -------------
BG, INK, MUTED, GREY, GRID = "#fff5f9", "#3d1f33", "#7a5a6b", "#c9a9bd", "#f1dce7"
ACCENT, NIR_PINK, REGION_DEFAULT = "#b0124f", "#f0509a", "#8d6e82"
SEX_COLORS = {"Male": "#6a1b6e", "Female": "#f0509a", "Both": "#8d6e82"}
SELECT_COLORS = ["#b0124f", "#6a1b6e", "#f0509a", "#4a148c", "#ec407a", "#a64ca6", "#ff8fb8", "#8d6e82"]
HEAT_SCALE = [[0.0, "#fde0ee"], [0.5, "#ec407a"], [1.0, "#4a148c"]]
FONT = "Inter, Segoe UI, Helvetica, Arial, sans-serif"
BREAK_X = 2021.5
SOURCE = "Source: PSA FLEMMS 2008, 2013, 2019, 2024 PUFs. FUNC_RWCC = functional literacy rate, ages 10-64."
RESET_NOTE = ("Dashed segments and the shaded band mark the 2019-2024 definition reset "
              "(PSA Board Resolution No. 13, s. 2024). 2024 values are indicative and are not "
              "directly comparable with earlier waves.")

# Edit these so the "Reproduce" tab matches your README exactly.
REPRO_STEPS = """python -m venv .venv && source .venv/bin/activate      # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
pytest -q
python src/viz.py --tables outputs/tables --figures outputs/figures
python run_dashboard.py"""

st.set_page_config(page_title="FLEMMS Functional Literacy Dashboard", page_icon="📊",
                   layout="wide", initial_sidebar_state="expanded")

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
h1, h2, h3, h4, p, label, .stMarkdown {{ font-family: {FONT}; }}
.block-container {{ padding-top: 1.4rem; max-width: 1280px; }}
[data-testid="stMetric"] {{ background:#ffffff; border:1px solid #efd3e2; border-left:5px solid {ACCENT};
    border-radius:10px; padding:14px 16px; box-shadow:0 1px 3px rgba(61,31,51,.08); }}
[data-testid="stMetricLabel"] p {{ color:{MUTED}; font-weight:600; font-size:.78rem;
    text-transform:uppercase; letter-spacing:.04em; }}
.hero {{ background:linear-gradient(120deg,#3d1f33 0%,#6a1b6e 55%,#b0124f 100%); color:#ffffff;
    padding:22px 28px; border-radius:14px; margin-bottom:18px; }}
.hero h1 {{ color:#ffffff; font-size:1.65rem; margin:0 0 4px 0; padding:0; }}
.hero p {{ color:#f7dbe9; margin:0; font-size:.93rem; }}
.callout {{ background:#ffffff; border:1px solid #efd3e2; border-left:5px solid {NIR_PINK};
    border-radius:10px; padding:12px 16px; color:{INK}; font-size:.9rem; line-height:1.5; }}
.callout b {{ color:{ACCENT}; }}
.stTabs [data-baseweb="tab-list"] {{ gap:6px; }}
.stTabs [data-baseweb="tab"] {{ background:#ffffff; border-radius:8px 8px 0 0; padding:8px 18px; }}
.stTabs [aria-selected="true"] {{ background:{ACCENT}; }}
.stTabs [aria-selected="true"] p {{ color:#ffffff; }}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ---- Small helpers -------------------------------------------------------------------
def _stretch(fn) -> dict:
    """Full-width keyword that works across Streamlit versions."""
    try:
        params = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return {}
    if "use_container_width" in params:
        return {"use_container_width": True}
    if "width" in params:
        return {"width": "stretch"}
    return {}


PLOT_KW, TABLE_KW = _stretch(st.plotly_chart), _stretch(st.dataframe)


def show(fig: go.Figure, key: str) -> None:
    st.plotly_chart(fig, theme=None, key=key, config={"displaylogo": False}, **PLOT_KW)


def style(fig: go.Figure, title: str, subtitle: str | None = None, height: int = 440, legend: bool = True) -> go.Figure:
    text = f"<b>{title}</b>" + (f"<br><sup>{subtitle}</sup>" if subtitle else "")
    fig.update_layout(
        title=dict(text=text, x=0.0, xanchor="left", font=dict(size=17, color=INK)),
        font=dict(family=FONT, color=INK, size=13), paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
        height=height, margin=dict(l=10, r=24, t=84, b=48), showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor=INK, font=dict(color="#ffffff", family=FONT)),
    )
    fig.update_xaxes(showline=True, linecolor=GREY, gridcolor=GRID, zeroline=False)
    fig.update_yaxes(gridcolor=GRID, zeroline=False)
    return fig


def year_axis(fig: go.Figure) -> None:
    fig.update_xaxes(tickmode="array", tickvals=dl.YEARS, ticktext=[str(y) for y in dl.YEARS], range=[2006.5, 2025.5])


def mark_reset(fig: go.Figure, enabled: bool) -> None:
    if not enabled:
        return
    fig.add_vrect(x0=dl.BREAK_SEG[0], x1=dl.BREAK_SEG[1], fillcolor=NIR_PINK, opacity=0.07, line_width=0, layer="below")
    fig.add_vline(x=BREAK_X, line_dash="dot", line_color=MUTED, line_width=1)
    fig.add_annotation(x=BREAK_X, y=0.02, yref="paper", text="Definition reset", showarrow=False,
                       yanchor="bottom", font=dict(size=11, color=MUTED))


def _clean(values) -> list:
    return [None if (v is None or (isinstance(v, float) and np.isnan(v))) else float(v) for v in values]


def add_trend(fig: go.Figure, years, values, name: str, color: str, width: float = 2.8,
              legend: bool = True, fmt: str = "%{y:.1f}%", opacity: float = 1.0, ms: int = 8) -> None:
    """Solid line up to 2019, dashed 2019->2024; gaps (NaN) are never bridged."""
    years, ys = list(years), _clean(values)
    pre = [i for i, x in enumerate(years) if x <= dl.BREAK_SEG[0]]
    post = [i for i, x in enumerate(years) if x >= dl.BREAK_SEG[0]]
    hover = f"<b>{name}</b><br>%{{x}}: {fmt}<extra></extra>"
    fig.add_trace(go.Scatter(x=[years[i] for i in pre], y=[ys[i] for i in pre], mode="lines+markers", name=name,
                             legendgroup=name, showlegend=legend, connectgaps=False, opacity=opacity,
                             line=dict(color=color, width=width), marker=dict(size=ms, color=color),
                             hovertemplate=hover))
    fig.add_trace(go.Scatter(x=[years[i] for i in post], y=[ys[i] for i in post], mode="lines+markers", name=name,
                             legendgroup=name, showlegend=False, connectgaps=False, opacity=opacity,
                             line=dict(color=color, width=width, dash="dash"),
                             marker=dict(size=ms, color=color, symbol="circle-open"), hovertemplate=hover))


def color_map(selected: list[str]) -> dict[str, str]:
    return {c: SELECT_COLORS[i % len(SELECT_COLORS)] for i, c in enumerate(selected)}


def age_key(label: str) -> int:
    m = re.search(r"\d+", str(label))
    return int(m.group()) if m else 999


# ---- Charts --------------------------------------------------------------------------
def chart_national(nat: pd.DataFrame, indicator: str, reset: bool) -> go.Figure:
    fig = go.Figure()
    for sex in ("Both", "Male", "Female"):
        d = nat[(nat["indicator"] == indicator) & (nat["sex"] == sex)].sort_values("year")
        if len(d):
            add_trend(fig, d["year"], d["rate"], sex, SEX_COLORS[sex], width=3.2 if sex == "Both" else 2.4)
    mark_reset(fig, reset)
    year_axis(fig)
    fig.update_yaxes(title="Rate (%)", ticksuffix="%")
    return style(fig, f"National {indicator} rate by sex, 2008-2024", "Dashed segments follow the 2019-2024 definition reset")


def chart_ranking_bar(rl: pd.DataFrame, year: int, ph: float, picked: list[str], zoom: bool) -> go.Figure:
    d = rl[(rl["year"] == year)].dropna(subset=["rate"]).sort_values("rate")
    cmap = color_map(picked)
    colors = [cmap.get(r, REGION_DEFAULT) for r in d["region"]]
    names = [dl.region_label(r) for r in d["region"]]
    fig = go.Figure(go.Bar(x=d["rate"], y=d["region"], orientation="h", marker_color=colors, customdata=names,
                           text=[f"{v:.1f}" for v in d["rate"]], textposition="outside", cliponaxis=False,
                           hovertemplate="<b>%{customdata}</b><br>%{x:.1f}%<extra></extra>"))
    if not np.isnan(ph):
        fig.add_vline(x=ph, line_dash="dash", line_color=ACCENT, line_width=1.5)
        fig.add_annotation(x=ph, y=1.0, yref="paper", text=f"Philippines {ph:.1f}%", showarrow=False,
                           yanchor="bottom", font=dict(size=12, color=ACCENT))
    lo = max(0, float(d["rate"].min()) - 6) if (zoom and len(d)) else 0
    fig.update_xaxes(range=[lo, 106 if not zoom else min(104, float(d["rate"].max()) + 6)], title="Functional literacy rate (%)")
    fig.update_yaxes(title="", automargin=True)
    sub = "Axis zoomed to the data range; bar lengths exaggerate differences" if zoom else "Axis starts at 0%"
    return style(fig, f"Regional functional literacy rate, {year}", sub, height=max(420, 26 * len(d) + 130), legend=False)


def chart_bump(rl: pd.DataFrame, picked: list[str], reset: bool) -> go.Figure:
    fig, cmap = go.Figure(), color_map(picked)
    for region, d in rl.groupby("region"):
        d = d.sort_values("year")
        if region in cmap:
            continue
        add_trend(fig, d["year"], d["rank"], str(region), GREY, width=1.2, legend=False, fmt="rank %{y:.0f}", opacity=0.7, ms=5)
    for region in picked:
        d = rl[rl["region"] == region].sort_values("year")
        if len(d):
            add_trend(fig, d["year"], d["rank"], region, cmap[region], width=3.2, fmt="rank %{y:.0f}")
    mark_reset(fig, reset)
    year_axis(fig)
    top = int(np.nanmax(rl["rank"])) if rl["rank"].notna().any() else 18
    fig.update_yaxes(autorange="reversed", dtick=1, range=[top + 0.5, 0.5], title="Rank (1 = highest rate)")
    return style(fig, "Regional rank over time", "Highlighted regions in colour; all others in grey. Gaps are not bridged")


def chart_trends(rl: pd.DataFrame, nat: pd.DataFrame, indicator: str, picked: list[str], reset: bool) -> go.Figure:
    fig, cmap = go.Figure(), color_map(picked)
    for region in picked:
        d = rl[rl["region"] == region].sort_values("year")
        if len(d):
            add_trend(fig, d["year"], d["rate"], region, cmap[region])
    nat_d = nat[(nat["indicator"] == indicator) & (nat["sex"] == "Both")].sort_values("year")
    if len(nat_d):
        add_trend(fig, nat_d["year"], nat_d["rate"], "Philippines", INK, width=2, fmt="%{y:.1f}%")
    mark_reset(fig, reset)
    year_axis(fig)
    fig.update_yaxes(title="Functional literacy rate (%)", ticksuffix="%")
    return style(fig, "Selected regions against the national rate", "Missing waves appear as broken lines")


def chart_heatmap(rl: pd.DataFrame) -> go.Figure:
    wide = rl.pivot(index="region", columns="year", values="rate")
    wide = wide[[y for y in dl.YEARS if y in wide.columns]]
    order = wide[2024].sort_values(ascending=True, na_position="first").index if 2024 in wide.columns else wide.index
    wide = wide.loc[order]
    xs = [str(y) for y in wide.columns]
    fig = go.Figure(go.Heatmap(z=wide.to_numpy(float), x=xs, y=list(wide.index), colorscale=HEAT_SCALE,
                               xgap=2, ygap=2, hoverongaps=False, texttemplate="%{z:.1f}",
                               textfont=dict(size=11), colorbar=dict(title="%", thickness=14),
                               hovertemplate="<b>%{y}</b> %{x}<br>%{z:.1f}%<extra></extra>"))
    for region in wide.index:
        for y in wide.columns:
            if np.isnan(wide.loc[region, y]):
                fig.add_annotation(x=str(y), y=region, text="excl." if (region == "R08" and y == 2013) else "n/a",
                                   showarrow=False, font=dict(size=10, color=MUTED))
    fig.update_xaxes(type="category", side="top", title="")
    fig.update_yaxes(title="", automargin=True)
    return style(fig, "Region x survey wave", "Waves are categorical (unequal spacing); sorted by 2024 rate",
                 height=max(440, 26 * len(wide) + 130), legend=False)


def chart_gap(gap: pd.DataFrame) -> go.Figure:
    geo = dl.geo_col(gap)
    col = [c for c in gap.columns if c.startswith("gap")][0]
    d = gap[gap[geo] != "PH"].dropna(subset=[col]).copy()
    d = d.reindex(d[col].abs().sort_values().index)
    colors = [SEX_COLORS["Male"] if v >= 0 else SEX_COLORS["Female"] for v in d[col]]
    fig = go.Figure(go.Bar(x=d[col], y=d[geo], orientation="h", marker_color=colors,
                           customdata=[dl.region_label(r) for r in d[geo]],
                           text=[f"{v:+.1f}" for v in d[col]], textposition="outside", cliponaxis=False,
                           hovertemplate="<b>%{customdata}</b><br>Male - Female: %{x:+.2f} pp<extra></extra>"))
    fig.add_vline(x=0, line_color=INK, line_width=1)
    fig.update_xaxes(title="Male - Female (percentage points)")
    fig.update_yaxes(title="", automargin=True)
    return style(fig, "Regional sex gap in functional literacy, 2024",
                 "Purple: males higher. Pink: females higher. Sorted by size of gap",
                 height=max(420, 26 * len(d) + 130), legend=False)


def chart_age_sex(q2n: pd.DataFrame, indicator: str) -> go.Figure:
    d = q2n[q2n["indicator"] == indicator].copy()
    d = d.reindex(sorted(d.index, key=lambda i: age_key(d.loc[i, "age_group"])))
    fig = go.Figure()
    for sex in ("Male", "Female"):
        fig.add_trace(go.Bar(x=d["age_group"], y=d[sex], name=sex, marker_color=SEX_COLORS[sex],
                             hovertemplate=f"<b>{sex}</b><br>%{{x}}: %{{y:.1f}}%<extra></extra>"))
    fig.update_layout(barmode="group", bargap=0.25)
    fig.update_yaxes(title="Rate (%)", ticksuffix="%", rangemode="tozero")
    fig.update_xaxes(title="Age group")
    return style(fig, f"{indicator} by age group and sex, 2024", "Indicative 2024 values")


# ---- Data ----------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def get_tables(path: str, stamp: float) -> dict:
    return dl.load_tables(path)


with st.sidebar:
    st.markdown("### FLEMMS Dashboard")
    st.caption("DSA4153 Final Project - Functional literacy of Filipinos, 2008-2024")
    with st.expander("Data location"):
        tables_path = st.text_input("Tables folder", value=str(DEFAULT_TABLES))

try:
    T = get_tables(tables_path, dl.tables_stamp(tables_path))
except dl.MissingTablesError as exc:
    st.error(str(exc))
    st.info("Generate the analysis tables first (see the Reproduce steps in the README), then refresh this page.")
    st.stop()

nat, q2n, gap = T["nat"], T["q2_nat"], T["q2_gap"]
RL = dl.regional_long(T["q3"])
indicators = sorted(nat["indicator"].unique().tolist())
regions_by_rate = RL[RL["year"] == 2024].dropna(subset=["rate"]).sort_values("rate", ascending=False)["region"].tolist()
if not regions_by_rate:
    regions_by_rate = sorted(RL["region"].unique().tolist())
years_with_data = [y for y in dl.YEARS if RL[(RL["year"] == y)]["rate"].notna().any()]

with st.sidebar:
    st.markdown("#### Filters")
    indicator = st.selectbox("Indicator", indicators, index=indicators.index("FUNC_RWCC") if "FUNC_RWCC" in indicators else 0,
                             help="FUNC_RWCC = functional literacy rate, ages 10-64")
    year = st.selectbox("Ranking year", years_with_data, index=len(years_with_data) - 1)
    default_pick = [r for r in ("NCR", "CAR", "R08", "R09", "ARMM") if r in regions_by_rate]
    picked = st.multiselect("Highlight regions", regions_by_rate, default=default_pick, format_func=dl.region_label)
    reset = st.checkbox("Show definition-reset band", value=True)
    zoom = st.checkbox("Zoom ranking axis to data", value=False,
                       help="Off by default: bars start at 0% so differences are not exaggerated.")
    st.markdown("---")
    st.caption("Read-only view of outputs/tables. Nothing is recomputed in the dashboard.")

K = dl.kpis(T, indicator)
ph_rate = dl.national_value(nat, indicator, "Both", year)

st.markdown(
    "<div class='hero'><h1>Functional Literacy in the Philippines</h1>"
    "<p>Regional and national functional literacy rates from the PSA FLEMMS waves (2008, 2013, 2019, 2024) - "
    "reproducible results from the project's analysis tables.</p></div>", unsafe_allow_html=True)

tab_over, tab_rank, tab_trend, tab_gap, tab_repro = st.tabs(
    ["Overview", "Regional ranking", "Trends", "Sex gap", "Data & reproducibility"])

# ---- Overview ------------------------------------------------------------------------
with tab_over:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("National rate, 2024", f"{K['national_2024']:.1f}%",
              delta=f"{K['change_pp']:+.1f} pp vs 2019", delta_color="off",
              help="Definition reset between 2019 and 2024: the change is indicative, not a like-for-like trend.")
    c2.metric("Highest region, 2024", K["top"][0], delta=f"{K['top'][1]:.1f}%", delta_color="off")
    c3.metric("Lowest region, 2024", K["bottom"][0], delta=f"{K['bottom'][1]:.1f}%", delta_color="off")
    c4.metric("Regional spread, 2024", f"{K['spread_pp']:.1f} pp", help="Highest minus lowest regional rate.")
    left, right = st.columns([2, 1])
    with left:
        show(chart_national(nat, indicator, reset), "nat_trend")
    with right:
        lead = "males higher" if K["national_gap_pp"] > 0 else "females higher"
        st.markdown(
            f"<div class='callout'><b>Key readings</b><br>"
            f"- National {indicator} is <b>{K['national_2024']:.1f}%</b> in 2024 (indicative after the definition reset).<br>"
            f"- <b>{dl.region_label(K['top'][0])}</b> is highest ({K['top'][1]:.1f}%); "
            f"<b>{dl.region_label(K['bottom'][0])}</b> is lowest ({K['bottom'][1]:.1f}%): a spread of {K['spread_pp']:.1f} pp "
            f"across {K['n_regions_2024']} regions.<br>"
            f"- The national Male - Female gap in 2024 is <b>{K['national_gap_pp']:+.1f} pp</b> ({lead}).</div>",
            unsafe_allow_html=True)
        st.markdown("")
        st.markdown(f"<div class='callout'><b>How to read the dashed lines</b><br>{RESET_NOTE}</div>", unsafe_allow_html=True)
    st.caption(SOURCE)

# ---- Regional ranking ----------------------------------------------------------------
with tab_rank:
    if ph_rate != ph_rate:
        st.caption("No national value for this year and indicator; the Philippines reference line is omitted.")
    show(chart_ranking_bar(RL, year, ph_rate, picked, zoom), "rank_bar")
    show(chart_bump(RL, picked, reset), "rank_bump")
    table = (RL[RL["year"] == year].dropna(subset=["rate"]).sort_values("rate", ascending=False)
             .assign(Name=lambda d: d["region"].map(lambda c: dl.REGION_NAMES.get(c, c)))
             .rename(columns={"region": "Region", "rate": "Rate (%)", "rank": "Rank"})[["Rank", "Region", "Name", "Rate (%)"]])
    table["Rate (%)"] = table["Rate (%)"].round(2)
    st.markdown(f"##### Ranking table, {year}")
    st.dataframe(table, hide_index=True, **TABLE_KW)
    st.download_button("Download ranking (CSV)", table.to_csv(index=False).encode("utf-8"),
                       file_name=f"ranking_{year}.csv", mime="text/csv")
    st.caption(RESET_NOTE)

# ---- Trends --------------------------------------------------------------------------
with tab_trend:
    if not picked:
        st.info("Choose at least one region in the sidebar to draw regional trend lines.")
    else:
        show(chart_trends(RL, nat, indicator, picked, reset), "trend_lines")
    show(chart_heatmap(RL), "trend_heat")
    ch = dl.regional_changes(RL).sort_values("2024", ascending=False)
    ch = ch.rename(columns={"change_2008_2019": "Change 2008-2019 (pp)", "change_2019_2024": "Change 2019-2024 (pp, indicative)"})
    st.markdown("##### Change by region")
    st.dataframe(ch.round(2), hide_index=True, **TABLE_KW)
    st.caption("2008 to 2019 is the comparable period. 2019 to 2024 crosses the definition reset. " + RESET_NOTE)

# ---- Sex gap -------------------------------------------------------------------------
with tab_gap:
    show(chart_gap(gap), "gap_bar")
    ind2 = sorted(q2n["indicator"].unique().tolist())
    pick2 = st.radio("Indicator for the age profile", ind2, index=ind2.index("FUNC_RWCC") if "FUNC_RWCC" in ind2 else 0, horizontal=True)
    show(chart_age_sex(q2n, pick2), "age_sex")
    st.caption("Gap = Male minus Female, in percentage points. 2024 values are indicative (definition reset).")

# ---- Data & reproducibility ----------------------------------------------------------
with tab_repro:
    st.markdown("##### Data quality checks (run live on the loaded tables)")
    qc = dl.quality_checks(T)
    n_fail = int((qc["Result"] == "FAIL").sum())
    (st.success if n_fail == 0 else st.error)(
        "All automated checks passed." if n_fail == 0 else f"{n_fail} check(s) failed. Review before presenting.")
    st.dataframe(qc, hide_index=True, **TABLE_KW)

    st.markdown("##### Input tables")
    st.dataframe(dl.file_inventory(tables_path), hide_index=True, **TABLE_KW)
    st.caption("Compare the SHA-256 prefixes with a teammate's run to confirm identical outputs.")

    a, b = st.columns(2)
    with a:
        st.markdown("##### Environment")
        env = dl.env_versions()
        st.dataframe(pd.DataFrame({"Component": list(env), "Version": list(env.values())}), hide_index=True, **TABLE_KW)
    with b:
        st.markdown("##### Reproduce from a fresh clone")
        st.code(REPRO_STEPS, language="bash")

    st.markdown("##### Latest test run")
    txt = dl.read_text_if_exists(TEST_RESULTS)
    if txt:
        st.code(txt, language="text")
    else:
        st.info("docs/test_results.txt not found yet. Save it with: pytest -q --cov=src --cov-report=term-missing | tee docs/test_results.txt")
    st.caption(SOURCE)
