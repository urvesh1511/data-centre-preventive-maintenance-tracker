# Data Centre Preventive Maintenance Tracker

A small command-line tool for tracking preventive maintenance on critical
data-centre equipment. It stores equipment, maintenance tasks and work
orders in SQLite, computes each task's status (**OK / Due Soon /
Overdue**) from its next due date, and prints lists and a summary report.

> **Disclaimer:** all data in this project is fictional sample data,
> created for demonstration purposes. Site names (for example `YYC-DC1`),
> equipment details and technician names are invented. Nothing here
> refers to a real employer, client, site or incident.

## What it covers

- **Equipment** — 12 items across UPS, generators, chillers, CRAC/CRAH
  units, chilled-water pumps, AHUs, switchgear and automatic transfer
  switches.
- **Maintenance schedule** — 22 tasks at daily, weekly, monthly,
  quarterly and yearly frequencies, each with a last completed date, a
  next due date, an assigned technician and work-order notes.
- **Work orders** — 8 sample work orders linked to tasks and equipment,
  with status (Open / In Progress / Closed) and priority.
- **Status logic** — relative to the reference date (today by default):
  - **Overdue** — next due date is in the past
  - **Due Soon** — next due date is within the next 7 days
  - **OK** — next due date is more than 7 days away

## Project structure

```
.
├── README.md                    # This file
├── maintenance_tracker.py       # CLI tool (Python standard library only)
├── schema.sql                   # SQLite schema for the three tables
├── equipment.csv                # Sample equipment list (12 items)
├── maintenance_schedule.csv     # Sample maintenance schedule (22 tasks)
├── work_orders.csv              # Sample work orders (8 records)
├── requirements.txt             # No third-party packages needed
└── maintenance.db               # Created by --init (not committed)
```

## Requirements

- Python 3.8 or newer. No third-party packages are required — the tool
  uses only the standard library (`sqlite3`, `csv`, `argparse`,
  `datetime`). `requirements.txt` records this explicitly.

## Usage

```bash
# 1. Create the database and load the sample data
python3 maintenance_tracker.py --init

# 2. List all equipment
python3 maintenance_tracker.py --list

# 3. Show overdue and due-soon tasks
python3 maintenance_tracker.py --due

# 4. Print a summary report
python3 maintenance_tracker.py --report

# 5. List work orders
python3 maintenance_tracker.py --work-orders

# Combine commands in one run
python3 maintenance_tracker.py --init --list --due --report

# Check status as of a specific date (useful for demos and testing)
python3 maintenance_tracker.py --as-of 2026-11-27 --due

# Use a different database file
python3 maintenance_tracker.py --db my_site.db --init --report
```

## Example output

```
Preventive Maintenance Summary Report
Reference date: 2026-11-27
============================================================
Equipment tracked:        12
Maintenance tasks:        22
Work orders:              8 (5 open, 1 open and overdue)

Task status:
  Overdue   9
  Due Soon  9
  OK        4

Tasks by frequency:
  Daily     3
  Weekly    3
  Monthly   4
  Quarterly 5
  Yearly    7

Tasks by technician:
  Alex Morgan  4
  Chris Novak  2
  Dana Kim     3
  Jordan Lee   4
  Priya Nair   4
  Riley Chen   2
  Sam Carter   3
```

The sample dates are set around late November 2026, so running the
report as of 2026-11-27 shows a realistic mix: some tasks overdue, some
due soon and some on schedule — exactly the situation a site team would
triage at a weekly maintenance meeting.

## Extending it

- Add equipment or tasks by editing the CSV files and re-running
  `--init` (it rebuilds the database from the CSVs).
- Use `schema.sql` directly if you prefer to manage the database with
  the `sqlite3` command-line tool:
  `sqlite3 maintenance.db < schema.sql`.
- The `--db` flag lets you keep a separate database per site, for
  example `yyc-dc1.db` and `yyc-dc2.db`.

## About the author

Built as a portfolio project by **Urvesh Maheshbhai Patel**, Site Lead,
Data Center Engineering Operations, AWS, July 2022–Present, to show how
preventive maintenance is planned, tracked and reported in a
mission-critical data-centre environment.
