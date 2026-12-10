"""Load employee data from supported local files or an uploaded file."""

from __future__ import annotations

from pathlib import Path
from typing import BinaryIO

import pandas as pd

from src.config import COLUMN_NAME_MAPPING, RAW_DATA_DIR

SUPPORTED_SUFFIXES = {".csv", ".xlsx", ".xls"}
COLUMN_ALIASES = {
    "department": ["department", "dept", "team", "business unit"],
    "gender": ["gender", "sex"],
    "job_role": ["job role", "job title", "role", "position", "jobrole"],
    "salary": ["salary", "annual salary", "monthly salary", "income", "pay"],
    "age": ["age", "employee age"],
    "years_experience": ["years of experience", "years experience", "experience", "experience years", "yoe"],
    "attrition": ["attrition", "employment status", "left", "status", "employee status"],
    "employee_id": ["employee id", "employee number", "id", "emp id", "employeeid"],
    "name": ["name", "employee name", "full name"],
}


def _read_file(source: str | Path | BinaryIO) -> pd.DataFrame:
    """Read a CSV or Excel source into a dataframe."""
    name = getattr(source, "name", str(source))
    suffix = Path(name).suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(source)
    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(source)
    raise ValueError("Please provide a CSV or Excel (.xlsx/.xls) file.")


def load_employee_data(source: str | Path | BinaryIO | None = None) -> pd.DataFrame:
    """Load a selected source, or the first supported file in data/raw."""
    if source is not None:
        return _read_file(source)
    files = sorted(p for p in RAW_DATA_DIR.glob("*") if p.is_file() and p.suffix.lower() in SUPPORTED_SUFFIXES)
    if not files:
        raise FileNotFoundError(f"No CSV or Excel file found in {RAW_DATA_DIR}.")
    return _read_file(files[0])


def resolve_columns(columns: list[str]) -> dict[str, str | None]:
    """Resolve standard field names from config overrides or common aliases."""
    normalized = {str(col).strip().lower().replace("_", " "): col for col in columns}
    resolved: dict[str, str | None] = {}
    for standard, configured in COLUMN_NAME_MAPPING.items():
        if configured and configured in columns:
            resolved[standard] = configured
            continue
        aliases = COLUMN_ALIASES.get(standard, [standard.replace("_", " ")])
        resolved[standard] = next((normalized[a] for a in aliases if a in normalized), None)
    resolved["name"] = next((normalized[a] for a in COLUMN_ALIASES["name"] if a in normalized), None)
    return resolved
