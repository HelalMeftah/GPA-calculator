# GradeFlow — GPA Calculator

Arabic-first responsive academic dashboard built with Python and Flask.

## Run locally

    python -m venv .venv
    # Windows PowerShell:
    .venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    python app.py

Open http://127.0.0.1:5000

## Features

- Weighted semester GPA for 4.0, 5.0, and 100-point scales.
- Dashboard with GPA, percentage, credit hours, course count, and performance overview.
- Cumulative GPA calculator and target GPA planner.
- What-if simulator to project GPA after changing course grades.
- Add, edit, and remove up to 30 courses.
- CSV import/export, local browser storage, dark mode, and print-friendly report.
- Responsive Arabic RTL interface and server-side validation.

## Tests

    python -m unittest discover -s tests -v

Data is stored in browser local storage. It is not uploaded to a database or synced across devices.
