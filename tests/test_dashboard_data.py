"""Filter and dashboard reconciliation checks."""

import pandas as pd
import pytest

from src.dashboard_data import apply_filters
from src.metrics import (
    employees_by_department,
    employees_by_experience_level,
    gender_distribution,
    stayed_vs_left,
    total_employees,
)


@pytest.fixture
def employees():
    return pd.DataFrame(
        {
            "department": ["Sales", "Sales", "Sales", "IT", "IT", "HR"],
            "gender": ["Female", "Male", "Female", "Male", "Unknown", "Female"],
            "job_role": ["Rep", "Rep", "Lead", "Engineer", "Engineer", "Partner"],
            "experience_level": ["Entry", "Mid", "Senior", "Mid", "Expert", "Entry"],
            "attrition": ["No", "Yes", "No", "No", "Yes", "No"],
            "salary_band": ["Lower", "Lower", "Upper", "Upper", "Upper", "Lower"],
        }
    )


def test_each_filter_alone_and_combined(employees):
    cases = [
        ({"departments": ["Sales"]}, 3),
        ({"genders": ["Female"]}, 3),
        ({"job_roles": ["Engineer"]}, 2),
        ({"experience_levels": ["Entry"]}, 2),
        ({"attrition_status": ["Yes"]}, 2),
        ({"departments": ["IT"], "job_roles": ["Engineer"], "attrition_status": ["Yes"]}, 1),
    ]

    for filters, expected_count in cases:
        result = apply_filters(employees, **filters)
        assert len(result) == expected_count


def test_single_department_and_single_role(employees):
    department = apply_filters(employees, departments=["HR"])
    assert len(department) == 1
    assert department["department"].unique().tolist() == ["HR"]

    role = apply_filters(employees, job_roles=["Lead"])
    assert len(role) == 1
    assert role["job_role"].unique().tolist() == ["Lead"]


def test_empty_result_and_cleared_filters(employees):
    empty = apply_filters(employees, departments=["Finance"])
    assert empty.empty

    cleared = apply_filters(
        employees,
        departments=[],
        genders=[],
        job_roles=[],
        experience_levels=[],
        attrition_status=[],
    )
    pd.testing.assert_frame_equal(cleared, employees)


def test_dashboard_counts_reconcile_on_filtered_population(employees):
    filtered = apply_filters(employees, departments=["Sales", "IT"])
    total = total_employees(filtered)

    assert employees_by_department(filtered)["employees"].sum() == total
    assert gender_distribution(filtered)["employees"].sum() == total
    assert employees_by_experience_level(filtered)["employees"].sum() == total
    assert stayed_vs_left(filtered)["employees"].sum() == total
