"""Main Streamlit shell for the Employee Insights dashboard."""

from __future__ import annotations

import html
import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from dashboard import theme  # noqa: F401 - registers the Plotly template defaults
from dashboard.components import format_currency, insight_box, kpi_card, section_header
from src.config import ATTRITION_RATE_THRESHOLDS
from src.dashboard_data import apply_filters, load_data
from src.metrics import (
    average_age,
    average_experience,
    average_salary,
    department_attrition,
    department_avg_salary,
    department_experience,
    department_job_roles,
    employees_by_experience_level,
    employees_by_department,
    gender_distribution,
    highest_salary,
    lowest_salary,
    total_departments,
    total_employees,
    top_department_by_count,
    attrition_rate,
    stayed_vs_left,
    total_left,
)

st.set_page_config(
    page_title="Employee Insights | HR Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

css = Path(__file__).with_name("style.css").read_text(encoding="utf-8")
st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

st.markdown(
    """
    <div class="ei-hero">
      <div class="ei-eyebrow">PEOPLE ANALYTICS</div>
      <h1>Employee Insights</h1>
      <p>Explore workforce composition, compensation, experience and retention.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

FILTERS = [
    ("department", "Department"),
    ("gender", "Gender"),
    ("job_role", "Job Role"),
    ("experience_level", "Experience Level"),
    ("attrition", "Attrition Status"),
]
FILTER_KEYS = {column: f"filter_{column}" for column, _ in FILTERS}


def options_for(frame: pd.DataFrame, column: str) -> list[str]:
    """Return sorted non-null filter choices as strings."""
    if column not in frame:
        return []
    return sorted(frame[column].dropna().astype(str).unique().tolist(), key=str.casefold)


def render_chart(figure: go.Figure) -> None:
    """Render charts consistently and show feedback while Plotly prepares them."""
    with st.spinner("Rendering chart…"):
        st.plotly_chart(figure, use_container_width=True, config={"displayModeBar": False})


def grouped_attrition(frame: pd.DataFrame, category: str, order: list[str] | None = None) -> pd.DataFrame:
    """Aggregate headcount and attrition rate for one categorical field."""
    columns = [category, "employees", "left", "attrition_rate"]
    if category not in frame or "attrition" not in frame:
        return pd.DataFrame(columns=columns)
    work = pd.DataFrame({
        category: frame[category].astype("string").fillna("Unknown"),
        "left": frame["attrition"].astype("string").str.strip().str.casefold().isin({"yes", "left", "true", "1"}),
    })
    result = work.groupby(category, dropna=False).agg(employees=("left", "size"), left=("left", "sum")).reset_index()
    result["attrition_rate"] = result["left"].div(result["employees"]).mul(100)
    if order:
        order_index = {label: index for index, label in enumerate(order)}
        result["_order"] = result[category].astype(str).map(order_index).fillna(len(order))
        result = result.sort_values(["_order", category]).drop(columns="_order")
    else:
        result = result.sort_values("attrition_rate", ascending=False)
    return result.reset_index(drop=True)


with st.sidebar:
    st.markdown("### Dashboard filters")
    uploaded = st.file_uploader(
        "Employee dataset",
        type=["csv", "xlsx", "xls"],
        help="Upload a file or place one in data/raw/.",
    )
    try:
        employee_data = load_data(uploaded)
        data_source_label = uploaded.name if uploaded is not None else "Local employee dataset"
    except (FileNotFoundError, ValueError, OSError) as exc:
        employee_data = None
        data_source_label = "No dataset loaded"
        st.warning("No employee dataset is ready yet.")
        st.caption(str(exc))

    if st.button("Reset Filters", use_container_width=True, disabled=employee_data is None):
        for key in FILTER_KEYS.values():
            st.session_state.pop(key, None)
        st.rerun()

    if employee_data is not None:
        st.markdown("---")
        selected_departments = st.multiselect(
            "Department",
            options_for(employee_data, "department"),
            key=FILTER_KEYS["department"],
            placeholder="All departments",
        )

        role_source = employee_data
        if selected_departments and "department" in employee_data:
            role_source = employee_data.loc[
                employee_data["department"].astype("string").isin(selected_departments)
            ]
        available_roles = options_for(role_source, "job_role")
        # Remove stale role selections after a department change.
        current_roles = st.session_state.get(FILTER_KEYS["job_role"], [])
        st.session_state[FILTER_KEYS["job_role"]] = [
            value for value in current_roles if value in available_roles
        ]

        selected_genders = st.multiselect(
            "Gender",
            options_for(employee_data, "gender"),
            key=FILTER_KEYS["gender"],
            placeholder="All genders",
        )
        selected_roles = st.multiselect(
            "Job Role",
            available_roles,
            key=FILTER_KEYS["job_role"],
            placeholder="All job roles",
        )
        selected_experience = st.multiselect(
            "Experience Level",
            options_for(employee_data, "experience_level"),
            key=FILTER_KEYS["experience_level"],
            placeholder="All experience levels",
        )
        selected_attrition = st.multiselect(
            "Attrition Status",
            options_for(employee_data, "attrition"),
            key=FILTER_KEYS["attrition"],
            placeholder="All statuses",
        )
    else:
        selected_departments = []
        selected_genders = []
        selected_roles = []
        selected_experience = []
        selected_attrition = []

if employee_data is None:
    st.info("Upload a CSV or Excel dataset, or add one to `data/raw/`, to begin exploring employee insights.")
    st.stop()

filter_state = {
    "departments": selected_departments,
    "genders": selected_genders,
    "job_roles": selected_roles,
    "experience_levels": selected_experience,
    "attrition_status": selected_attrition,
}
st.session_state["active_filter_state"] = filter_state

# Compute this once. Every tab below receives this exact filtered dataframe.
filtered_df = apply_filters(
    employee_data,
    departments=filter_state["departments"],
    genders=filter_state["genders"],
    job_roles=filter_state["job_roles"],
    experience_levels=filter_state["experience_levels"],
    attrition_status=filter_state["attrition_status"],
)
st.session_state["filtered_employee_data"] = filtered_df

st.markdown(
    f'<div class="ei-result-count"><strong>{len(filtered_df):,}</strong> matching employees '
    f'<span>of {len(employee_data):,}</span></div>',
    unsafe_allow_html=True,
)

active_filters = []
for column, label in FILTERS:
    values = filter_state[{
        "department": "departments",
        "gender": "genders",
        "job_role": "job_roles",
        "experience_level": "experience_levels",
        "attrition": "attrition_status",
    }[column]]
    active_filters.extend(f"<span class='ei-filter-chip'>{html.escape(label)}: {html.escape(value)}</span>" for value in values)
if active_filters:
    st.markdown('<div class="ei-filter-row">' + "".join(active_filters) + "</div>", unsafe_allow_html=True)
else:
    st.markdown('<div class="ei-filter-row"><span class="ei-filter-muted">All filters · no restrictions</span></div>', unsafe_allow_html=True)

if filtered_df.empty:
    st.warning("No employees match these filters. Try changing a selection or use Reset Filters.")

tab_overview, tab_departments, tab_salary, tab_experience, tab_attrition = st.tabs(
    ["👥 Overview", "🏢 Departments", "💰 Salary", "🧭 Experience", "↗ Attrition"]
)

with st.expander("About / Definitions", expanded=False):
    st.markdown(
        """
        - **Total employees:** Number of employee records in the current filtered group.
        - **Average salary:** Mean salary among the current filtered employees with a salary value.
        - **Total departments:** Distinct nonblank departments in the current filtered group.
        - **Average employee age:** Mean age among current filtered employees with an age value.
        - **Average years of experience:** Mean recorded experience in the current filtered group.
        - **Highest / lowest salary:** Maximum and minimum salary in the current filtered group.
        - **Median salary:** Middle salary after sorting; for an even count, the midpoint of the two central values.
        - **Employees who left / stayed:** Counts classified by the source attrition field.
        - **Attrition rate:** Employees who left divided by all employees in the current filtered group.
        - Category rates use employees in that category as their denominator.
        """
    )

with tab_overview:
    section_header("Overview", "A high-level snapshot of the selected employee group.")
    metric_values = [
        ("Total Employees", f"{total_employees(filtered_df):,}", "👥"),
        ("Average Salary", format_currency(average_salary(filtered_df), decimals=0), "💰"),
        ("Total Departments", f"{total_departments(filtered_df):,}", "🏢"),
        ("Average Employee Age", f"{average_age(filtered_df):.1f}" if average_age(filtered_df) is not None else "—", "🎂"),
    ]
    kpi_columns = st.columns(4)
    for column, (label, value, icon) in zip(kpi_columns, metric_values):
        with column:
            kpi_card(label, value, icon=icon)

    section_header("Gender Distribution", "Share of employees by recorded gender.")
    gender_col, age_col = st.columns([1, 1.15], gap="large")
    gender_counts = gender_distribution(filtered_df)
    with gender_col:
        chart_col, count_col = st.columns([1.15, 0.85], gap="small")
        if not gender_counts.empty:
            labels = gender_counts["gender"].astype(str).tolist()
            colors = [theme.GENDER_COLORS.get(label, theme.GENDER_COLORS["Unknown"]) for label in labels]
            with chart_col:
                gender_chart = go.Figure(go.Pie(
                    labels=labels,
                    values=gender_counts["employees"],
                    hole=0.62,
                    sort=False,
                    marker={"colors": colors, "line": {"color": "#FFFFFF", "width": 3}},
                    texttemplate="%{percent:.1%}",
                    textposition="outside",
                    textfont={"size": 12},
                    hovertemplate="%{label}: %{value:,} (%{percent})<extra></extra>",
                ))
                gender_chart.update_layout(
                    showlegend=True,
                    legend={"orientation": "h", "y": -0.12, "x": 0.5, "xanchor": "center"},
                    margin={"l": 8, "r": 8, "t": 15, "b": 28},
                    height=300,
                )
                st.plotly_chart(gender_chart, use_container_width=True, config={"displayModeBar": False})
            with count_col:
                st.markdown("**Employee counts**")
                st.dataframe(
                    gender_counts[["gender", "employees"]].rename(columns={"gender": "Gender", "employees": "Count"}),
                    hide_index=True,
                    use_container_width=True,
                    height=min(300, 42 + 36 * len(gender_counts)),
                )
        else:
            chart_col.info("Gender data is not available for this selection.")

    with age_col:
        st.markdown("**Age distribution**")
        ages = pd.to_numeric(filtered_df["age"], errors="coerce").dropna() if "age" in filtered_df else pd.Series(dtype=float)
        mean_age = float(ages.mean()) if not ages.empty else None
        if not ages.empty:
            age_chart = go.Figure(go.Histogram(
                x=ages,
                xbins={"size": 5},
                marker={"color": theme.PRIMARY, "line": {"color": "#FFFFFF", "width": 1}},
                hovertemplate="Age %{x}<br>Employees: %{y}<extra></extra>",
            ))
            age_chart.update_layout(
                xaxis_title="Age (years)",
                yaxis_title="Employees",
                bargap=0.12,
                height=300,
                margin={"l": 12, "r": 12, "t": 15, "b": 12},
            )
            age_chart.update_xaxes(dtick=5)
            if mean_age is not None:
                age_chart.add_vline(
                    x=mean_age,
                    line_dash="dash",
                    line_color=theme.DANGER,
                    line_width=2,
                    annotation_text=f"Average {mean_age:.1f}",
                    annotation_position="top",
                    annotation_font_color=theme.DANGER,
                )
            st.plotly_chart(age_chart, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("Age data is not available for this selection.")

    if not filtered_df.empty and "gender" in filtered_df:
        female_share = filtered_df["gender"].astype("string").str.casefold().eq("female").mean() * 100
        age_text = f"{mean_age:.1f}" if mean_age is not None else "unavailable"
        insight_box(f"The workforce is {female_share:.0f}% female, with an average age of {age_text} years.")

with tab_departments:
    section_header("Departments", "Explore team size, roles and department comparisons.")
    department_counts = employees_by_department(filtered_df)
    if not department_counts.empty:
        department_counts["department"] = department_counts["department"].astype("string").fillna("Unknown")
        department_counts = department_counts.groupby("department", as_index=False)["employees"].sum()
        department_counts = department_counts.sort_values("employees", ascending=False).reset_index(drop=True)
    leader = top_department_by_count(filtered_df)
    if leader and len(filtered_df):
        leader_name = "Unknown" if pd.isna(leader["department"]) else str(leader["department"])
        leader_count = int(leader["employees"])
        leader_share = leader_count / len(filtered_df) * 100
        st.markdown(
            '<div class="ei-dept-hero"><div class="ei-dept-hero-label">HIGHEST EMPLOYEE COUNT DEPARTMENT</div>'
            f'<div class="ei-dept-hero-name">{html.escape(leader_name)}</div>'
            '<div class="ei-dept-hero-stats">'
            f'<span><strong>{leader_count:,}</strong> employees</span>'
            f'<span><strong>{leader_share:.1f}%</strong> of workforce</span>'
            '</div></div>',
            unsafe_allow_html=True,
        )
    else:
        st.info("Department data is not available for this selection.")

    count_col, salary_col = st.columns(2, gap="large")
    with count_col:
        st.markdown("**Employees by Department**")
        if not department_counts.empty:
            count_chart = go.Figure(go.Bar(
                x=department_counts["employees"],
                y=department_counts["department"],
                orientation="h",
                marker_color=theme.PRIMARY,
                text=department_counts["employees"].map(lambda value: f"{value:,}"),
                textposition="outside",
                cliponaxis=False,
                hovertemplate="%{y}: %{x:,} employees<extra></extra>",
            ))
            count_chart.update_layout(
                xaxis_title="Employees",
                yaxis={"categoryorder": "array", "categoryarray": department_counts["department"].tolist(), "autorange": "reversed"},
                height=max(300, min(620, 54 * len(department_counts) + 90)),
                margin={"l": 12, "r": 36, "t": 12, "b": 38},
            )
            st.plotly_chart(count_chart, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("No department counts to display.")

    with salary_col:
        st.markdown("**Department-wise Average Salary**")
        salary_by_department = department_avg_salary(filtered_df)
        if not salary_by_department.empty:
            salary_by_department["department"] = salary_by_department["department"].astype("string").fillna("Unknown")
            salary_by_department = salary_by_department.groupby("department", as_index=False)["average_salary"].mean()
            salary_by_department = salary_by_department.sort_values("average_salary", ascending=False)
            salary_chart = go.Figure(go.Bar(
                x=salary_by_department["average_salary"],
                y=salary_by_department["department"],
                orientation="h",
                marker_color=theme.CHART_COLORS[1],
                text=salary_by_department["average_salary"].map(lambda value: f"{value:,.0f}"),
                textposition="outside",
                cliponaxis=False,
                hovertemplate="%{y}: %{x:,.2f}<extra></extra>",
            ))
            overall_salary = average_salary(filtered_df)
            salary_chart.update_layout(
                xaxis_title="Average Salary",
                yaxis={"categoryorder": "array", "categoryarray": salary_by_department["department"].tolist(), "autorange": "reversed"},
                height=max(300, min(620, 54 * len(salary_by_department) + 90)),
                margin={"l": 12, "r": 48, "t": 12, "b": 38},
            )
            if overall_salary is not None:
                salary_chart.add_vline(
                    x=overall_salary,
                    line_dash="dash",
                    line_color=theme.DANGER,
                    line_width=2,
                    annotation_text=f"Overall {overall_salary:,.0f}",
                    annotation_position="top",
                    annotation_font_color=theme.DANGER,
                )
            st.plotly_chart(salary_chart, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("Salary data is not available for this selection.")

    section_header("Department-wise Job Roles", "Explore how roles are distributed across departments.")
    roles = department_job_roles(filtered_df)
    role_col, breakdown_col = st.columns([1.1, 0.9], gap="large")
    if not roles.empty:
        roles["department"] = roles["department"].astype("string").fillna("Unknown")
        roles["job_role"] = roles["job_role"].astype("string").fillna("Unknown")
        roles = roles.groupby(["department", "job_role"], as_index=False)["employees"].sum()
        with role_col:
            department_nodes = roles.groupby("department", as_index=False)["employees"].sum()
            department_ids = [f"department::{name}" for name in department_nodes["department"]]
            role_ids = [f"role::{department}::{job_role}" for department, job_role in zip(roles["department"], roles["job_role"])]
            role_chart = go.Figure(go.Sunburst(
                labels=department_nodes["department"].tolist() + roles["job_role"].tolist(),
                ids=department_ids + role_ids,
                parents=[""] * len(department_nodes) + [f"department::{department}" for department in roles["department"]],
                values=department_nodes["employees"].tolist() + roles["employees"].tolist(),
                branchvalues="total",
                maxdepth=2,
                insidetextorientation="radial",
                hovertemplate="%{label}<br>Employees: %{value:,}<extra></extra>",
            ))
            role_chart.update_layout(height=470, margin={"l": 8, "r": 8, "t": 8, "b": 8})
            render_chart(role_chart)
        with breakdown_col:
            chosen_department = st.selectbox("Department role breakdown", department_counts["department"].tolist(), key="overview_department_role_select")
            selected_roles = roles.loc[roles["department"].eq(chosen_department)].sort_values("employees", ascending=False)
            st.markdown(f"**Roles in {html.escape(str(chosen_department))}**")
            st.dataframe(
                selected_roles[["job_role", "employees"]].rename(columns={"job_role": "Job Role", "employees": "Employees"}),
                hide_index=True,
                use_container_width=True,
                height=min(430, max(140, 42 + 36 * len(selected_roles))),
            )
    else:
        role_col.info("Department and job role data are not available for this selection.")

    if leader and len(filtered_df):
        insight_box(f"{leader_name} has the largest team, with {leader_count:,} employees ({leader_share:.1f}% of the selected workforce).")

with tab_salary:
    section_header("Salary", "Review pay levels and salary distribution.")
    salary_values = pd.to_numeric(filtered_df["salary"], errors="coerce") if "salary" in filtered_df else pd.Series(dtype=float)
    salary_values = salary_values.dropna()
    median_salary = float(salary_values.median()) if not salary_values.empty else None
    salary_kpis = [
        ("Highest Salary", format_currency(highest_salary(filtered_df), decimals=0), "🏆"),
        ("Lowest Salary", format_currency(lowest_salary(filtered_df), decimals=0), "↘️"),
        ("Average Salary", format_currency(average_salary(filtered_df), decimals=0), "💰"),
        ("Median Salary", format_currency(median_salary, decimals=0), "⚖️"),
    ]
    salary_kpi_columns = st.columns(4)
    for column, (label, value, icon) in zip(salary_kpi_columns, salary_kpis):
        with column:
            kpi_card(label, value, icon=icon)

    salary_chart_col, department_salary_col = st.columns([1.15, 0.85], gap="large")
    with salary_chart_col:
        section_header("Salary Distribution", "Compare pay ranges across the selected employee group.")
        split_options = ["None"]
        if "gender" in filtered_df:
            split_options.append("Gender")
        if "department" in filtered_df:
            split_options.append("Department")
        split_by = st.selectbox("Split distribution by", split_options, key="salary_distribution_split")
        if not salary_values.empty:
            salary_plot = filtered_df.copy()
            salary_plot["salary"] = pd.to_numeric(salary_plot["salary"], errors="coerce")
            salary_plot = salary_plot.dropna(subset=["salary"])
            color_column = None
            color_map = None
            if split_by != "None":
                color_column = "gender" if split_by == "Gender" else "department"
                salary_plot[color_column] = salary_plot[color_column].astype("string").fillna("Unknown")
                if split_by == "Gender":
                    color_map = theme.GENDER_COLORS
            distribution = px.histogram(
                salary_plot,
                x="salary",
                marginal="box",
                color=color_column,
                barmode="overlay",
                opacity=0.68,
                color_discrete_map=color_map,
                color_discrete_sequence=theme.CHART_COLORS,
                labels={"salary": "Salary", "count": "Employees"},
                hover_data={"salary": ":,.2f"},
            )
            distribution.update_layout(
                xaxis_title="Salary",
                yaxis_title="Employees",
                bargap=0.06,
                height=400,
                margin={"l": 12, "r": 12, "t": 18, "b": 36},
                legend_title_text=split_by if split_by != "None" else None,
            )
            distribution.update_traces(hovertemplate="Salary: %{x:,.2f}<br>Employees: %{y:,}<extra></extra>", selector={"type": "histogram"})
            render_chart(distribution)
        else:
            st.info("Salary values are not available for this selection.")

    with department_salary_col:
        section_header("Average Salary by Department", "Departments are ranked by mean salary.")
        salary_by_department = department_avg_salary(filtered_df)
        if not salary_by_department.empty:
            salary_by_department["department"] = salary_by_department["department"].astype("string").fillna("Unknown")
            salary_by_department = salary_by_department.groupby("department", as_index=False)["average_salary"].mean()
            salary_by_department = salary_by_department.sort_values("average_salary", ascending=False)
            dept_salary_chart = go.Figure(go.Bar(
                x=salary_by_department["average_salary"],
                y=salary_by_department["department"],
                orientation="h",
                marker_color=theme.CHART_COLORS[1],
                text=salary_by_department["average_salary"].map(lambda value: f"{value:,.0f}"),
                textposition="outside",
                cliponaxis=False,
                hovertemplate="%{y}: %{x:,.2f}<extra></extra>",
            ))
            dept_salary_chart.update_layout(
                xaxis_title="Average Salary",
                yaxis={"categoryorder": "array", "categoryarray": salary_by_department["department"].tolist(), "autorange": "reversed"},
                height=max(340, min(620, 54 * len(salary_by_department) + 90)),
                margin={"l": 12, "r": 45, "t": 12, "b": 38},
            )
            st.plotly_chart(dept_salary_chart, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("Department salary data is not available for this selection.")

    section_header("Top 5 Highest-Paid Employees", "Names are omitted; employee IDs are used when available.")
    ranked_rows = filtered_df.copy()
    if "salary" in ranked_rows:
        ranked_rows["_salary_numeric"] = pd.to_numeric(ranked_rows["salary"], errors="coerce")
        ranked_rows = ranked_rows.dropna(subset=["_salary_numeric"]).nlargest(5, "_salary_numeric", keep="first")
    else:
        ranked_rows = ranked_rows.iloc[0:0]
    if not ranked_rows.empty:
        leaderboard = pd.DataFrame({
            "Rank": ["🥇 1", "🥈 2", "🥉 3", "4", "5"][:len(ranked_rows)],
            "Employee ID": (
                ranked_rows["employee_id"].astype("string").fillna("Unknown").tolist()
                if "employee_id" in ranked_rows
                else [f"Employee {index:02d}" for index in range(1, len(ranked_rows) + 1)]
            ),
            "Department": ranked_rows.get("department", pd.Series("Unknown", index=ranked_rows.index)).astype("string").fillna("Unknown").tolist(),
            "Job Role": ranked_rows.get("job_role", pd.Series("Unknown", index=ranked_rows.index)).astype("string").fillna("Unknown").tolist(),
            "Salary": ranked_rows["_salary_numeric"].map(lambda value: format_currency(value, decimals=0)).tolist(),
        })
        styled_leaderboard = leaderboard.style.set_properties(**{"text-align": "left", "padding": "10px 12px"}).set_table_styles([
            {"selector": "th", "props": [("background-color", "#172554"), ("color", "white"), ("font-weight", "700"), ("text-align", "left"), ("padding", "10px 12px")]},
            {"selector": "tbody tr:nth-child(odd)", "props": [("background-color", "#f8fafc")]},
            {"selector": "tbody tr:hover", "props": [("background-color", "#eef2ff")]},
        ])
        st.dataframe(styled_leaderboard, hide_index=True, use_container_width=True)
    else:
        st.info("No employees with salary data are available for the leaderboard.")

    if {"salary", "years_experience", "department"}.issubset(filtered_df.columns):
        section_header("Salary vs Experience", "Each point represents one employee; dotted lines show department trends.")
        scatter_data = filtered_df[["salary", "years_experience", "department"]].copy()
        scatter_data["salary"] = pd.to_numeric(scatter_data["salary"], errors="coerce")
        scatter_data["years_experience"] = pd.to_numeric(scatter_data["years_experience"], errors="coerce")
        scatter_data["department"] = scatter_data["department"].astype("string").fillna("Unknown")
        scatter_data = scatter_data.dropna(subset=["salary", "years_experience"])
        if not scatter_data.empty:
            scatter = px.scatter(
                scatter_data,
                x="years_experience",
                y="salary",
                color="department",
                color_discrete_sequence=theme.CHART_COLORS,
                hover_data={"years_experience": ":.1f", "salary": ":,.2f"},
                labels={"years_experience": "Years of Experience", "salary": "Salary", "department": "Department"},
            )
            for department, group in scatter_data.groupby("department"):
                if len(group) >= 2 and group["years_experience"].nunique() >= 2:
                    slope, intercept = np.polyfit(group["years_experience"], group["salary"], 1)
                    x_line = np.linspace(group["years_experience"].min(), group["years_experience"].max(), 30)
                    scatter.add_trace(go.Scatter(
                        x=x_line,
                        y=slope * x_line + intercept,
                        mode="lines",
                        name=f"{department} trend",
                        line={"dash": "dot", "width": 2},
                        showlegend=False,
                        hoverinfo="skip",
                    ))
            scatter.update_layout(height=400, margin={"l": 12, "r": 12, "t": 12, "b": 36})
            render_chart(scatter)

    overall_salary = average_salary(filtered_df)
    if not salary_by_department.empty and overall_salary is not None:
        top_department = salary_by_department.iloc[0]
        difference = float(top_department["average_salary"]) - overall_salary
        relation = "above" if difference >= 0 else "below"
        insight_box(f"{top_department['department']} has the highest department average salary at {format_currency(top_department['average_salary'], decimals=0)}, {format_currency(abs(difference), decimals=0)} {relation} the overall average.")
    elif median_salary is not None and overall_salary is not None:
        insight_box(f"The average salary is {format_currency(overall_salary, decimals=0)} and the median is {format_currency(median_salary, decimals=0)}.")

with tab_experience:
    section_header("Experience", "Compare experience levels and tenure across teams.")
    mean_experience = average_experience(filtered_df)
    experience_card = st.columns([1, 3])
    with experience_card[0]:
        kpi_card(
            "Average Years of Experience",
            f"{mean_experience:.1f} years" if mean_experience is not None else "—",
            icon="🧭",
        )

    level_order = ["Entry", "Mid", "Senior", "Expert"]
    experience_distribution = employees_by_experience_level(filtered_df)
    distribution_map = (
        dict(zip(experience_distribution["experience_level"].astype(str), experience_distribution["employees"]))
        if not experience_distribution.empty else {}
    )
    extra_levels = [
        level for level in experience_distribution["experience_level"].astype(str).tolist()
        if level not in level_order
    ] if not experience_distribution.empty else []
    display_levels = level_order + extra_levels
    level_counts = [int(distribution_map.get(level, 0)) for level in display_levels]
    denominator = len(filtered_df)
    level_shares = [count / denominator * 100 if denominator else 0 for count in level_counts]

    level_col, department_experience_col = st.columns([0.9, 1.1], gap="large")
    with level_col:
        section_header("Employees by Experience Level", "Configured bands are shown in ascending order.")
        if denominator:
            level_chart = go.Figure(go.Bar(
                x=level_counts,
                y=display_levels,
                orientation="h",
                marker_color=[theme.CHART_COLORS[index % len(theme.CHART_COLORS)] for index in range(len(display_levels))],
                text=[f"{share:.1f}%" for share in level_shares],
                textposition="outside",
                cliponaxis=False,
                customdata=level_shares,
                hovertemplate="%{y}: %{x:,} employees (%{customdata:.1f}%)<extra></extra>",
            ))
            level_chart.update_layout(
                xaxis_title="Employees",
                yaxis={"categoryorder": "array", "categoryarray": display_levels, "autorange": "reversed"},
                height=max(300, min(550, 52 * len(display_levels) + 95)),
                margin={"l": 12, "r": 38, "t": 12, "b": 38},
            )
            st.plotly_chart(level_chart, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("Experience data is not available for this selection.")

    with department_experience_col:
        section_header("Department-wise Experience", "Compare average experience and each department’s level mix.")
        department_means = department_experience(filtered_df)
        if not department_means.empty:
            department_means["department"] = department_means["department"].astype("string").fillna("Unknown")
            department_means = department_means.groupby("department", as_index=False)["average_experience"].mean()
            department_means = department_means.sort_values("average_experience", ascending=False)
            avg_chart = go.Figure(go.Bar(
                x=department_means["average_experience"],
                y=department_means["department"],
                orientation="h",
                marker_color=theme.CHART_COLORS[0],
                text=department_means["average_experience"].map(lambda value: f"{value:.1f}"),
                textposition="outside",
                cliponaxis=False,
                hovertemplate="%{y}: %{x:.1f} years<extra></extra>",
            ))
            avg_chart.update_layout(
                xaxis_title="Average Years of Experience",
                yaxis={"categoryorder": "array", "categoryarray": department_means["department"].tolist(), "autorange": "reversed"},
                height=max(300, min(550, 48 * len(department_means) + 90)),
                margin={"l": 12, "r": 32, "t": 12, "b": 38},
            )
            st.plotly_chart(avg_chart, use_container_width=True, config={"displayModeBar": False})

            if "experience_level" in filtered_df:
                mix = filtered_df[["department", "experience_level"]].copy()
                mix["department"] = mix["department"].astype("string").fillna("Unknown")
                mix["experience_level"] = mix["experience_level"].astype("string").fillna("Unknown")
                mix_table = pd.crosstab(mix["department"], mix["experience_level"])
                mix_order = level_order + [level for level in mix_table.columns if level not in level_order]
                mix_table = mix_table.reindex(index=department_means["department"], columns=mix_order, fill_value=0)
                mix_share = mix_table.div(mix_table.sum(axis=1).replace(0, np.nan), axis=0).fillna(0)
                mix_labels = [[f"{value:.0%}" for value in row] for row in mix_share.to_numpy()]
                mix_chart = go.Figure(go.Heatmap(
                    z=mix_share.to_numpy(),
                    x=mix_share.columns.tolist(),
                    y=mix_share.index.tolist(),
                    text=mix_labels,
                    texttemplate="%{text}",
                    colorscale=[[0, "#F1F5F9"], [1, theme.PRIMARY]],
                    zmin=0,
                    zmax=1,
                    colorbar={"title": "Share", "tickformat": ".0%"},
                    hovertemplate="%{y}, %{x}: %{z:.1%}<extra></extra>",
                ))
                mix_chart.update_layout(
                    title="Experience-level mix by department",
                    height=max(270, min(500, 36 * len(mix_share) + 125)),
                    margin={"l": 12, "r": 18, "t": 48, "b": 35},
                )
                render_chart(mix_chart)
        else:
            st.info("Department experience data is not available for this selection.")

    section_header("Most Experienced Employees", "Names are omitted; employee IDs are used when available.")
    ranked_experience = filtered_df.copy()
    if "years_experience" in ranked_experience:
        ranked_experience["_years_numeric"] = pd.to_numeric(ranked_experience["years_experience"], errors="coerce")
        ranked_experience = ranked_experience.dropna(subset=["_years_numeric"]).nlargest(5, "_years_numeric", keep="first")
    else:
        ranked_experience = ranked_experience.iloc[0:0]
    if not ranked_experience.empty:
        experience_leaderboard = pd.DataFrame({
            "Rank": ["🥇 1", "🥈 2", "🥉 3", "4", "5"][:len(ranked_experience)],
            "Employee ID": (
                ranked_experience["employee_id"].astype("string").fillna("Unknown").tolist()
                if "employee_id" in ranked_experience
                else [f"Employee {index:02d}" for index in range(1, len(ranked_experience) + 1)]
            ),
            "Department": ranked_experience.get("department", pd.Series("Unknown", index=ranked_experience.index)).astype("string").fillna("Unknown").tolist(),
            "Role": ranked_experience.get("job_role", pd.Series("Unknown", index=ranked_experience.index)).astype("string").fillna("Unknown").tolist(),
            "Years": ranked_experience["_years_numeric"].map(lambda value: f"{value:.1f}").tolist(),
            "Salary": ranked_experience.get("salary", pd.Series(pd.NA, index=ranked_experience.index)).map(lambda value: format_currency(value, decimals=0)).tolist(),
        })
        styled_experience_leaderboard = experience_leaderboard.style.set_properties(**{"text-align": "left", "padding": "10px 12px"}).set_table_styles([
            {"selector": "th", "props": [("background-color", "#172554"), ("color", "white"), ("font-weight", "700"), ("text-align", "left"), ("padding", "10px 12px")]},
            {"selector": "tbody tr:nth-child(odd)", "props": [("background-color", "#f8fafc")]},
            {"selector": "tbody tr:hover", "props": [("background-color", "#eef2ff")]},
        ])
        st.dataframe(styled_experience_leaderboard, hide_index=True, use_container_width=True)
    else:
        st.info("Years of experience are not available for this selection.")

    if denominator and display_levels:
        level_index = int(np.argmax(level_counts))
        leading_level = display_levels[level_index]
        leading_share = level_shares[level_index]
        insight = f"{leading_level} is the largest experience group at {leading_share:.1f}% of the selected workforce."
        if not department_means.empty:
            most_experienced_department = department_means.iloc[0]
            insight += f" {most_experienced_department['department']} has the highest department average at {most_experienced_department['average_experience']:.1f} years."
        insight_box(insight)

with tab_attrition:
    section_header("Attrition", "Understand employee exits and retention patterns.")
    current_attrition_rate = attrition_rate(filtered_df)
    green_threshold = ATTRITION_RATE_THRESHOLDS["green_below"]
    orange_threshold = ATTRITION_RATE_THRESHOLDS["orange_through"]
    if current_attrition_rate is None:
        rate_tone = None
        rate_text = "—"
        rate_status = "Unavailable"
    elif current_attrition_rate < green_threshold:
        rate_tone = "positive"
        rate_text = f"{current_attrition_rate:.1f}%"
        rate_status = f"Below {green_threshold:g}%"
    elif current_attrition_rate <= orange_threshold:
        rate_tone = "warning"
        rate_text = f"{current_attrition_rate:.1f}%"
        rate_status = f"{green_threshold:g}–{orange_threshold:g}%"
    else:
        rate_tone = "negative"
        rate_text = f"{current_attrition_rate:.1f}%"
        rate_status = f"Above {orange_threshold:g}%"

    status_counts = stayed_vs_left(filtered_df).set_index("status")["employees"]
    attrition_kpis = [
        ("Total Employees Who Left", f"{total_left(filtered_df):,}", "↗"),
        ("Attrition Rate", rate_text, "⚑"),
        ("Employees Stayed", f"{int(status_counts.get('Stayed', 0)):,}", "✓"),
    ]
    kpi_columns = st.columns(3)
    for index, (column, (label, value, icon)) in enumerate(zip(kpi_columns, attrition_kpis)):
        with column:
            kpi_card(
                label,
                value,
                delta=rate_status if index == 1 else None,
                icon=icon,
                value_tone=rate_tone if index == 1 else None,
                delta_tone=rate_tone if index == 1 else None,
            )

    donut_col, department_col = st.columns([0.8, 1.2], gap="large")
    with donut_col:
        section_header("Employees Who Stayed vs Left", "Counts and shares of the selected employee group.")
        status_data = stayed_vs_left(filtered_df)
        if int(status_data["employees"].sum()):
            status_colors = [theme.ATTRITION_COLORS[status] for status in status_data["status"]]
            status_chart = go.Figure(go.Pie(
                labels=status_data["status"],
                values=status_data["employees"],
                hole=0.62,
                sort=False,
                marker={"colors": status_colors, "line": {"color": "#FFFFFF", "width": 3}},
                texttemplate="%{value:,}<br>%{percent:.1%}",
                textposition="inside",
                hovertemplate="%{label}: %{value:,} employees (%{percent})<extra></extra>",
            ))
            status_chart.update_layout(
                showlegend=True,
                legend={"orientation": "h", "y": -0.08, "x": 0.5, "xanchor": "center"},
                height=320,
                margin={"l": 10, "r": 10, "t": 12, "b": 28},
            )
            st.plotly_chart(status_chart, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("No stayed or left records are available for this selection.")

    with department_col:
        section_header("Department-wise Attrition", "Rates are ranked from highest to lowest; labels show employees who left.")
        department_rates = department_attrition(filtered_df)
        if not department_rates.empty:
            department_rates["department"] = department_rates["department"].astype("string").fillna("Unknown")
            department_rates = department_rates.sort_values("attrition_rate", ascending=False).reset_index(drop=True)
            highest_rate_department = department_rates.iloc[0]["department"]
            bar_colors = [theme.DANGER if department == highest_rate_department else "#94A3B8" for department in department_rates["department"]]
            department_chart = go.Figure(go.Bar(
                x=department_rates["attrition_rate"],
                y=department_rates["department"],
                orientation="h",
                marker_color=bar_colors,
                text=department_rates["left"].map(lambda value: f"{int(value):,} left"),
                textposition="outside",
                cliponaxis=False,
                customdata=department_rates[["left", "employees"]].to_numpy(),
                hovertemplate="%{y}: %{x:.1f}% attrition<br>%{customdata[0]:,} left of %{customdata[1]:,}<extra></extra>",
            ))
            department_chart.update_layout(
                xaxis_title="Attrition Rate",
                xaxis={"ticksuffix": "%", "rangemode": "tozero"},
                yaxis={"categoryorder": "array", "categoryarray": department_rates["department"].tolist(), "autorange": "reversed"},
                height=max(320, min(600, 48 * len(department_rates) + 100)),
                margin={"l": 12, "r": 55, "t": 12, "b": 40},
            )
            render_chart(department_chart)
        else:
            st.info("Department attrition data is not available for this selection.")

    section_header("Attrition Patterns", "Compare attrition rates across gender, experience level and salary band.")
    pattern_columns = st.columns(3, gap="medium")
    pattern_specs = [
        ("gender", "By Gender", ["Female", "Male", "Non-binary", "Other", "Unknown"]),
        ("experience_level", "By Experience Level", ["Entry", "Mid", "Senior", "Expert", "Unknown", "Out of range"]),
        ("salary_band", "By Salary Band", ["Lower", "Lower-middle", "Upper-middle", "Upper", "Single band", "Out of range"]),
    ]
    for column, (field, title, order) in zip(pattern_columns, pattern_specs):
        with column:
            st.markdown(f"**{title}**")
            pattern_data = grouped_attrition(filtered_df, field, order)
            if pattern_data.empty:
                st.caption("Data unavailable")
                continue
            pattern_chart = go.Figure(go.Bar(
                x=pattern_data[field],
                y=pattern_data["attrition_rate"],
                marker_color=theme.ATTRITION_COLORS["Left"],
                text=pattern_data["attrition_rate"].map(lambda value: f"{value:.1f}%"),
                textposition="outside",
                cliponaxis=False,
                customdata=pattern_data[["left", "employees"]].to_numpy(),
                hovertemplate="%{x}: %{y:.1f}% attrition<br>%{customdata[0]:,} left of %{customdata[1]:,}<extra></extra>",
            ))
            pattern_chart.update_layout(
                yaxis_title="Attrition Rate",
                yaxis={"ticksuffix": "%", "rangemode": "tozero"},
                xaxis_title=None,
                height=300,
                margin={"l": 8, "r": 8, "t": 16, "b": 45},
                showlegend=False,
            )
            pattern_chart.update_xaxes(tickangle=-25)
            st.plotly_chart(pattern_chart, use_container_width=True, config={"displayModeBar": False})

st.markdown(
    f'<div class="ei-footer"><strong>Employee Insights</strong><span>Source: {html.escape(data_source_label)}</span></div>',
    unsafe_allow_html=True,
)
