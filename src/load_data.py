"""Load HR source data and resolve common source column names."""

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


def discover_data_files(directory: str | Path = RAW_DATA_DIR) -> list[Path]:
    """Return supported source files from a folder, ordered by filename."""
    folder = Path(directory)
    return sorted(
        (path for path in folder.iterdir() if path.is_file() and path.suffix.lower() in SUPPORTED_SUFFIXES),
        key=lambda path: path.name.lower(),
    ) if folder.exists() else []


def _read_file(source: str | Path | BinaryIO) -> pd.DataFrame:
    """Read a CSV or Excel source into a dataframe without modifying it."""
    name = getattr(source, "name", str(source))
    suffix = Path(name).suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(source)
    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(source)
    raise ValueError("Unsupported file type. Provide a CSV or Excel (.xlsx/.xls) file.")


def load_employee_data(source: str | Path | BinaryIO | None = None) -> pd.DataFrame:
    """Load a supplied source or the sole supported file in ``data/raw``.

    If no source is supplied, exactly one CSV/Excel file must be present. This
    avoids silently profiling the wrong file when several datasets are stored.
    """
    if source is not None:
        return _read_file(source)
    files = discover_data_files()
    if not files:
        raise FileNotFoundError(
            f"No CSV or Excel file found in {RAW_DATA_DIR}. Add the HR dataset and retry."
        )
    if len(files) > 1:
        names = ", ".join(path.name for path in files)
        raise ValueError(
            f"Found multiple data files in {RAW_DATA_DIR}: {names}. "
            "Pass the intended file path explicitly to load_employee_data()."
        )
    return _read_file(files[0])


def resolve_columns(columns: list[str]) -> dict[str, str | None]:
    """Resolve standard HR field names from overrides or common aliases."""
    normalized = {
        str(column).strip().lower().replace("_", " "): column for column in columns
    }
    resolved: dict[str, str | None] = {}
    for standard, configured in COLUMN_NAME_MAPPING.items():
        if configured and configured in columns:
            resolved[standard] = configured
            continue
        aliases = COLUMN_ALIASES.get(standard, [standard.replace("_", " ")])
        resolved[standard] = next(
            (normalized[alias] for alias in aliases if alias in normalized), None
        )
    resolved["name"] = next(
        (normalized[alias] for alias in COLUMN_ALIASES["name"] if alias in normalized), None
    )
    return resolved
