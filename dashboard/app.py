"""Streamlit entry point for Employee Insights: HR Analytics Dashboard."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import EXPERIENCE_LEVEL_BINS
from src.clean_data import clean_employee_data
from src.dashboard_data import apply_filters, prepare_dashboard_data
from src.load_data import load_employee_data
from src.metrics import department_summary, summary_metrics, top_employees

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

st.set_page_config(page_title="Employee Insights | HR Analytics", page_icon="✦", layout="wide", initial_sidebar_state="expanded")


def fmt_number(value: object, decimals: int = 0) -> str:
    """Format a metric or display a graceful unavailable marker."""
    if value is None or pd.isna(value):
        return "—"
    return f"{value:,.{decimals}f}"


def chart_theme(fig: go.Figure, height: int = 320) -> go.Figure:
    """Apply a consistent light, quiet chart style."""
    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=32, b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Segoe UI, sans-serif", color="#334155", size=12),
        title_font=dict(size=15, color="#172554"), legend_title_text="",
        hoverlabel=dict(bgcolor="white", font_color="#0f172a"),
    )
    fig.update_xaxes(showgrid=False, linecolor="#e2e8f0", zeroline=False)
    fig.update_yaxes(gridcolor="#edf1f6", zeroline=False)
    return fig


def card(title: str, value: str, caption: str = "") -> None:
    """Render a small dashboard KPI card."""
    st.markdown(
        f'<div class="metric-card"><div class="metric-label">{title}</div>'
        f'<div class="metric-value">{value}</div><div class="metric-caption">{caption}</div></div>',
        unsafe_allow_html=True,
    )


def section_title(title: str, subtitle: str) -> None:
    st.markdown(f'<div class="section-heading"><h2>{title}</h2><p>{subtitle}</p></div>', unsafe_allow_html=True)


st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
:root { --ink:#172554; --muted:#64748b; --line:#e8edf4; --blue:#315efb; }
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
.stApp { background:#f5f7fb; }
.block-container { padding-top:1.6rem; padding-bottom:3rem; max-width:1500px; }
[data-testid="stSidebar"] { background:#fff; border-right:1px solid var(--line); }
[data-testid="stSidebar"] > div { padding-top:1.5rem; }
.hero { background:linear-gradient(115deg,#132653 0%,#24469a 58%,#4b73ed 100%); color:white; padding:30px 34px; border-radius:20px; margin-bottom:24px; box-shadow:0 12px 32px #23439a20; }
.eyebrow { text-transform:uppercase; letter-spacing:.15em; font-size:.69rem; font-weight:700; opacity:.72; }
.hero h1 { font:800 2rem 'Manrope',sans-serif; margin:.4rem 0 .3rem; color:white; }
.hero p { color:#e0e8ff; margin:0; max-width:700px; }
.section-heading { margin:1.15rem 0 .6rem; }
.section-heading h2 { color:var(--ink); font:700 1.2rem 'Manrope',sans-serif; margin:0; }
.section-heading p { color:var(--muted); font-size:.87rem; margin:.18rem 0 0; }
.metric-card { background:white; padding:18px 20px; border:1px solid var(--line); border-radius:15px; min-height:112px; box-shadow:0 3px 14px #1e293b08; }
.metric-label { color:#64748b; font-size:.8rem; font-weight:600; }
.metric-value { font:800 1.65rem 'Manrope',sans-serif; color:#172554; margin:.3rem 0 .14rem; }
.metric-caption { color:#94a3b8; font-size:.72rem; }
.panel { background:white; border:1px solid var(--line); border-radius:16px; padding:14px 18px 8px; box-shadow:0 3px 14px #1e293b08; margin-bottom:12px; }
.small-note { color:#64748b; font-size:.8rem; }
div[data-testid="stMetric"] { background:white; border:1px solid var(--line); padding:16px; border-radius:14px; }
hr { border-color:var(--line); }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="hero"><div class="eyebrow">People analytics · Overview</div><h1>Employee Insights</h1><p>A clear view of your workforce, compensation, experience and retention.</p></div>', unsafe_allow_html=True)

with st.sidebar:
    st.markdown("## Your workforce")
    st.caption("Choose a source and filter every view in one place.")
    uploaded = st.file_uploader("Upload employee data", type=["csv", "xlsx", "xls"], help="CSV or Excel. A local file in data/raw/ loads automatically when no file is uploaded.")
    try:
        raw = load_employee_data(uploaded)
        cleaned, source_mapping = clean_employee_data(raw)
        data = prepare_dashboard_data(cleaned)
        st.success(f"Loaded {len(data):,} employee records")
    except (FileNotFoundError, ValueError, OSError) as exc:
        st.info("Add a CSV or Excel file to data/raw, or upload one here to begin.")
        st.caption(str(exc))
        st.stop()

    st.markdown("---")
    selections: dict[str, list[str]] = {}
    filters = [("department", "Department"), ("gender", "Gender"), ("job_role", "Job role"), ("experience_level", "Experience level"), ("attrition", "Attrition status")]
    if st.button("Reset filters", use_container_width=True):
        for field, _ in filters:
            st.session_state.pop(f"filter_{field}", None)
        st.rerun()
    for field, label in filters:
        if field in data.columns:
            options = sorted(data[field].dropna().astype(str).unique().tolist())
            selections[field] = st.multiselect(label, options, default=[], key=f"filter_{field}", placeholder=f"All {label.lower()}s")

filtered = apply_filters(data, selections)
metrics = summary_metrics(filtered)
summary = department_summary(filtered)

if filtered.empty:
    st.warning("No employees match these filters. Change or reset the filters to see the dashboard.")
    st.stop()

st.caption(f"Showing **{len(filtered):,}** of **{len(data):,}** employees · All sections respond to the filters above")
section_title("Employee overview", "The current workforce at a glance")
kpi_cols = st.columns(5)
with kpi_cols[0]: card("Total employees", fmt_number(metrics["employees"]), "Filtered population")
with kpi_cols[1]: card("Average salary", fmt_number(metrics["average_salary"], 0), "Source currency / period")
with kpi_cols[2]: card("Departments", fmt_number(metrics["departments"]), "In current selection")
with kpi_cols[3]: card("Average age", fmt_number(metrics["average_age"], 1), "Years")
with kpi_cols[4]: card("Average experience", fmt_number(metrics["average_experience"], 1), "Years")

col_a, col_b = st.columns([1, 1.3])
with col_a:
    with st.container(border=True):
        st.markdown("**Gender distribution**")
        if "gender" in filtered:
            counts = filtered["gender"].fillna("Not recorded").value_counts().rename_axis("Gender").reset_index(name="Employees")
            fig = px.pie(counts, names="Gender", values="Employees", hole=.64, color_discrete_sequence=["#315efb", "#44b8a5", "#9b8afb", "#f3a65d", "#b8c2d3"])
            fig.update_traces(textposition="inside", textinfo="percent", marker=dict(line=dict(color="white", width=3)))
            st.plotly_chart(chart_theme(fig, 300), use_container_width=True)
        else:
            st.info("Gender column not found in the source.")
with col_b:
    with st.container(border=True):
        st.markdown("**Employees by department**")
        if not summary.empty:
            fig = px.bar(summary.sort_values("employees"), x="employees", y="department", orientation="h", color="employees", color_continuous_scale=["#b9c8ff", "#315efb"], labels={"employees": "Employees", "department": "Department"})
            st.plotly_chart(chart_theme(fig, 300), use_container_width=True)
            if "employees" in summary:
                leader = summary.loc[summary["employees"].idxmax()]
                st.markdown(f'<span class="small-note">Largest department: <b>{leader["department"]}</b> · {int(leader["employees"]):,} employees</span>', unsafe_allow_html=True)
        else:
            st.info("Department column not found in the source.")

st.markdown("---")
section_title("Department analysis", "Compare team size, pay, job mix and experience")
d1, d2 = st.columns(2)
with d1:
    with st.container(border=True):
        st.markdown("**Average salary by department**")
        if "average_salary" in summary:
            fig = px.bar(summary.sort_values("average_salary"), x="average_salary", y="department", orientation="h", color="average_salary", color_continuous_scale=["#c8d5ff", "#315efb"], labels={"average_salary": "Average salary", "department": "Department"})
            st.plotly_chart(chart_theme(fig, 330), use_container_width=True)
        else: st.info("Salary field not found.")
with d2:
    with st.container(border=True):
        st.markdown("**Job roles by department**")
        if {"department", "job_role"}.issubset(filtered.columns):
            roles = filtered.groupby(["department", "job_role"], dropna=False).size().reset_index(name="Employees")
            fig = px.bar(roles, x="department", y="Employees", color="job_role", barmode="stack", labels={"department": "Department"}, color_discrete_sequence=px.colors.qualitative.Safe)
            st.plotly_chart(chart_theme(fig, 330), use_container_width=True)
        else: st.info("Department and job role fields are needed for this view.")

st.markdown("---")
section_title("Salary analysis", "Understand pay levels and the salary distribution")
s1, s2, s3 = st.columns(3)
with s1: card("Highest salary", fmt_number(metrics["highest_salary"]), "Among filtered employees")
with s2: card("Lowest salary", fmt_number(metrics["lowest_salary"]), "Among filtered employees")
with s3: card("Average salary", fmt_number(metrics["average_salary"]), "Among filtered employees")
sal_a, sal_b = st.columns([1.25, 1])
with sal_a:
    with st.container(border=True):
        st.markdown("**Salary distribution**")
        if "salary" in filtered:
            fig = px.histogram(filtered.dropna(subset=["salary"]), x="salary", nbins=24, color_discrete_sequence=["#5378f5"], labels={"salary": "Salary"})
            fig.update_traces(marker_line_color="white", marker_line_width=1)
            st.plotly_chart(chart_theme(fig, 310), use_container_width=True)
        else: st.info("Salary field not found.")
with sal_b:
    with st.container(border=True):
        st.markdown("**Top 5 highest-paid employees**")
        leaders = top_employees(filtered, "salary", 5)
        if not leaders.empty:
            st.dataframe(leaders, hide_index=True, use_container_width=True)
            st.caption("Names are shown as initials when available.")
        else: st.info("Salary field not found.")

st.markdown("---")
section_title("Experience analysis", "See how tenure is distributed across your teams")
e1, e2 = st.columns(2)
with e1:
    with st.container(border=True):
        st.markdown("**Employees by experience level**")
        if "experience_level" in filtered:
            level_order = list(EXPERIENCE_LEVEL_BINS)
            counts = filtered["experience_level"].value_counts().reindex(level_order, fill_value=0).rename_axis("Experience level").reset_index(name="Employees")
            fig = px.bar(counts, x="Experience level", y="Employees", color="Experience level", color_discrete_sequence=["#adc0ff", "#7594fc", "#496df0", "#263f9d"])
            st.plotly_chart(chart_theme(fig, 310), use_container_width=True)
        else: st.info("Years of experience field not found.")
with e2:
    with st.container(border=True):
        st.markdown("**Average experience by department**")
        if "average_experience" in summary:
            fig = px.bar(summary.sort_values("average_experience"), x="average_experience", y="department", orientation="h", color="average_experience", color_continuous_scale=["#b5e4dc", "#168b78"], labels={"average_experience": "Average years", "department": "Department"})
            st.plotly_chart(chart_theme(fig, 310), use_container_width=True)
        else: st.info("Department and years of experience fields are needed.")
with st.container(border=True):
    st.markdown("**Most experienced employees**")
    experienced = top_employees(filtered, "years_experience", 5)
    if not experienced.empty:
        st.dataframe(experienced, hide_index=True, use_container_width=True)
        st.caption("Names are shown as initials when available.")
    else: st.info("Years of experience field not found.")

st.markdown("---")
section_title("Attrition analysis", "Track employee exits and compare rates across departments")
a1, a2, a3 = st.columns(3)
with a1: card("Employees who left", fmt_number(metrics["left"]), "Filtered population")
with a2: card("Attrition rate", f'{fmt_number(metrics["attrition_rate"], 1)}%' if metrics["attrition_rate"] is not None else "—", "Left ÷ total employees")
with a3:
    stayed = int(filtered["attrition"].eq("Stayed").sum()) if "attrition" in filtered else None
    card("Employees who stayed", fmt_number(stayed), "Filtered population")
a_a, a_b = st.columns(2)
with a_a:
    with st.container(border=True):
        st.markdown("**Stayed vs left**")
        if "attrition" in filtered:
            counts = filtered["attrition"].fillna("Not recorded").value_counts().rename_axis("Status").reset_index(name="Employees")
            fig = px.pie(counts, names="Status", values="Employees", hole=.62, color="Status", color_discrete_map={"Stayed": "#36a98c", "Left": "#f07878", "Not recorded": "#b8c2d3"})
            fig.update_traces(textposition="inside", textinfo="label+percent", marker=dict(line=dict(color="white", width=3)))
            st.plotly_chart(chart_theme(fig, 310), use_container_width=True)
        else: st.info("Attrition field not found.")
with a_b:
    with st.container(border=True):
        st.markdown("**Department-wise attrition rate**")
        if "attrition_rate" in summary:
            fig = px.bar(summary.sort_values("attrition_rate"), x="attrition_rate", y="department", orientation="h", color="attrition_rate", color_continuous_scale=["#ffd0cc", "#e45b63"], labels={"attrition_rate": "Attrition rate (%)", "department": "Department"}, hover_data=["left", "employees"])
            st.plotly_chart(chart_theme(fig, 310), use_container_width=True)
        else: st.info("Department and attrition fields are needed.")

st.markdown("<div class='small-note' style='text-align:center;padding:25px 0 5px'>Employee Insights · HR Analytics Dashboard</div>", unsafe_allow_html=True)


