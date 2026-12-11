"""Small visual-system preview for the Employee Insights dashboard."""

import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard import theme
from dashboard.components import (
    format_compact,
    format_currency,
    format_percentage,
    kpi_card,
    insight_box,
    section_header,
)

st.set_page_config(page_title="Employee Insights · Design Preview", page_icon="✦", layout="wide")

css = Path(__file__).with_name("style.css").read_text(encoding="utf-8")
st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("### Employee Insights")
    st.caption("Visual system preview")
    st.selectbox("View", ["Design preview"])
    st.selectbox("Period", ["Current workforce"])

st.markdown("#### PEOPLE ANALYTICS · DESIGN SYSTEM")
st.title("Employee Insights")
st.caption("A light, calm interface designed for quick HR reviews and readable data visualizations.")

cards = st.columns(4)
with cards[0]:
    kpi_card("Total employees", format_compact(1284), "+4.8% vs last quarter", "👥")
with cards[1]:
    kpi_card("Average salary", format_currency(68450, "$", 0), "Annual · USD", "＄")
with cards[2]:
    kpi_card("Average age", "36.8 years", "Across active and former staff", "◷")
with cards[3]:
    kpi_card("Attrition rate", format_percentage(8.7), "−1.2 pts year over year", "↘")

section_header("Color and chart behavior", "Category colors stay fixed so changes are easy to compare over time.")
left, right = st.columns(2)

gender = pd.DataFrame({"Gender": ["Female", "Male", "Non-binary", "Other"], "Employees": [610, 598, 42, 34]})
with left:
    st.markdown("**Gender distribution**")
    gender_fig = px.pie(
        gender,
        names="Gender",
        values="Employees",
        hole=0.62,
        color="Gender",
        color_discrete_map=theme.GENDER_COLORS,
    )
    gender_fig.update_traces(textposition="inside", textinfo="percent")
    st.plotly_chart(gender_fig, use_container_width=True)

attrition = pd.DataFrame({"Status": ["Stayed", "Left"], "Employees": [1172, 112]})
with right:
    st.markdown("**Stayed vs left**")
    attrition_fig = px.bar(
        attrition,
        x="Status",
        y="Employees",
        color="Status",
        color_discrete_map=theme.ATTRITION_COLORS,
    )
    attrition_fig.update_traces(hovertemplate="%{x}: %{y:,.0f} employees<extra></extra>")
    st.plotly_chart(attrition_fig, use_container_width=True)

section_header("A useful takeaway", "Insight boxes give managers a concise interpretation alongside the charts.")
insight_box("Attrition is down 1.2 percentage points year over year, while the workforce grew by 4.8%.")

st.markdown("**Formatter examples**")
st.code(
    "Currency: " + format_currency(68450.25, "$", 2)
    + "  ·  Compact: " + format_compact(1284000)
    + "  ·  Percentage: " + format_percentage(8.7),
    language="text",
)

st.markdown("**Supporting chart palette**")
swatches = "".join(
    f'<span title="{color}" style="display:inline-block;width:34px;height:18px;border-radius:6px;'
    f'margin-right:8px;background:{color};border:1px solid #ffffff"></span>'
    for color in theme.CHART_COLORS
)
st.markdown(swatches, unsafe_allow_html=True)
