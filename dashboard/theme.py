"""Shared palette and Plotly visual defaults for Employee Insights."""

from __future__ import annotations

import plotly.graph_objects as go
import plotly.io as pio

PRIMARY = "#315EFB"
CHART_COLORS = ["#22A699", "#7C6CF0", "#F4A340", "#E56B6F", "#4C8DDE"]
SUCCESS = "#168B78"
WARNING = "#D98B18"
DANGER = "#D94F5C"
NEUTRALS = {
    "900": "#172554",
    "700": "#334155",
    "500": "#64748B",
    "400": "#94A3B8",
    "300": "#CBD5E1",
    "200": "#E2E8F0",
    "100": "#F1F5F9",
    "50": "#F8FAFC",
}

# Keep category-to-color assignments fixed across all visualizations.
GENDER_COLORS = {
    "Male": "#4C8DDE",
    "Female": "#7C6CF0",
    "Non-binary": "#F4A340",
    "Other": "#22A699",
    "Unknown": "#94A3B8",
}
ATTRITION_COLORS = {
    "Stayed": "#22A699",
    "No": "#22A699",
    "Left": "#E56B6F",
    "Yes": "#E56B6F",
    "Unknown": "#94A3B8",
    "Not recorded": "#94A3B8",
}

FONT_FAMILY = "Aptos, Segoe UI, Arial, sans-serif"
TEMPLATE_NAME = "employee_insights"

EMPLOYEE_INSIGHTS_TEMPLATE = go.layout.Template(
    layout=go.Layout(
        colorway=CHART_COLORS,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": FONT_FAMILY, "color": NEUTRALS["700"], "size": 12},
        title={"font": {"family": FONT_FAMILY, "size": 16, "color": NEUTRALS["900"]}, "x": 0},
        hoverlabel={
            "bgcolor": "#FFFFFF",
            "bordercolor": NEUTRALS["200"],
            "font": {"family": FONT_FAMILY, "size": 12, "color": NEUTRALS["900"]},
            "namelength": -1,
        },
        hovermode="closest",
        xaxis={
            "showgrid": False,
            "showline": True,
            "linecolor": NEUTRALS["200"],
            "zeroline": False,
            "tickfont": {"color": NEUTRALS["500"]},
            "hoverformat": ",.2f",
        },
        yaxis={
            "showgrid": True,
            "gridcolor": NEUTRALS["100"],
            "showline": False,
            "zeroline": False,
            "tickfont": {"color": NEUTRALS["500"]},
            "hoverformat": ",.2f",
        },
        legend={"font": {"color": NEUTRALS["500"]}, "bgcolor": "rgba(0,0,0,0)"},
        margin={"l": 12, "r": 12, "t": 42, "b": 12},
    )
)

pio.templates[TEMPLATE_NAME] = EMPLOYEE_INSIGHTS_TEMPLATE
pio.templates.default = TEMPLATE_NAME
