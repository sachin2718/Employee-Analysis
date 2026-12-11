"""Cached data loading and shared dashboard filtering helpers."""

from __future__ import annotations

from pathlib import Path
from typing import BinaryIO

import pandas as pd
import streamlit as st

from src.config import PROCESSED_DATA_DIR
from src.load_data import load_employee_data
from src.metrics import add_experience_level


@st.cache_data(ttl=300, show_spinner=False)
def load_data(source: str | Path | BinaryIO | None = None) -> pd.DataFrame:
    """Load and clean employee data, caching the returned dataframe.

    With no explicit source, reads the unique file in ``data/raw``. If raw data
    is absent, it can use ``data/processed/employees_cleaned.csv``. Cleaning
    writes the processed output and cleaning log through the cleaning module.
    """
    if source is None:
        try:
            raw = load_employee_data()
        except FileNotFoundError:
            processed = PROCESSED_DATA_DIR / "employees_cleaned.csv"
            if not processed.exists():
                raise
            return prepare_dashboard_data(pd.read_csv(processed))
    else:
        raw = load_employee_data(source)

    from src.clean_data import clean_employee_data

    cleaned, _ = clean_employee_data(raw)
    return prepare_dashboard_data(cleaned)


def prepare_dashboard_data(frame: pd.DataFrame) -> pd.DataFrame:
    """Add the derived experience band if it has not already been assigned."""
    if "experience_level" in frame:
        return frame.copy()
    return add_experience_level(frame)


@st.cache_data(ttl=300, show_spinner=False)
def apply_filters(
    df: pd.DataFrame,
    departments: list[str] | None = None,
    genders: list[str] | None = None,
    job_roles: list[str] | None = None,
    experience_levels: list[str] | None = None,
    attrition_status: list[str] | None = None,
) -> pd.DataFrame:
    """Apply global filters; an empty or omitted selection means all values."""
    filtered = df.copy()
    selections = {
        "department": departments,
        "gender": genders,
        "job_role": job_roles,
        "experience_level": experience_levels,
        "attrition": attrition_status,
    }
    for column, selected in selections.items():
        if selected and column in filtered.columns:
            filtered = filtered.loc[filtered[column].astype("string").isin(selected)]
    return filtered
