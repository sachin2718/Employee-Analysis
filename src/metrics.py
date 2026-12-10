"""Filtered HR metrics and chart-ready aggregations."""

from __future__ import annotations

import pandas as pd

from src.config import EXPERIENCE_LEVEL_BINS

LEFT_LABELS = {"left", "yes", "true", "1"}
STAYED_LABELS = {"stayed", "no", "false", "0"}


def _status_series(df: pd.DataFrame) -> pd.Series:
    """Return attrition values normalized to the dashboard's Yes/No labels."""
    if "attrition" not in df:
        return pd.Series(pd.NA, index=df.index, dtype="string")
    raw = df["attrition"].astype("string").str.strip().str.casefold()
    def normalize(value: object) -> object:
        if pd.isna(value):
            return pd.NA
        if value in LEFT_LABELS:
            return "Yes"
        if value in STAYED_LABELS:
            return "No"
        return pd.NA
    return raw.map(normalize).astype("string")


def add_experience_level(frame: pd.DataFrame) -> pd.DataFrame:
    """Add configured experience bands when a years-experience field exists."""
    result = frame.copy()
    if "years_experience" not in result:
        return result

    def classify(value: float) -> str:
        if pd.isna(value):
            return "Unknown"
        if value < 0:
            return "Out of range"
        bands = list(EXPERIENCE_LEVEL_BINS.items())
        for index, (label, (low, high)) in enumerate(bands):
            if index == len(bands) - 1:
                if value > low:
                    return label
            else:
                next_low = bands[index + 1][1][0]
                if value >= low and (value <= high if high == next_low else value < next_low):
                    return label
        return "Out of range"

    result["experience_level"] = result["years_experience"].map(classify)
    return result


def total_employees(df: pd.DataFrame) -> int:
    """Count employee records in the filtered dataframe."""
    return int(len(df))


def average_salary(df: pd.DataFrame) -> float | None:
    """Return mean salary, or None when the field/data is unavailable."""
    return float(df["salary"].mean()) if "salary" in df and df["salary"].notna().any() else None


def total_departments(df: pd.DataFrame) -> int:
    """Count distinct non-null departments."""
    return int(df["department"].nunique()) if "department" in df else 0


def average_age(df: pd.DataFrame) -> float | None:
    """Return mean employee age."""
    return float(df["age"].mean()) if "age" in df and df["age"].notna().any() else None


def gender_distribution(df: pd.DataFrame) -> pd.DataFrame:
    """Return gender headcounts and shares for charting."""
    if "gender" not in df:
        return pd.DataFrame(columns=["gender", "employees", "share_percent"])
    counts = df["gender"].fillna("Unknown").value_counts(dropna=False).rename_axis("gender").reset_index(name="employees")
    total = int(counts["employees"].sum())
    counts["share_percent"] = counts["employees"].div(total).mul(100) if total else 0.0
    return counts


def employees_by_department(df: pd.DataFrame) -> pd.DataFrame:
    """Return employee count by department."""
    if "department" not in df:
        return pd.DataFrame(columns=["department", "employees"])
    return df.groupby("department", dropna=False).size().rename("employees").reset_index().sort_values("employees", ascending=False)


def department_avg_salary(df: pd.DataFrame) -> pd.DataFrame:
    """Return mean salary for each department."""
    if not {"department", "salary"}.issubset(df.columns):
        return pd.DataFrame(columns=["department", "average_salary"])
    return df.groupby("department", dropna=False)["salary"].mean().rename("average_salary").reset_index()


def top_department_by_count(df: pd.DataFrame) -> dict[str, object] | None:
    """Return the department and headcount for the largest team."""
    counts = employees_by_department(df)
    if counts.empty:
        return None
    row = counts.iloc[0]
    return {"department": row["department"], "employees": int(row["employees"])}


def department_job_roles(df: pd.DataFrame) -> pd.DataFrame:
    """Return job-role headcounts within each department."""
    if not {"department", "job_role"}.issubset(df.columns):
        return pd.DataFrame(columns=["department", "job_role", "employees"])
    return df.groupby(["department", "job_role"], dropna=False).size().rename("employees").reset_index()


def highest_salary(df: pd.DataFrame) -> float | None:
    """Return the highest salary in the filtered population."""
    return float(df["salary"].max()) if "salary" in df and df["salary"].notna().any() else None


def lowest_salary(df: pd.DataFrame) -> float | None:
    """Return the lowest salary in the filtered population."""
    return float(df["salary"].min()) if "salary" in df and df["salary"].notna().any() else None


def salary_distribution(df: pd.DataFrame) -> pd.Series:
    """Return non-null salary observations for a histogram or distribution plot."""
    if "salary" not in df:
        return pd.Series(dtype="float64", name="salary")
    return pd.to_numeric(df["salary"], errors="coerce").dropna().rename("salary")


def _leaderboard(df: pd.DataFrame, value_column: str, n: int) -> pd.DataFrame:
    """Build a privacy-conscious ranked table, preferring IDs to names."""
    if value_column not in df:
        return pd.DataFrame(columns=["employee", value_column])
    label_column = "employee_id" if "employee_id" in df else "_display_name" if "_display_name" in df else None
    leaders = df.dropna(subset=[value_column]).nlargest(max(0, n), value_column).copy()
    if label_column:
        leaders.insert(0, "employee", leaders[label_column].astype("string").fillna("Unknown"))
    else:
        leaders.insert(0, "employee", [f"Employee {i + 1}" for i in range(len(leaders))])
    return leaders[["employee", value_column]].reset_index(drop=True)


def top_paid_employees(df: pd.DataFrame, n: int = 5) -> pd.DataFrame:
    """Return the highest-paid employees, identified by ID or initials."""
    return _leaderboard(df, "salary", n)


def average_experience(df: pd.DataFrame) -> float | None:
    """Return mean years of experience."""
    column = "years_experience"
    return float(df[column].mean()) if column in df and df[column].notna().any() else None


def employees_by_experience_level(df: pd.DataFrame) -> pd.DataFrame:
    """Return employee counts by configured experience level."""
    if "experience_level" not in df:
        return pd.DataFrame(columns=["experience_level", "employees"])
    counts = df["experience_level"].fillna("Unknown").value_counts().rename_axis("experience_level").reset_index(name="employees")
    counts["_sort"] = counts["experience_level"].map({name: index for index, name in enumerate(EXPERIENCE_LEVEL_BINS)})
    return counts.sort_values(["_sort", "experience_level"], na_position="last").drop(columns="_sort").reset_index(drop=True)


def department_experience(df: pd.DataFrame) -> pd.DataFrame:
    """Return average experience by department."""
    if not {"department", "years_experience"}.issubset(df.columns):
        return pd.DataFrame(columns=["department", "average_experience"])
    return df.groupby("department", dropna=False)["years_experience"].mean().rename("average_experience").reset_index()


def most_experienced_employees(df: pd.DataFrame, n: int = 5) -> pd.DataFrame:
    """Return employees with the most years of experience."""
    return _leaderboard(df, "years_experience", n)


def total_left(df: pd.DataFrame) -> int:
    """Count employees normalized as left/Yes."""
    return int(_status_series(df).eq("Yes").sum())


def attrition_rate(df: pd.DataFrame) -> float | None:
    """Return attrition percent using all filtered employee rows as denominator."""
    if df.empty or "attrition" not in df:
        return None
    return float(_status_series(df).eq("Yes").fillna(False).mean() * 100)


def department_attrition(df: pd.DataFrame) -> pd.DataFrame:
    """Return department-level employee counts, left counts, and attrition rates."""
    if "department" not in df:
        return pd.DataFrame(columns=["department", "employees", "left", "attrition_rate"])
    working = df[["department"]].copy()
    working["_left"] = _status_series(df).eq("Yes").fillna(False).astype(int)
    result = working.groupby("department", dropna=False).agg(employees=("_left", "size"), left=("_left", "sum"), attrition_rate=("_left", lambda values: values.mean() * 100)).reset_index()
    return result


def stayed_vs_left(df: pd.DataFrame) -> pd.DataFrame:
    """Return counts of No/Stayed versus Yes/Left employees."""
    statuses = _status_series(df)
    counts = statuses.value_counts().reindex(["No", "Yes"], fill_value=0)
    return pd.DataFrame({"status": ["Stayed", "Left"], "employees": [int(counts["No"]), int(counts["Yes"])]})


# Backward-compatible aggregate helpers used by the current Streamlit page.
def summary_metrics(df: pd.DataFrame) -> dict[str, float | int | None]:
    """Return the main dashboard KPI values from an already-filtered dataframe."""
    return {
        "employees": total_employees(df),
        "average_salary": average_salary(df),
        "departments": total_departments(df),
        "average_age": average_age(df),
        "average_experience": average_experience(df),
        "highest_salary": highest_salary(df),
        "lowest_salary": lowest_salary(df),
        "left": total_left(df),
        "attrition_rate": attrition_rate(df),
    }


def department_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Return the combined summary shape expected by the existing dashboard."""
    counts = employees_by_department(df)
    if counts.empty:
        return pd.DataFrame()
    result = counts.merge(department_avg_salary(df), on="department", how="left")
    result = result.merge(department_experience(df), on="department", how="left")
    result = result.merge(department_attrition(df)[["department", "left", "attrition_rate"]], on="department", how="left")
    return result


def top_employees(df: pd.DataFrame, metric: str, count: int = 5) -> pd.DataFrame:
    """Compatibility wrapper for the dashboard's leaderboard tables."""
    result = _leaderboard(df, metric, count)
    return result.rename(columns={"employee": "Employee", metric: metric.replace("_", " ").title()})
