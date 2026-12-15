# Employee Insights: HR Analytics Dashboard

Employee Insights is a Streamlit and Plotly dashboard for exploring workforce composition, salary, experience, departments, and attrition. Sidebar filters apply across all tabs. The dashboard includes an overview, department comparisons, salary analysis, experience analysis, and attrition patterns.

## Screenshots

Add current screenshots after launching the app. These placeholders are intentionally not checked-in images.

| View | Screenshot placeholder |
| --- | --- |
| Overview | `docs/screenshots/overview.png` |
| Departments | `docs/screenshots/departments.png` |
| Salary | `docs/screenshots/salary.png` |
| Experience | `docs/screenshots/experience.png` |
| Attrition | `docs/screenshots/attrition.png` |

## Setup

Python 3.11 or 3.12 is recommended. From the repository root, create and activate a virtual environment, then install the dependencies.

### Windows PowerShell

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Run locally

Start Streamlit from the repository root so project paths resolve consistently:

```bash
streamlit run dashboard/app.py
```

Upload a CSV or Excel file in the sidebar, or put exactly one supported file in `data/raw/`. Supported extensions are `.csv`, `.xlsx`, and `.xls`. The app recognizes common column aliases. If your source uses other names, set the relevant standard field in `COLUMN_NAME_MAPPING` in `src/config.py`.

## Build a Windows executable

On Windows, create the project virtual environment and install `requirements.txt`, then run:

```powershell
powershell -ExecutionPolicy Bypass -File .\build_exe.ps1
```

The script installs PyInstaller into `.venv` if needed and builds an onedir package at `dist_rebuilt/EmployeeInsights/`. Run `EmployeeInsights.exe` from that folder and keep the entire folder together when sharing it. The app opens in a browser and accepts a CSV or Excel upload. The build needs network access the first time if PyInstaller is not already installed.

## Data dictionary

The cleaner requires the seven core fields below. `employee_id` and a name field are optional. The dashboard uses employee IDs in leaderboards when present and does not show employee names.

| Canonical field | Type | Required | Description / accepted examples |
| --- | --- | --- | --- |
| `department` | Text | Yes | Employee’s department or team. Common aliases include `dept`, `team`, and `business unit`. |
| `gender` | Text | Yes | Gender category. Common alias: `sex`. Missing categories become `Unknown` during cleaning. |
| `job_role` | Text | Yes | Job title or role. Common aliases include `job title`, `role`, and `position`. |
| `salary` | Number | Yes | Salary amount. Use one currency and one pay period consistently throughout the file. |
| `age` | Number | Yes | Employee age in years. Implausible ages are retained and flagged for review. |
| `years_experience` | Number | Yes | Years of experience. Negative values are retained and flagged. |
| `attrition` | Text / boolean-like | Yes | Employment outcome. Values such as `Yes`/`No`, `Left`/`Stayed`, `true`/`false`, or `1`/`0` are normalized. Rows with missing or unrecognized outcomes are excluded by cleaning. |
| `employee_id` | Text | No | Stable unique identifier used for privacy-conscious leaderboards. |
| `name` | Text | No | Recognized during import for cleaning/initial generation; names are not displayed in leaderboards. |

The cleaner also derives `experience_level` and `salary_band`, and adds `age_group` and `data_quality_flags`. Experience bands are Entry (0–2 years), Mid (3–5), Senior (6–10), and Expert (more than 10); exactly 10 years is Senior. Salary bands are calculated from the current dataset. Missing numeric values are median-imputed, missing descriptive categories become `Unknown`, and cleaning decisions are recorded in `reports/cleaning_log.md`.

## KPI definitions

KPIs and charts recalculate from the current filtered employee population.

| KPI | Definition |
| --- | --- |
| Total Employees | Number of employee rows in the filtered dataset. |
| Average Salary | Arithmetic mean of salary values in the filtered dataset. |
| Total Departments | Count of distinct non-null department values after cleaning. |
| Average Employee Age | Arithmetic mean of age values in the filtered dataset. |
| Highest / Lowest Salary | Maximum / minimum salary value in the filtered dataset. |
| Median Salary | Median salary value in the filtered dataset. |
| Average Years of Experience | Arithmetic mean of years of experience in the filtered dataset. |
| Employees Who Left | Count of filtered rows normalized to attrition `Yes`. |
| Employees Stayed | Count of filtered rows normalized to attrition `No`. |
| Attrition Rate | Employees Who Left divided by all rows in the filtered dataset, shown as a percentage. |

Department, gender, experience-level, and salary-band attrition rates use the employees within each category as the denominator. Attrition KPI color thresholds are configured in `src/config.py`: green below 10%, orange from 10% through 20%, and red above 20%.

Salary values are displayed with a dollar sign by default. The app does not infer currency or pay period from the data; change the currency formatter in `dashboard/components.py` if the source is not USD.

## Privacy and data handling

- Prefer synthetic or anonymized employee data for demos and public deployments.
- Do not commit identifiable HR data, credentials, or private exports. The repository ignores the entire `data/` directory.
- Leaderboards omit names and show employee IDs where present. Without IDs, they use generated labels. IDs can still be sensitive; pseudonymize them when sharing screenshots or public demos.
- A file uploaded through the Streamlit sidebar is processed by the running app. A local `data/raw/` file must be available to the app process. On Community Cloud, files not committed or fetched from an external source are not automatically present.
- Streamlit secrets are for credentials and configuration values, not for storing a private CSV or Excel workbook. To use a private dataset in a deployed app, store it in an access-controlled database or object store, retrieve it with a least-privilege credential in `st.secrets`, and add the corresponding data-loading integration. This repository currently has no such connector.
- If a dataset or credential was committed accidentally, removing it from the latest commit is not enough; revoke exposed credentials and follow GitHub’s guidance to remove sensitive data from repository history.

## Folder structure

```text
Employee-Analysis/
├── .streamlit/
│   └── config.toml          # Streamlit theme and app settings
├── dashboard/
│   ├── app.py               # Main multi-tab dashboard
│   ├── components.py        # KPI cards, insights, and formatters
│   ├── theme.py             # Plotly palette and chart defaults
│   ├── style.css            # Dashboard styling
│   └── demo.py              # Design-system preview app
├── data/
│   ├── raw/                 # Local source files (git-ignored)
│   └── processed/           # Cleaned output (git-ignored)
├── notebooks/
│   └── 01_profiling.ipynb   # Read-only source data profiling
├── reports/                 # Profiling and cleaning summaries
├── src/
│   ├── clean_data.py        # Cleaning, normalization, and quality flags
│   ├── config.py            # Field mappings and business thresholds
│   ├── dashboard_data.py    # Loading, caching, and shared filters
│   ├── load_data.py         # CSV/Excel loading and field resolution
│   └── metrics.py           # Dashboard measures and aggregations
├── tests/                   # Cleaning, metrics, and filter tests
├── requirements.txt
└── README.md
```

## Deploy on Streamlit Community Cloud

### 1. Prepare the GitHub repository

1. Push the app code to a GitHub repository and ensure `requirements.txt` is at the repository root. This project’s entry point is `dashboard/app.py`.
2. Keep `.streamlit/config.toml` at the repository root. Community Cloud runs the app from the repository root even when the entry point is in a subdirectory.
3. Do not include private employee data in the repository. The `data/` directory is ignored by Git, so a local dataset will not travel with the deployment.
4. Make sure the GitHub account connected to Community Cloud has admin access to the repository. For a private repository, authorize Community Cloud for private repository access.

### 2. Create the Community Cloud app

1. Sign in at [share.streamlit.io](https://share.streamlit.io/) with GitHub and connect the account/repository if prompted.
2. Choose **Create app**, then **Yup, I have an app**.
3. Select the repository, branch, and entry point `dashboard/app.py`. Choose an optional app subdomain.
4. In **Advanced settings**, choose a supported Python version (Community Cloud currently defaults to Python 3.12) and add any secrets required by an external data connector.
5. Select **Deploy** and watch the build logs for dependency or startup errors.

Community Cloud installs dependencies from `requirements.txt` and redeploys the app when the connected GitHub branch changes. See Streamlit’s [deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) and [file organization guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/file-organization) for current UI and configuration details.

### 3. Choose a data approach

**Public demo:** Use synthetic or anonymized records. Either add a safe sample file to the repo and configure loading for that sample, or upload a sample through the app’s sidebar. Do not commit real HR records.

**Private dataset:** Keep the source in a private database or object store. Add a connector to `src/dashboard_data.py` (or another data-loading module) that retrieves the data using credentials from `st.secrets`. In Community Cloud, paste TOML credentials into the app’s **Advanced settings → Secrets** during deployment, or update them later in the app’s **Settings → Secrets**. For local development, put corresponding values in `.streamlit/secrets.toml`, add that file to `.gitignore`, and never commit it. Use read-only, least-privilege credentials and avoid logging records or secrets.

Example secret shape (the app needs connector code to use these values):

```toml
[employee_store]
endpoint = "https://storage.example.com"
container = "hr-analytics"
access_key = "replace-with-a-secret"
```

`st.secrets` only protects credentials from being committed in source control; it does not itself make a public app or its displayed employee data private. Set app visibility in Community Cloud’s **Settings → Sharing**, and invite only intended viewers. A private GitHub repository controls source access, while the app’s Community Cloud viewer setting controls who can open the deployed dashboard. Review Streamlit’s [secrets guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management), [app sharing guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/share-your-app), and [private repository setup](https://docs.streamlit.io/deploy/streamlit-community-cloud/get-started/connect-your-github-account).
