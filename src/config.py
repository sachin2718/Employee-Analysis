"""Project paths and editable business configuration placeholders."""

from pathlib import Path

# Project root and data locations.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"

# Integer-year endpoints are inclusive for the first three bands. The overlap
# at 10 is resolved as Senior; Expert therefore means more than 10 years.
EXPERIENCE_LEVEL_BINS = {
    "Entry": (0, 2),
    "Mid": (3, 5),
    "Senior": (6, 10),
    "Expert": (10, None),
}

# Editable age groups. Out-of-policy ages are retained in Under 18 / Over 70.
AGE_GROUP_BINS = {
    "18-29": (18, 29),
    "30-39": (30, 39),
    "40-49": (40, 49),
    "50-59": (50, 59),
    "60-70": (60, 70),
}

# Map standard field names to the actual source dataset column names.
COLUMN_NAME_MAPPING = {
    "department": None,
    "gender": None,
    "job_role": None,
    "salary": None,
    "age": None,
    "years_experience": None,
    "attrition": None,
    "employee_id": None,
}

# Common typo/synonym maps; add dataset-specific spellings after profiling.
DEPARTMENT_VALUE_MAPPING = {
    "hr": "Human Resources",
    "human resource": "Human Resources",
    "human resources": "Human Resources",
    "human resouces": "Human Resources",
    "information technology": "IT",
}
JOB_ROLE_VALUE_MAPPING = {
    "hr specialist": "HR Specialist",
    "human resources specialist": "HR Specialist",
    "softwear engineer": "Software Engineer",
}
GENDER_VALUE_MAPPING = {
    "m": "Male",
    "male": "Male",
    "man": "Male",
    "f": "Female",
    "female": "Female",
    "woman": "Female",
    "non binary": "Non-binary",
    "nonbinary": "Non-binary",
    "non-binary": "Non-binary",
    "other": "Other",
}

# Normalize source attrition values to Yes/No as requested for cleaned output.
ATTRITION_LABEL_MAPPING = {
    "left": "Yes",
    "yes": "Yes",
    "true": "Yes",
    "1": "Yes",
    "stayed": "No",
    "no": "No",
    "false": "No",
    "0": "No",
}

# Attrition KPI color bands: below 10% is green, 10% through 20% is orange,
# and above 20% is red.
ATTRITION_RATE_THRESHOLDS = {
    "green_below": 10.0,
    "orange_through": 20.0,
}

