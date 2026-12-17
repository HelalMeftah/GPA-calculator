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
- Multi-semester management: create and switch between semesters; each semester keeps its own courses and scale.
- Semester comparison table and chart. A semester GPA is shown only when all its course grades are entered.
- Arabic and English course names.
- Cumulative GPA API, target GPA planner, and what-if grade simulator.
- Add, edit, and remove up to 30 courses per semester.
- CSV import/export with support for the previous three-column format.
- Excel workbook export with separate sheets for current courses and semester comparison.
- PDF-ready Arabic report through the browser print dialog (choose **Save as PDF**).
- JSON backup and restore for moving your data between browsers or devices.
- Local browser storage, dark mode, responsive RTL interface, and server-side validation.

## External browser libraries

Chart.js powers the semester comparison chart; SheetJS creates Excel files. PDF reports use the browser's print-to-PDF feature. These libraries are loaded from public CDNs, so those actions require an internet connection.

## Tests

    python -m unittest discover -s tests -v

Data is stored in browser local storage. It is not uploaded to a database or synced automatically across devices. Use the JSON backup/restore feature to transfer data manually.


## Final exam grade planner

The planner estimates the score needed on a final exam to reach a target overall course grade. Enter coursework points already earned, the final exam's maximum points, and the desired overall grade (all on a 100-point course scale). The result indicates whether the target is mathematically achievable.

API: `POST /api/final-grade` with `coursework_earned`, `final_max`, and `target_total`.
