# Employee Insights: HR Analytics Dashboard

An interactive Streamlit and Plotly dashboard for workforce composition, departments, compensation, experience, and attrition.

## Quick start

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run dashboard/app.py
```

Place a CSV or Excel workbook (`.csv`, `.xlsx`, `.xls`) in `data/raw/`, or upload one in the dashboard sidebar. The dashboard recognizes common column names automatically. If your source uses different names, set the relevant entries in `src/config.py` under `COLUMN_NAME_MAPPING`.

## Expected fields

Department, gender, job role, salary, age, years of experience, and attrition status. Employee ID or a name field is optional for privacy-safe leaderboards. Salary values should use a single currency and pay period; document the source units before sharing results.

Experience bands are configured in `src/config.py`: Entry 0–2 years, Mid 3–5, Senior 6–10, Expert 10+ (values above 10 fall into Expert; exactly 10 falls into Senior because the brief's ranges overlap at 10).

## Privacy and data handling

Use anonymized or sample records where possible. Leaderboards show initials when names are available, otherwise employee IDs or generated labels. Raw data is ignored by Git. Never commit sensitive source data.

## Project layout

- `src/` contains data loading, cleaning, metrics, and dashboard data logic.
- `dashboard/` contains the Streamlit interface and presentation styling.
- `data/raw/` is for source files; `data/processed/` is for derived files.
