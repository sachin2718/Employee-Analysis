"""Prepare filtered dashboard data and validate required analysis fields."""

from __future__ import annotations

import pandas as pd

from src.metrics import add_experience_level


def prepare_dashboard_data(frame: pd.DataFrame) -> pd.DataFrame:
    """Add derived fields and a stable normalized view for dashboard use."""
    return add_experience_level(frame)


def apply_filters(frame: pd.DataFrame, selections: dict[str, list[str]]) -> pd.DataFrame:
    """Apply all active global selections consistently across the dataframe."""
    filtered = frame.copy()
    for field, values in selections.items():
        if values and field in filtered:
            filtered = filtered[filtered[field].astype("string").isin(values)]
    return filtered


def available_fields(frame: pd.DataFrame) -> list[str]:
    """List standard fields present after cleaning."""
    fields = ["department", "gender", "job_role", "salary", "age", "years_experience", "experience_level", "attrition", "employee_id"]
    return [field for field in fields if field in frame]
