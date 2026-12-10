"""Regression checks for employee metric edge cases."""

import pandas as pd

from src.metrics import attrition_rate, department_attrition


def test_attrition_rate_uses_all_rows_when_status_is_unrecognized():
    frame = pd.DataFrame({"attrition": ["Yes", "Unrecognized"]})

    assert attrition_rate(frame) == 50.0


def test_department_attrition_handles_unrecognized_status():
    frame = pd.DataFrame(
        {
            "department": ["Sales", "Sales"],
            "attrition": ["Yes", "Unrecognized"],
        }
    )

    result = department_attrition(frame).iloc[0]

    assert result["employees"] == 2
    assert result["left"] == 1
    assert result["attrition_rate"] == 50.0
