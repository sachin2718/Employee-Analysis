"""Project paths and editable business configuration placeholders."""

from pathlib import Path

# Project root and data locations.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"

# Replace with the approved experience bands when implementation begins.
EXPERIENCE_LEVEL_BINS = {
    "Entry": (0, 2),
    "Mid": (3, 5),
    "Senior": (6, 10),
    "Expert": (10, None),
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

# Map source attrition values to the standard labels Left and Stayed.
ATTRITION_LABEL_MAPPING = {
    "left": "Left",
    "yes": "Left",
    "no": "Stayed",
    "stayed": "Stayed",
}

