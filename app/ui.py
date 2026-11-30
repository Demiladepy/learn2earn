"""Visual layer for the LROI app: one theme, one chart style, finding-first section headers.

Design notes (from what wins Kaggle analytics competitions): one focused storyline, every chart
titled with its finding, one consistent visual theme, interactive charts with readable hovers,
and a source line under every figure.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

INK = "#14213d"
NAVY = "#0b1f3a"
BLUE = "#1f5fa8"
SKY = "#8fb3de"
ORANGE = "#d9601a"
SAND = "#f4efe6"
MUTED = "#5b6676"
LINE = "#dfe4ea"
TYPE_COLORS = {"Double gap": "#7a3e9d", "Retention first": ORANGE, "Quality first": BLUE, "Sustain": "#8a96a8"}
FONT = "IBM Plex Sans, Segoe UI, sans-serif"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&family=IBM+Plex+Mono:wght@500&family=IBM+Plex+Serif:wght@600&display=swap');
html, body, [class*="css"], .stMarkdown, .stText, button, input {{ font-family: {FONT}; }}
.block-container {{ padding-top: 3.2rem; max-width: 1180px; }}
h1, h2, h3 {{ font-family: {FONT}; color: {INK}; letter-spacing: -0.01em; }}
.hero {{ background: linear-gradient(135deg, {NAVY} 0%, #173a6b 100%); color: #fff; border-radius: 14px;
         padding: 2rem 2.2rem 1.7rem; margin-bottom: 1.2rem; display: grid; grid-template-columns: 1.6fr 1fr; gap: 2rem; }}
.hero .eyebrow {{ font: 500 .78rem/1 'IBM Plex Mono', monospace; letter-spacing: .12em; text-transform: uppercase; color: {SKY}; }}
.hero h1 {{ color: #fff; font-family: 'IBM Plex Serif', Georgia, serif; font-size: 2.5rem; line-height: 1.1; margin: .5rem 0 .7rem; }}
.hero p {{ color: #dbe5f2; font-size: 1.05rem; line-height: 1.55; margin: 0 0 .6rem; max-width: 60ch; }}
.hero .team {{ color: {SKY}; font-size: .86rem; }}
.hero .team a {{ color: #fff; }}
.hero .big {{ background: rgba(255,255,255,.07); border: 1px solid rgba(255,255,255,.16); border-radius: 12px; padding: 1.2rem 1.3rem;
              align-self: center; }}
.hero .big b {{ display: block; font: 600 2.15rem/1.1 'IBM Plex Mono', monospace; color: #ffb27a; white-space: nowrap; }}
.hero .big span {{ color: #dbe5f2; font-size: .95rem; line-height: 1.45; }}
@media (max-width: 760px) {{ .hero {{ grid-template-columns: 1fr; padding: 1.4rem 1.2rem; }} .hero h1 {{ font-size: 1.9rem; }} }}
.kpis {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: .8rem; margin: .2rem 0 1.2rem; }}
@media (max-width: 760px) {{ .kpis {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
.kpi {{ background: #fff; border: 1px solid {LINE}; border-radius: 10px; padding: .9rem 1rem; }}
.kpi b {{ display: block; font: 600 1.55rem/1.15 'IBM Plex Mono', monospace; color: {BLUE}; }}
.kpi span {{ display: block; color: {MUTED}; font-size: .85rem; line-height: 1.35; margin-top: .25rem; }}
.finding {{ margin: 1.6rem 0 .2rem; }}
.finding .n {{ font: 500 .75rem/1 'IBM Plex Mono', monospace; letter-spacing: .1em; color: {ORANGE}; text-transform: uppercase; }}
.finding h3 {{ font-size: 1.45rem; margin: .35rem 0 .3rem; }}
.finding p {{ color: {MUTED}; margin: 0; max-width: 78ch; line-height: 1.55; }}
.src {{ color: #8a94a3; font-size: .76rem; margin: -.4rem 0 .8rem; }}
.judges {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: .8rem; margin: 0 0 1.3rem; }}
@media (max-width: 760px) {{ .judges {{ grid-template-columns: 1fr; }} }}
.judge {{ background: {SAND}; border-radius: 10px; padding: .85rem 1rem; }}
.judge .who {{ font: 500 .72rem/1 'IBM Plex Mono', monospace; letter-spacing: .1em; text-transform: uppercase; color: {ORANGE}; }}
.judge p {{ margin: .35rem 0 0; color: {INK}; font-size: .92rem; line-height: 1.45; }}
.cta {{ display: flex; gap: .6rem; flex-wrap: wrap; margin: -.4rem 0 1.2rem; }}
.cta a {{ text-decoration: none; font-weight: 600; font-size: .9rem; padding: .5rem .9rem; border-radius: 999px; border: 1px solid {BLUE}; color: {BLUE}; }}
.cta a.primary {{ background: {ORANGE}; border-color: {ORANGE}; color: #fff; }}
.badge {{ display: inline-block; padding: .25rem .6rem; border-radius: 999px; font-size: .8rem; font-weight: 600; margin-right: .4rem; }}
.callout {{ background: {SAND}; border-left: 4px solid {ORANGE}; border-radius: 8px; padding: .9rem 1.1rem; margin: .6rem 0 1rem; color: {INK}; }}
[data-testid="stMetric"] {{ background: #fff; border: 1px solid {LINE}; border-radius: 10px; padding: .7rem .9rem; }}
[data-testid="stMetricValue"] {{ font-family: 'IBM Plex Mono', monospace; color: {INK}; }}
.stTabs [data-baseweb="tab-list"] {{ gap: .3rem; border-bottom: 1px solid {LINE}; }}
.stTabs [data-baseweb="tab"] {{ font-weight: 600; padding: .5rem .9rem; }}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def hero(big: str, team_html: str) -> None:
    st.markdown(f"""
<div class="hero">
  <div>
    <div class="eyebrow">Team Oyster · 10Alytics Global Hackathon 2026 · Education Track</div>
    <h1>Learning Return on Investment</h1>
    <p>Governments are paying for school years that produce no learning. LROI puts a dollar figure on that waste,
    shows where the next education dollar earns the biggest return, and proves which countries to invest in first.</p>
    <div class="team">{team_html}</div>
  </div>
  <div class="big"><b>{big}</b><span>of public primary and secondary spending a year buys schooling but no measured learning</span></div>
</div>""", unsafe_allow_html=True)


def kpis(items: list[tuple[str, str]]) -> None:
    cells = "".join(f'<div class="kpi"><b>{v}</b><span>{label}</span></div>' for v, label in items)
    st.markdown(f'<div class="kpis">{cells}</div>', unsafe_allow_html=True)


def judges(items: list[tuple[str, str]]) -> None:
    cells = "".join(f'<div class="judge"><div class="who">{w}</div><p>{t}</p></div>' for w, t in items)
    st.markdown(f'<div class="judges">{cells}</div>', unsafe_allow_html=True)


def cta(links: list[tuple[str, str, bool]]) -> None:
    html = "".join(f'<a class="{"primary" if p else ""}" href="{u}" target="_blank">{t}</a>' for t, u, p in links)
    st.markdown(f'<div class="cta">{html}</div>', unsafe_allow_html=True)


def finding(n: str, title: str, text: str) -> None:
    st.markdown(f'<div class="finding"><div class="n">{n}</div><h3>{title}</h3><p>{text}</p></div>', unsafe_allow_html=True)


def source(text: str) -> None:
    st.markdown(f'<div class="src">Source: {text}</div>', unsafe_allow_html=True)


def callout(html: str) -> None:
    st.markdown(f'<div class="callout">{html}</div>', unsafe_allow_html=True)


def badge(text: str, color: str) -> str:
    return f'<span class="badge" style="background:{color}1f;color:{color}">{text}</span>'


def _layout(fig: go.Figure, height: int = 440, **kw) -> go.Figure:
    fig.update_layout(template="plotly_white", height=height, font=dict(family=FONT, size=13, color=INK),
                      margin=dict(l=10, r=10, t=10, b=10), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      hoverlabel=dict(font=dict(family=FONT)), legend=dict(orientation="h", y=1.02, x=0, yanchor="bottom"), **kw)
    fig.update_xaxes(gridcolor=LINE, zeroline=False)
    fig.update_yaxes(gridcolor=LINE, zeroline=False)
    return fig


def show(fig: go.Figure) -> None:
    # topojsonURL: world outlines are served by this app (app/static), not fetched from cdn.plot.ly
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False, "topojsonURL": "app/static/"})


# ---------------------------------------------------------------- charts
def world_map(d: pd.DataFrame) -> go.Figure:
    d = d.dropna(subset=["waste_share"])
    fig = go.Figure(go.Choropleth(
        locations=d["iso3"], z=100 * d["waste_share"], text=d["entity"],
        colorscale=[[0, "#e8eef7"], [0.35, SKY], [0.65, "#e3925a"], [1, "#9c3510"]], zmin=10, zmax=60,
        marker_line_color="#ffffff", marker_line_width=0.4,
        colorbar=dict(title=dict(text="% of school time<br>without learning", font=dict(size=11)), ticksuffix="%", len=0.75, thickness=12),
        customdata=np.stack([d["eyrs"], d["lays"], d["type"].fillna("n/a")], axis=-1),
        hovertemplate="<b>%{text}</b><br>%{z:.0f}% of school time without learning<br>"
                      "Expected years %{customdata[0]:.1f} · learning-adjusted %{customdata[1]:.1f}<br>Type: %{customdata[2]}<extra></extra>"))
    fig.update_geos(showframe=False, showcoastlines=False, projection_type="natural earth", bgcolor="rgba(0,0,0,0)",
                    showcountries=True, countrycolor="#ffffff", lataxis_range=[-58, 85])
    return _layout(fig, 470)


def access_vs_learning(d: pd.DataFrame) -> go.Figure:
    d = d.dropna(subset=["eyrs", "lays"])
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[0, 14.5], y=[0, 14.5], mode="lines", line=dict(color="#9aa5b4", dash="dot"),
                             name="Every school year becomes learning", hoverinfo="skip"))
    for t, g in d.groupby(d["type"].fillna("No enrolment data")):
        fig.add_trace(go.Scatter(
            x=g["eyrs"], y=g["lays"], mode="markers", name=t, text=g["entity"],
            marker=dict(size=np.clip(np.sqrt(g["school_age_pop"].fillna(1e5)) / 220, 6, 34), color=TYPE_COLORS.get(t, "#bbb"),
                        line=dict(color="#fff", width=0.8), opacity=0.85),
            hovertemplate="<b>%{text}</b><br>Expected years %{x:.1f}<br>Learning-adjusted %{y:.1f}<extra>" + t + "</extra>"))
    _layout(fig, 470)
    fig.update_xaxes(title="Expected years of school", range=[3, 14.5])
    fig.update_yaxes(title="Learning-adjusted years", range=[1, 13.5])
    return fig


def cost_per_lays(roi: pd.DataFrame, best: float, n: int = 25) -> go.Figure:
    e = roi.dropna(subset=["bau_cost_per_lays"]).nlargest(n, "school_age_pop").sort_values("bau_cost_per_lays")
    fig = go.Figure()
    for _, r in e.iterrows():
        fig.add_shape(type="line", x0=best, x1=r["bau_cost_per_lays"], y0=r["entity"], y1=r["entity"], line=dict(color="#c9d3df", width=3))
    fig.add_trace(go.Scatter(x=e["bau_cost_per_lays"], y=e["entity"], mode="markers", name="Today: public cost per learning-adjusted year",
                             marker=dict(size=11, color=BLUE), customdata=e["best_buy_multiple"],
                             hovertemplate="<b>%{y}</b><br>$%{x:,.0f} per learning-adjusted year<br>%{customdata:.1f}x the best-buy cost<extra></extra>"))
    fig.add_vline(x=best, line=dict(color=ORANGE, width=2))
    fig.add_annotation(x=np.log10(best), y=0.02, yref="paper", text=f" Best buys ≈ ${best:.0f}", showarrow=False,
                       font=dict(color=ORANGE, size=12), xanchor="left", bgcolor="rgba(255,255,255,.85)")
    _layout(fig, 640, showlegend=False)
    hi = float(e["bau_cost_per_lays"].max()) * 1.4
    fig.update_xaxes(type="log", title="USD per learning-adjusted year (log scale)", range=[np.log10(20), np.log10(max(hi, 1500))],
                     tickvals=[30, 100, 300, 1000, 3000], ticktext=["$30", "$100", "$300", "$1,000", "$3,000"])
    fig.update_yaxes(title=None)
    return fig


def rank_ranges(cert: pd.DataFrame, n: int = 25) -> go.Figure:
    d = cert.sort_values(["worst_rank", "point_rank"]).head(n).iloc[::-1]
    tight = d["worst_rank"] <= 20
    fig = go.Figure()
    fig.add_trace(go.Bar(y=d["entity"], x=d["worst_rank"] - d["best_rank"] + 1, base=d["best_rank"] - 0.5, orientation="h",
                         marker=dict(color=np.where(tight, BLUE, "#c3d0e2")), name="Proven rank range",
                         customdata=np.stack([d["best_rank"], d["worst_rank"]], axis=-1),
                         hovertemplate="<b>%{y}</b><br>Proven rank between %{customdata[0]} and %{customdata[1]}<extra></extra>"))
    fig.add_trace(go.Scatter(y=d["entity"], x=d["point_rank"], mode="markers", name="Rank at mid weights",
                             marker=dict(color=INK, size=8, symbol="diamond"),
                             hovertemplate="<b>%{y}</b><br>Rank %{x} at mid-range weights<extra></extra>"))
    for x, lab in [(10.5, "top 10"), (20.5, "top 20")]:
        fig.add_vline(x=x, line=dict(color="#9aa5b4", dash="dash", width=1))
        fig.add_annotation(x=x, y=1.03, yref="paper", text=lab, showarrow=False, font=dict(size=11, color=MUTED), xanchor="left")
    _layout(fig, 640)
    fig.update_xaxes(title="Priority rank (1 = act first)", range=[0, d["worst_rank"].max() + 2])
    return fig


def retention_cliff(ret: pd.DataFrame, n: int = 15) -> go.Figure:
    e = ret.dropna(subset=["transition_gap_f", "transition_gap_m"]).nlargest(n, "transition_gap").iloc[::-1]
    fig = go.Figure()
    for _, r in e.iterrows():
        fig.add_shape(type="line", x0=r["transition_gap_m"], x1=r["transition_gap_f"], y0=r["entity"], y1=r["entity"],
                      line=dict(color="#d5dbe3", width=3))
    fig.add_trace(go.Scatter(x=e["transition_gap_f"], y=e["entity"], mode="markers", name="Girls", marker=dict(size=11, color=ORANGE),
                             hovertemplate="<b>%{y}</b><br>Girls lose %{x:.0f} points<extra></extra>"))
    fig.add_trace(go.Scatter(x=e["transition_gap_m"], y=e["entity"], mode="markers", name="Boys", marker=dict(size=11, color=BLUE),
                             hovertemplate="<b>%{y}</b><br>Boys lose %{x:.0f} points<extra></extra>"))
    _layout(fig, 470)
    fig.update_xaxes(title="Drop in net enrolment from primary to secondary (percentage points)")
    return fig


def forecast_2030(fc: pd.DataFrame, target: float, n: int = 20) -> go.Figure:
    d = fc.sort_values("ner_sec_2030").head(n).iloc[::-1]
    fig = go.Figure()
    for _, r in d.iterrows():
        fig.add_shape(type="line", x0=r["ner_sec_2030_lo"], x1=r["ner_sec_2030_hi"], y0=r["entity"], y1=r["entity"],
                      line=dict(color="#c3d0e2", width=7))
    fig.add_trace(go.Scatter(x=d["y0"], y=d["entity"], mode="markers", name="Latest observed", marker=dict(color="#8a96a8", size=8),
                             customdata=d["y0_year"], hovertemplate="<b>%{y}</b><br>%{x:.0f}% in %{customdata}<extra></extra>"))
    fig.add_trace(go.Scatter(x=d["ner_sec_2030"], y=d["entity"], mode="markers", name="2030 forecast (bar: 80% interval)",
                             marker=dict(color=ORANGE, size=10),
                             hovertemplate="<b>%{y}</b><br>2030 forecast %{x:.0f}%<extra></extra>"))
    fig.add_vline(x=target, line=dict(color=INK, dash="dash", width=1))
    _layout(fig, 560)
    fig.update_xaxes(title="Secondary net enrolment, %", range=[0, 100])
    return fig
