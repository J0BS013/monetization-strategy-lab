"""Local presentation components. No network assets or analytical definitions."""

from contextlib import contextmanager
from html import escape

import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

from monetization.runtime import ROOT

PALETTE = ["#2d6d50", "#b78561", "#90aa98", "#6c7c83", "#b7a66d"]
PAGE_META = {
    "Executive Overview": (
        "Overview",
        "The business, in perspective.",
        "Follow recorded collections, pricing and renewal signals in one place.",
    ),
    "Pricing Intelligence": (
        "Pricing",
        "Understand the movement.",
        "Explore observed prices, payment channels and the drivers behind collection changes.",
    ),
    "Retention": (
        "Retention",
        "A longer view of loyalty.",
        "Follow observable renewal opportunities, cohort maturity and subscription survival.",
    ),
    "Forecasting": (
        "Forecasting",
        "Plan with a clearer range.",
        "Compare historical forecasts with actuals and inspect the evidence behind each model.",
    ),
    "Scenario Lab": (
        "Scenario lab",
        "Explore the possibilities.",
        "Turn pricing assumptions into transparent sensitivity scenarios.",
    ),
    "Decision Brief & Quality": (
        "Brief & quality",
        "Evidence into decisions.",
        "Review the decision brief, financial checks and the boundaries of the analysis.",
    ),
}


def setup():
    st.markdown(
        f"<style>{(ROOT / 'app/assets/lab.css').read_text(encoding='utf-8')}</style>",
        unsafe_allow_html=True,
    )
    pio.templates["monetization_lab"] = go.layout.Template(
        layout={
            "colorway": PALETTE,
            "font": {"family": "Segoe UI, Arial, sans-serif", "color": "#39483f", "size": 12},
            "paper_bgcolor": "rgba(0,0,0,0)",
            "plot_bgcolor": "rgba(0,0,0,0)",
            "xaxis": {"showgrid": False, "zeroline": False, "automargin": True},
            "yaxis": {"gridcolor": "#e8ebe3", "zerolinecolor": "#bdc9bd", "automargin": True},
        }
    )
    px.defaults.template = "monetization_lab"
    px.defaults.color_discrete_sequence = PALETTE


def sidebar(page, pages):
    with st.sidebar:
        st.markdown(
            '<div class="lab-brand"><span class="lab-mark"><i></i><i></i><i></i></span>'
            "<div>Monetization<span>STRATEGY LAB</span></div></div>"
            '<div class="lab-sidebar-kicker">RESEARCH WORKSPACE</div>',
            unsafe_allow_html=True,
        )
        for index, (name, target) in enumerate(zip(PAGE_META, pages), 1):
            active = "active" if name == page else "idle"
            with st.container(key=f"nav_{index}_{active}"):
                if st.button(
                    f"{index:02d} · {PAGE_META[name][0]}",
                    key=f"page_{index}",
                    width="stretch",
                    type="tertiary",
                    help=name,
                ):
                    st.switch_page(target)
        st.markdown('<div class="lab-sidebar-rule"></div>', unsafe_allow_html=True)


def header(page):
    short, _, description = PAGE_META[page]
    st.markdown(
        f'<div class="lab-topline"><span>WORKSPACE <b>/</b> {escape(short.upper())}</span>'
        '<span class="lab-private"><i></i> LOCAL & PRIVATE</span></div>',
        unsafe_allow_html=True,
    )
    st.title(page)
    st.markdown(f'<p class="lab-description">{escape(description)}</p>', unsafe_allow_html=True)


def context_bar(run, age_days, currency):
    passed = run.get("qa", {}).get("status") == "PASS"
    status = "Financial checks passed" if passed else "Quality review required"
    st.markdown(
        '<div class="lab-context">'
        f'<span class="lab-status"><i></i>{status}</span>'
        f"<span><b>Coverage</b> {escape(run['coverage_start'])} — {escape(run['coverage_end'])}</span>"
        f"<span><b>As of</b> {escape(run['as_of'])}</span>"
        f"<span><b>Refresh</b> {age_days}d ago</span>"
        f"<span><b>SMU</b> {escape(currency)} · no conversion</span>"
        "</div>",
        unsafe_allow_html=True,
    )


def empty_state():
    with st.container(key="card_empty", border=True):
        st.markdown(
            '<div class="lab-eyebrow">YOUR RESEARCH WORKSPACE</div>', unsafe_allow_html=True
        )
        st.subheader("A clear view starts with trusted data.")
        st.info(
            "Data not loaded — authorized real KKBox data and a successful refresh are required."
        )
        st.write(
            "Connect the official competition files using the local runbook, then complete the validated refresh. Your collections, pricing and retention views will appear here."
        )
        st.markdown(
            '<div class="lab-empty-capabilities"><span>01 &nbsp; Collections & pricing</span><span>02 &nbsp; Retention & forecasts</span><span>03 &nbsp; Scenario exploration</span></div>',
            unsafe_allow_html=True,
        )
        st.caption("Private educational research · No sample business results · Read-only analysis")


@contextmanager
def section(title, description=None, *, key, scope=None):
    with st.container(border=True, key=f"card_{key}"):
        if scope:
            st.markdown(f'<div class="lab-eyebrow">{escape(scope)}</div>', unsafe_allow_html=True)
        st.subheader(title)
        if description:
            st.caption(description)
        yield


def style_figure(figure):
    figure.update_layout(
        template="monetization_lab",
        margin={"l": 12, "r": 16, "t": 42, "b": 16},
        height=360,
        legend={"orientation": "h", "y": 1.16, "x": 0, "title_text": "", "font": {"size": 11}},
        hoverlabel={"bgcolor": "#fffdf8", "font_color": "#23392c"},
    )
    for trace in figure.data:
        if trace.type == "scatter":
            trace.line.width = 2.5 if trace.line.width != 0 else 0
        elif trace.type == "waterfall":
            trace.update(
                increasing={"marker": {"color": "#2d6d50"}},
                decreasing={"marker": {"color": "#b77960"}},
                totals={"marker": {"color": "#233a2e"}},
                connector={"line": {"color": "#becbbf", "width": 1}},
            )
    figure.update_xaxes(automargin=True)
    figure.update_yaxes(automargin=True)
    return figure


def footer():
    st.markdown(
        '<div class="lab-footer"><span>MONETIZATION STRATEGY LAB</span><span>Independent educational research · Historical KKBox observations · Local / private</span></div>',
        unsafe_allow_html=True,
    )
