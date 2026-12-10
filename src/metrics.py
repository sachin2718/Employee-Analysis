"""Business metrics and chart-ready aggregations for the HR dashboard."""

from __future__ import annotations

import pandas as pd

from src.config import EXPERIENCE_LEVEL_BINS


def add_experience_level(frame: pd.DataFrame) -> pd.DataFrame:
    """Add configured experience bands when a years-experience field exists."""
    result = frame.copy()
    if "years_experience" not in result:
        return result

    def classify(value: float) -> str | None:
        if pd.isna(value) or value < 0:
            return None
        # Bins are checked in config order; 10 belongs to Senior at the overlap.
        for label, (low, high) in EXPERIENCE_LEVEL_BINS.items():
            if value >= low and (high is None or value <= high):
                return label
        return None

    result["experience_level"] = result["years_experience"].map(classify)
    return result


def summary_metrics(frame: pd.DataFrame) -> dict[str, float | int | None]:
    """Return filtered population KPIs using the brief's definitions."""
    return {
        "employees": int(len(frame)),
        "average_salary": frame["salary"].mean() if "salary" in frame else None,
        "departments": int(frame["department"].nunique(dropna=True)) if "department" in frame else None,
        "average_age": frame["age"].mean() if "age" in frame else None,
        "average_experience": frame["years_experience"].mean() if "years_experience" in frame else None,
        "highest_salary": frame["salary"].max() if "salary" in frame else None,
        "lowest_salary": frame["salary"].min() if "salary" in frame else None,
        "left": int(frame["attrition"].eq("Left").sum()) if "attrition" in frame else None,
        "attrition_rate": 100 * frame["attrition"].eq("Left").mean() if "attrition" in frame and len(frame) else None,
    }


def department_summary(frame: pd.DataFrame) -> pd.DataFrame:
    """Aggregate headcount, salary, experience and attrition by department."""
    if "department" not in frame:
        return pd.DataFrame()
    aggregations: dict[str, tuple[str, object]] = {"employees": ("department", "size")}
    if "salary" in frame:
        aggregations["average_salary"] = ("salary", "mean")
    if "years_experience" in frame:
        aggregations["average_experience"] = ("years_experience", "mean")
    if "attrition" in frame:
        aggregations["left"] = ("attrition", lambda col: col.eq("Left").sum())
        aggregations["attrition_rate"] = ("attrition", lambda col: 100 * col.eq("Left").mean())
    return frame.groupby("department", dropna=False).agg(**aggregations).reset_index()


def top_employees(frame: pd.DataFrame, metric: str, count: int = 5) -> pd.DataFrame:
    """Return leaders with anonymized identifiers where possible."""
    if metric not in frame:
        return pd.DataFrame()
    label = "_display_name" if "_display_name" in frame else "employee_id" if "employee_id" in frame else None
    out = frame.dropna(subset=[metric]).nlargest(count, metric).copy()
    out["Employee"] = out[label].fillna("Employee") if label else [f"Employee {i + 1}" for i in range(len(out))]
    return out[["Employee", metric]].rename(columns={metric: metric.replace("_", " ").title()})
