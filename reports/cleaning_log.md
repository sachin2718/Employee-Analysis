# Cleaning log

Generated: 2026-12-11T14:16:05.435795+00:00

Cleaning decisions: first row per nonblank employee ID wins; exact full-row duplicates are removed afterward. Numeric missing values use the median. Missing descriptive text uses `Unknown`. Rows with missing or unrecognized attrition are excluded because an outcome must not be fabricated. Missing IDs receive unique placeholders. Impossible numeric observations are retained with row-level flags. Salary bands are dataset quartiles.

| Step | Rows before | Rows after | Details |
|---|---:|---:|---|
| Start | 60 | 60 | Raw input copied; original data remains untouched. |
| Review profiling report | 60 | 60 | C:\Users\Sachin KAS\OneDrive\Documents\employee\Employee-Analysis\reports\data_issues.md: Profiling has not run because `data/raw/` currently contains no supported CSV or Excel dataset.; Add the dataset to `data/raw/` and run `notebooks/01_profiling.ipynb`. The notebook will replace this note with observed issue counts and flagged row indices.; No source data was modified. |
| Standardize column names | 60 | 60 | Resolved fields: {'department': 'department', 'gender': 'gender', 'job_role': 'job_role', 'salary': 'salary', 'age': 'age', 'years_experience': 'years_experience', 'attrition': 'attrition', 'employee_id': 'employee_id'}. |
| Remove duplicates | 60 | 60 | Removed 0 later rows with repeated case-insensitive employee IDs; first source-order record retained. Removed 0 exact duplicate row(s). |
| Standardize text and labels | 60 | 60 | Trimmed/collapsed spaces, canonicalized case and configured aliases; attrition normalized to Yes/No. Unrecognized attrition labels treated as missing and logged for exclusion. |
| Parse numeric fields | 60 | 60 | Salary, age and years_experience converted to numeric; unparseable entries become missing for the strategy below. |
| Handle missing attrition | 60 | 60 | Removed 0 row(s) with missing or unrecognized attrition; an outcome cannot be safely inferred. |
| Impute missing values | 60 | 60 | No remaining missing values required imputation. |
| Flag impossible values | 60 | 60 | Impossible values are retained, not silently deleted. No configured suspicious values found. |
| Create derived columns | 60 | 60 | Added experience_level from config bins, age_group from configured age bands, and salary_band from dataset quartiles (negative salaries labeled Out of range). |
| Save cleaned data | 60 | 60 | Wrote data\processed\employees_cleaned.csv. |
