"""Normalize employee records and report each cleaning step's row counts."""

from __future__ import annotations

import logging

import pandas as pd

from src.config import ATTRITION_LABEL_MAPPING
from src.load_data import resolve_columns

logger = logging.getLogger(__name__)


def clean_employee_data(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, str | None]]:
    """Standardize field names and values while retaining all employee rows."""
    frame = raw.copy()
    before = len(frame)
    mapping = resolve_columns(list(frame.columns))
    rename = {source: standard for standard, source in mapping.items() if source and standard != "name"}
    frame = frame.rename(columns=rename)
    logger.info("Column normalization: %s rows before, %s rows after", before, len(frame))

    for column in ("department", "gender", "job_role"):
        if column in frame:
            frame[column] = frame[column].astype("string").str.strip().replace("", pd.NA)
    for column in ("salary", "age", "years_experience"):
        if column in frame:
            frame[column] = pd.to_numeric(frame[column], errors="coerce")

    if "attrition" in frame:
        labels = {str(key).strip().lower(): value for key, value in ATTRITION_LABEL_MAPPING.items()}
        def normalize_status(value: object) -> object:
            if pd.isna(value):
                return pd.NA
            cleaned = str(value).strip()
            return labels.get(cleaned.lower(), cleaned)
        frame["attrition"] = frame["attrition"].map(normalize_status).astype("string")

    if mapping.get("name"):
        name_column = mapping["name"]
        frame["_display_name"] = frame[name_column].astype("string").str.strip().map(
            lambda value: " ".join(f"{part[0].upper()}." for part in value.split())
            if pd.notna(value) and value.strip() else pd.NA
        )
    logger.info("Value normalization: %s rows before, %s rows after", before, len(frame))
    return frame, mapping
