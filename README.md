# Training Attendance Tools for Staff

This repository provides a Python CLI tool to manage staff training attendance using SQLite.

## Features
- Initialize a local attendance database.
- Add staff records and trainings.
- Schedule training sessions.
- Mark attendance with statuses (`present`, `absent`, `late`, `excused`).
- Generate reports by staff or by training.
- Export report data to CSV.

## Quick Start

```bash
python attendance_tools.py --db training_attendance.db init-db
python attendance_tools.py --db training_attendance.db add-staff --name "Alex Kim" --department "Operations" --email "alex@example.com"
python attendance_tools.py --db training_attendance.db add-training --title "Safety 101" --provider "HR" --mandatory
python attendance_tools.py --db training_attendance.db add-session --training-id 1 --date 2026-03-10 --location "Room A"
python attendance_tools.py --db training_attendance.db mark-attendance --staff-id 1 --session-id 1 --status present --notes "On time"
python attendance_tools.py --db training_attendance.db report-staff --staff-id 1 --csv reports/alex.csv
```

## Commands
- `init-db`
- `add-staff --name --department [--email]`
- `add-training --title [--provider] [--mandatory]`
- `add-session --training-id --date [--location]`
- `mark-attendance --staff-id --session-id --status [--notes]`
- `report-staff --staff-id [--csv]`
- `report-training --training-id [--csv]`

## Run Tests

```bash
python -m unittest -v
```
