"""Regression checks for the employee cleaning pipeline."""

import pandas as pd

from src.clean_data import KEY_COLUMNS, clean_employee_data


def sample_data() -> pd.DataFrame:
    """Return a small dataset that exercises the expected HR fields."""
    return pd.DataFrame(
        {
            "Employee ID": ["E001", "E002", "E003", "E004", "E005"],
            "Department": [" hr ", "IT", None, "Finance", "HR"],
            "Gender": ["m", "FEMALE", "female", None, "Male"],
            "Job Role": ["hr specialist", "Software Engineer", "Analyst", "Analyst", "hr specialist"],
            "Salary": [50000, 72000, None, 64000, 53000],
            "Age": [25, 36, 42, 51, 16],
            "Years of Experience": [2, 10, 5, None, 3],
            "Attrition": ["No", "Yes", "Stayed", "No", "Yes"],
        }
    )


def clean_to_tmp_path(data: pd.DataFrame, tmp_path):
    return clean_employee_data(
        data,
        output_path=tmp_path / "employees_cleaned.csv",
        log_path=tmp_path / "cleaning_log.md",
    )[0]


def test_cleaned_data_has_no_duplicates(tmp_path):
    data = sample_data()
    data.loc[len(data)] = data.iloc[0]
    cleaned = clean_to_tmp_path(data, tmp_path)

    assert not cleaned.duplicated().any()
    assert cleaned["employee_id"].is_unique


def test_key_columns_have_no_nulls(tmp_path):
    cleaned = clean_to_tmp_path(sample_data(), tmp_path)

    assert set(KEY_COLUMNS).issubset(cleaned.columns)
    assert not cleaned[list(KEY_COLUMNS)].isna().any().any()


def test_attrition_is_normalized_to_yes_or_no(tmp_path):
    cleaned = clean_to_tmp_path(sample_data(), tmp_path)

    assert set(cleaned["attrition"].unique()) <= {"Yes", "No"}


def test_experience_level_is_assigned_to_every_row(tmp_path):
    cleaned = clean_to_tmp_path(sample_data(), tmp_path)

    assert cleaned["experience_level"].notna().all()
    assert cleaned["experience_level"].ne("").all()


def test_impossible_values_are_retained_and_flagged(tmp_path):
    cleaned = clean_to_tmp_path(sample_data(), tmp_path)

    flagged = cleaned.loc[cleaned["age"] < 18]
    assert len(flagged) == 1
    assert flagged.iloc[0]["age_group"] == "Under 18"
    assert "age_under_18" in flagged.iloc[0]["data_quality_flags"]


def test_output_and_row_count_log_are_written(tmp_path):
    output_path = tmp_path / "employees_cleaned.csv"
    log_path = tmp_path / "cleaning_log.md"
    clean_employee_data(sample_data(), output_path=output_path, log_path=log_path)

    assert output_path.exists()
    assert log_path.exists()
    log = log_path.read_text(encoding="utf-8")
    assert "Rows before" in log
    assert "Rows after" in log
