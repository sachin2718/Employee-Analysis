"""Clean employee records, retain quality flags, and log row counts."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from src.config import (
    AGE_GROUP_BINS,
    ATTRITION_LABEL_MAPPING,
    DEPARTMENT_VALUE_MAPPING,
    GENDER_VALUE_MAPPING,
    JOB_ROLE_VALUE_MAPPING,
    PROCESSED_DATA_DIR,
    PROJECT_ROOT,
)
from src.load_data import load_employee_data, resolve_columns

logger = logging.getLogger(__name__)
KEY_COLUMNS = ("department", "gender", "job_role", "salary", "age", "years_experience", "attrition")
TEXT_COLUMNS = ("department", "job_role", "gender")
NUMERIC_COLUMNS = ("salary", "age", "years_experience")


def _text_key(value: Any) -> str:
    """Normalize case and whitespace for dictionary matching."""
    return " ".join(str(value).strip().casefold().split())


def _standardize_category(series: pd.Series, field: str, mapping: dict[str, str]) -> pd.Series:
    """Normalize spacing/case and apply configured canonical labels."""
    def normalize(value: Any) -> Any:
        if pd.isna(value) or not str(value).strip():
            return pd.NA
        key = _text_key(value)
        if key in mapping:
            return mapping[key]
        if field == "gender":
            return str(value).strip().title()
        if key in {"it", "hr", "r&d", "qa", "ui", "ux"}:
            return key.upper()
        return " ".join(part.capitalize() for part in str(value).strip().split())
    return series.map(normalize).astype("string")


def _assign_experience_level(value: Any) -> str:
    """Assign configured levels; impossible negatives stay visible as flagged."""
    from src.config import EXPERIENCE_LEVEL_BINS

    if pd.isna(value):
        return "Unknown"
    value = float(value)
    if value < 0:
        return "Out of range"
    items = list(EXPERIENCE_LEVEL_BINS.items())
    if not items:
        return "Unconfigured"
    # The configured 0–2, 3–5, 6–10, 10+ bands are interpreted as
    # threshold bands for continuous year values; exactly 10 remains Senior.
    for index, (label, (lower, upper)) in enumerate(items):
        is_last = index == len(items) - 1
        if is_last:
            if value > lower:
                return label
        else:
            next_lower = items[index + 1][1][0]
            if value >= lower and (value <= upper if upper == next_lower else value < next_lower):
                return label
    return "Out of range"


def _make_age_group(value: Any) -> str:
    """Assign the configured age band, retaining impossible ages in named bands."""
    if pd.isna(value):
        return "Unknown"
    age = float(value)
    for label, (low, high) in AGE_GROUP_BINS.items():
        if age >= low and (high is None or age <= high):
            return label
    if age < 18:
        return "Under 18"
    if age > 70:
        return "Over 70"
    return "Unclassified"


def _make_salary_bands(series: pd.Series) -> pd.Series:
    """Create data-relative quartile bands; negative salaries remain flagged."""
    result = pd.Series("Out of range", index=series.index, dtype="string")
    valid = series[series >= 0].dropna()
    if valid.empty:
        result.loc[series.notna() & (series >= 0)] = "Single band"
        return result
    if valid.nunique() == 1:
        result.loc[valid.index] = "Single band"
        return result
    ranked = valid.rank(method="first")
    band_count = min(4, int(valid.nunique()))
    labels = ["Lower", "Lower-middle", "Upper-middle", "Upper"][:band_count]
    bands = pd.qcut(ranked, q=band_count, labels=labels, duplicates="drop").astype("string")
    result.loc[bands.index] = bands
    return result


def clean_employee_data(
    raw: pd.DataFrame,
    output_path: str | Path | None = None,
    log_path: str | Path | None = None,
) -> tuple[pd.DataFrame, dict[str, str | None]]:
    """Clean a copy of raw data, save a processed CSV and a stepwise log.

    Duplicate policy: when an employee ID column exists, retain the first
    nonblank occurrence of each normalized ID in source order; missing IDs are
    not treated as the same employee. Then remove exact full-row duplicates.
    Without an ID, only exact full-row duplicates are removed. Missing numeric
    values use the column median; missing descriptive categories become
    ``Unknown``. Rows with missing attrition are excluded because they cannot
    be classified as Yes/No without inventing an outcome. Implausible numeric
    values are retained and recorded in ``data_quality_flags``.
    """
    if not isinstance(raw, pd.DataFrame):
        raise TypeError("raw must be a pandas DataFrame")
    output_path = Path(output_path) if output_path else PROCESSED_DATA_DIR / "employees_cleaned.csv"
    log_path = Path(log_path) if log_path else PROJECT_ROOT / "reports" / "cleaning_log.md"
    log_entries: list[dict[str, Any]] = []

    def record(step: str, before: int, after: int, details: str) -> None:
        entry = {"step": step, "before": before, "after": after, "details": details}
        log_entries.append(entry)
        logger.info("%s: %s rows before, %s rows after. %s", step, before, after, details)

    frame = raw.copy().reset_index(drop=True)
    record("Start", len(frame), len(frame), "Raw input copied; original data remains untouched.")
    issue_report = PROJECT_ROOT / "reports" / "data_issues.md"
    report_findings = []
    if issue_report.exists():
        report_findings = [line[2:].strip() for line in issue_report.read_text(encoding="utf-8").splitlines() if line.startswith("- ")]
    report_context = "; ".join(report_findings) if report_findings else "No profiling issue report findings were available."
    record("Review profiling report", len(frame), len(frame), f"{issue_report}: {report_context}")
    mapping = resolve_columns(list(frame.columns))
    rename = {source: field for field, source in mapping.items() if source and field != "name"}
    frame = frame.rename(columns=rename)
    record("Standardize column names", len(raw), len(frame), f"Resolved fields: {rename or 'none'}.")
    if mapping.get("name"):
        name_column = mapping["name"]
        frame["_display_name"] = frame[name_column].astype("string").str.strip().map(
            lambda value: " ".join(f"{part[0].upper()}." for part in value.split())
            if pd.notna(value) and value.strip() else pd.NA
        )

    before = len(frame)
    if "employee_id" in frame:
        ids = frame["employee_id"].astype("string").str.strip()
        id_keys = ids.str.casefold()
        has_id = ids.notna() & ids.ne("").fillna(False)
        id_duplicate = has_id & id_keys.duplicated(keep="first")
        frame = frame.loc[~id_duplicate].copy()
        frame["employee_id"] = ids.loc[frame.index].replace("", pd.NA)
        duplicate_rule = f"Removed {int(id_duplicate.sum())} later rows with repeated case-insensitive employee IDs; first source-order record retained."
    else:
        duplicate_rule = "No employee ID column; exact full-row duplicate rule used."
    before_exact = len(frame)
    frame = frame.drop_duplicates(keep="first").copy()
    exact_removed = before_exact - len(frame)
    record("Remove duplicates", before, len(frame), f"{duplicate_rule} Removed {exact_removed} exact duplicate row(s).")

    # Standardize categorical values before imputing missing values.
    category_maps = {
        "department": DEPARTMENT_VALUE_MAPPING,
        "job_role": JOB_ROLE_VALUE_MAPPING,
        "gender": GENDER_VALUE_MAPPING,
    }
    before = len(frame)
    for field, values in category_maps.items():
        if field in frame:
            frame[field] = _standardize_category(frame[field], field, values)
    if "attrition" in frame:
        attrition_map = {_text_key(key): value for key, value in ATTRITION_LABEL_MAPPING.items()}
        frame["attrition"] = frame["attrition"].map(
            lambda value: pd.NA if pd.isna(value) or not str(value).strip() else attrition_map.get(_text_key(value), pd.NA)
        ).astype("string")
    record("Standardize text and labels", before, len(frame), "Trimmed/collapsed spaces, canonicalized case and configured aliases; attrition normalized to Yes/No. Unrecognized attrition labels treated as missing and logged for exclusion.")

    # Numeric parsing makes invalid strings missing so the imputation is explicit.
    before = len(frame)
    for field in NUMERIC_COLUMNS:
        if field in frame:
            frame[field] = pd.to_numeric(frame[field], errors="coerce")
    record("Parse numeric fields", before, len(frame), "Salary, age and years_experience converted to numeric; unparseable entries become missing for the strategy below.")

    # Do not fabricate an attrition outcome. Drop rows only where it is unknown.
    before = len(frame)
    if "attrition" in frame:
        frame = frame.loc[frame["attrition"].isin(["Yes", "No"])].copy()
    record("Handle missing attrition", before, len(frame), f"Removed {before - len(frame)} row(s) with missing or unrecognized attrition; an outcome cannot be safely inferred.")

    # Fill every remaining missing field with a documented, type-aware strategy.
    before = len(frame)
    strategies: list[str] = []
    for field in NUMERIC_COLUMNS:
        if field in frame and frame[field].isna().any():
            median = frame[field].median()
            if pd.isna(median):
                raise ValueError(f"Cannot impute {field}: the column has no valid numeric values.")
            missing_count = int(frame[field].isna().sum())
            frame[field] = frame[field].fillna(median)
            strategies.append(f"{field}: median ({median:g}) for {missing_count} missing/unparseable value(s)")
    for field in (*TEXT_COLUMNS, "attrition"):
        if field in frame and frame[field].isna().any():
            missing_count = int(frame[field].isna().sum())
            frame[field] = frame[field].fillna("Unknown").astype("string")
            strategies.append(f"{field}: 'Unknown' for {missing_count} missing value(s)")
    if "employee_id" in frame:
        missing_ids = frame["employee_id"].isna() | frame["employee_id"].astype("string").str.strip().eq("").fillna(False)
        for index in frame.index[missing_ids]:
            frame.loc[index, "employee_id"] = f"MISSING-ID-{index}"
        if missing_ids.any():
            strategies.append(f"employee_id: unique MISSING-ID placeholders for {int(missing_ids.sum())} absent ID(s); avoids merging distinct employees")
    # Other source columns: explicit Unknown for text, median for numeric.
    canonical = set(rename.values()) | {"_display_name", "data_quality_flags", "experience_level", "age_group", "salary_band"}
    for field in frame.columns:
        if field in canonical or field in frame.columns and not frame[field].isna().any():
            continue
        missing_count = int(frame[field].isna().sum())
        if pd.api.types.is_numeric_dtype(frame[field]):
            median = frame[field].median()
            if pd.isna(median):
                strategies.append(f"{field}: all values missing; left null because no defensible numeric imputation exists")
            else:
                frame[field] = frame[field].fillna(median)
                strategies.append(f"{field}: median ({median:g}) for {missing_count} missing value(s)")
        else:
            frame[field] = frame[field].fillna("Unknown")
            strategies.append(f"{field}: 'Unknown' for {missing_count} missing value(s)")
    record("Impute missing values", before, len(frame), "; ".join(strategies) if strategies else "No remaining missing values required imputation.")

    # Preserve impossible observations and make the reason visible on each row.
    before = len(frame)
    flags = pd.Series("", index=frame.index, dtype="string")
    def flag(mask: pd.Series, name: str) -> None:
        nonlocal flags
        mask = mask.fillna(False)
        flags.loc[mask] = flags.loc[mask].map(lambda old: f"{old}; {name}".strip("; "))
        if mask.any():
            strategies.append(f"{name}: {int(mask.sum())} row(s) flagged")
    if "salary" in frame:
        flag(frame["salary"] < 0, "negative_salary")
    if "age" in frame:
        flag(frame["age"] < 18, "age_under_18")
        flag(frame["age"] > 70, "age_over_70")
        flag(frame["age"] < 0, "negative_age")
    if "years_experience" in frame:
        flag(frame["years_experience"] < 0, "negative_experience")
    if {"age", "years_experience"}.issubset(frame.columns):
        flag(frame["years_experience"] > frame["age"] - 16, "experience_exceeds_age_minus_16")
    frame["data_quality_flags"] = flags.replace("", "None")
    record("Flag impossible values", before, len(frame), "Impossible values are retained, not silently deleted. " + ("; ".join(strategies[-8:]) if strategies else "No configured suspicious values found."))

    before = len(frame)
    if "years_experience" in frame:
        frame["experience_level"] = frame["years_experience"].map(_assign_experience_level).astype("string")
    else:
        frame["experience_level"] = "Unknown"
    if "age" in frame:
        frame["age_group"] = frame["age"].map(_make_age_group).astype("string")
    else:
        frame["age_group"] = "Unknown"
    if "salary" in frame:
        frame["salary_band"] = _make_salary_bands(frame["salary"])
    else:
        frame["salary_band"] = "Unknown"
    record("Create derived columns", before, len(frame), "Added experience_level from config bins, age_group from configured age bands, and salary_band from dataset quartiles (negative salaries labeled Out of range).")

    # Required analytics fields must be present and non-null in the deliverable.
    missing_key_columns = [field for field in KEY_COLUMNS if field not in frame]
    if missing_key_columns:
        raise ValueError(f"Required HR columns were not found: {', '.join(missing_key_columns)}")
    missing_keys = frame[list(KEY_COLUMNS)].isna().sum()
    if missing_keys.any():
        raise ValueError(f"Key columns still contain nulls after cleaning: {missing_keys[missing_keys > 0].to_dict()}")
    if not bool(frame["attrition"].isin(["Yes", "No"]).all()):
        raise ValueError("Attrition values must be Yes or No after cleaning.")
    if frame["experience_level"].isna().any():
        raise ValueError("Every row must receive an experience_level assignment.")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output_path, index=False)
    record("Save cleaned data", len(frame), len(frame), f"Wrote {output_path.relative_to(PROJECT_ROOT) if output_path.is_relative_to(PROJECT_ROOT) else output_path}.")
    log_lines = [
        "# Cleaning log", "", f"Generated: {datetime.now(timezone.utc).isoformat()}", "",
        "Cleaning decisions: first row per nonblank employee ID wins; exact full-row duplicates are removed afterward. Numeric missing values use the median. Missing descriptive text uses `Unknown`. Rows with missing or unrecognized attrition are excluded because an outcome must not be fabricated. Missing IDs receive unique placeholders. Impossible numeric observations are retained with row-level flags. Salary bands are dataset quartiles.",
        "", "| Step | Rows before | Rows after | Details |", "|---|---:|---:|---|",
    ]
    for entry in log_entries:
        details = str(entry["details"]).replace("|", "\\|").replace("\n", " ")
        log_lines.append(f"| {entry['step']} | {entry['before']} | {entry['after']} | {details} |")
    log_path.write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    logger.info("Cleaning log written to %s", log_path)
    return frame, mapping


if __name__ == "__main__":
    source = load_employee_data()
    cleaned, _ = clean_employee_data(source)
    print(f"Saved {len(cleaned):,} cleaned employee records to {PROCESSED_DATA_DIR / 'employees_cleaned.csv'}")
