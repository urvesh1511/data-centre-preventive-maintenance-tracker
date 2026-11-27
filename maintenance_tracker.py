#!/usr/bin/env python3
"""Data Centre Preventive Maintenance Tracker.

A small command-line tool for tracking preventive maintenance on
critical data-centre equipment (UPS, generators, chillers, CRAC/CRAH
units, pumps, AHUs and switchgear). Equipment, maintenance tasks and
work orders are stored in SQLite; the sample CSV files ship with the
project and can be loaded with ``--init``.

Usage:
    python3 maintenance_tracker.py --init      # create DB, load sample data
    python3 maintenance_tracker.py --list      # list all equipment
    python3 maintenance_tracker.py --due       # show overdue / due-soon tasks
    python3 maintenance_tracker.py --report    # print a summary report
    python3 maintenance_tracker.py --work-orders
    python3 maintenance_tracker.py --as-of 2026-11-27 --due   # status as of a date

Status rules (relative to the reference date):
    Overdue   - next due date is before the reference date
    Due Soon  - next due date is within the next 7 days
    OK        - next due date is more than 7 days away

Only the Python standard library is used (sqlite3, csv, argparse,
datetime). No third-party packages are required.
"""

import argparse
import csv
import os
import sqlite3
import sys
from datetime import date, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB = os.path.join(BASE_DIR, "maintenance.db")
SCHEMA_FILE = os.path.join(BASE_DIR, "schema.sql")
DUE_SOON_DAYS = 7


def parse_args():
    parser = argparse.ArgumentParser(
        description="Data centre preventive maintenance tracker."
    )
    parser.add_argument("--db", default=DEFAULT_DB,
                        help="path to the SQLite database (default: maintenance.db)")
    parser.add_argument("--init", action="store_true",
                        help="create the database and load the sample CSV data")
    parser.add_argument("--list", action="store_true",
                        help="list all equipment")
    parser.add_argument("--due", action="store_true",
                        help="show overdue and due-soon maintenance tasks")
    parser.add_argument("--report", action="store_true",
                        help="print a summary report")
    parser.add_argument("--work-orders", action="store_true",
                        help="list work orders")
    parser.add_argument("--as-of", default=None,
                        help="reference date YYYY-MM-DD for status checks "
                             "(default: today)")
    return parser.parse_args()


def get_reference_date(as_of):
    if as_of:
        try:
            return date.fromisoformat(as_of)
        except ValueError:
            print(f"Error: --as-of must be a date like 2026-11-27, got '{as_of}'.",
                  file=sys.stderr)
            sys.exit(2)
    return date.today()


def task_status(next_due, ref_date):
    """Return OK / Due Soon / Overdue for a task due on ``next_due``."""
    due = date.fromisoformat(next_due)
    if due < ref_date:
        return "Overdue"
    if due <= ref_date + timedelta(days=DUE_SOON_DAYS):
        return "Due Soon"
    return "OK"


def connect(db_path):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def load_schema(conn):
    with open(SCHEMA_FILE, encoding="utf-8") as fh:
        conn.executescript(fh.read())


def load_csv(conn, filename, table, columns):
    path = os.path.join(BASE_DIR, filename)
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    placeholders = ", ".join("?" for _ in columns)
    conn.executemany(
        f"INSERT OR REPLACE INTO {table} ({', '.join(columns)}) "
        f"VALUES ({placeholders})",
        [[row[c] for c in columns] for row in rows],
    )
    return len(rows)


def init_db(db_path):
    if os.path.exists(db_path):
        os.remove(db_path)
    conn = connect(db_path)
    try:
        load_schema(conn)
        n_eq = load_csv(conn, "equipment.csv", "equipment",
                        ["equipment_id", "name", "type", "location",
                         "manufacturer", "model", "install_date", "criticality"])
        n_tasks = load_csv(conn, "maintenance_schedule.csv", "maintenance_tasks",
                           ["task_id", "equipment_id", "task_description",
                            "frequency", "last_completed", "next_due",
                            "technician", "notes"])
        n_wos = load_csv(conn, "work_orders.csv", "work_orders",
                         ["work_order_id", "task_id", "equipment_id", "title",
                          "technician", "opened_date", "due_date", "status",
                          "priority", "notes"])
        conn.commit()
    finally:
        conn.close()
    print(f"Initialised {db_path}")
    print(f"  Loaded {n_eq} equipment items, {n_tasks} maintenance tasks, "
          f"{n_wos} work orders.")


def require_db(db_path):
    if not os.path.exists(db_path):
        print(f"No database found at {db_path}. Run with --init first.",
              file=sys.stderr)
        sys.exit(1)


def list_equipment(conn):
    rows = conn.execute(
        "SELECT * FROM equipment ORDER BY type, name").fetchall()
    print(f"\nEquipment ({len(rows)} items)")
    print(f"{'ID':<8} {'Name':<10} {'Type':<20} {'Location':<32} {'Criticality':<10}")
    print("-" * 84)
    for r in rows:
        print(f"{r['equipment_id']:<8} {r['name']:<10} {r['type']:<20} "
              f"{r['location']:<32} {r['criticality']:<10}")
    print()


def list_due_tasks(conn, ref_date):
    rows = conn.execute(
        "SELECT t.*, e.name AS equipment_name "
        "FROM maintenance_tasks t JOIN equipment e "
        "ON e.equipment_id = t.equipment_id "
        "ORDER BY t.next_due").fetchall()
    overdue = [r for r in rows if task_status(r["next_due"], ref_date) == "Overdue"]
    due_soon = [r for r in rows if task_status(r["next_due"], ref_date) == "Due Soon"]

    def show(title, items):
        print(f"\n{title} ({len(items)})")
        if not items:
            print("  None.")
            return
        print(f"{'Task':<7} {'Equipment':<10} {'Due':<11} {'Frequency':<10} "
              f"{'Technician':<13} Description")
        print("-" * 100)
        for r in items:
            print(f"{r['task_id']:<7} {r['equipment_name']:<10} {r['next_due']:<11} "
                  f"{r['frequency']:<10} {r['technician']:<13} {r['task_description']}")

    show("OVERDUE tasks", overdue)
    show("DUE SOON tasks (within 7 days)", due_soon)
    print()
    return len(overdue), len(due_soon)


def list_work_orders(conn):
    rows = conn.execute(
        "SELECT w.*, e.name AS equipment_name FROM work_orders w "
        "JOIN equipment e ON e.equipment_id = w.equipment_id "
        "ORDER BY w.due_date").fetchall()
    print(f"\nWork orders ({len(rows)})")
    print(f"{'WO':<9} {'Task':<7} {'Equipment':<10} {'Due':<11} {'Status':<12} "
          f"{'Priority':<9} Title")
    print("-" * 100)
    for r in rows:
        print(f"{r['work_order_id']:<9} {r['task_id']:<7} {r['equipment_name']:<10} "
              f"{r['due_date']:<11} {r['status']:<12} {r['priority']:<9} {r['title']}")
    print()


def print_report(conn, ref_date):
    equipment = conn.execute("SELECT COUNT(*) FROM equipment").fetchone()[0]
    tasks = conn.execute(
        "SELECT * FROM maintenance_tasks").fetchall()
    work_orders = conn.execute("SELECT * FROM work_orders").fetchall()

    counts = {"OK": 0, "Due Soon": 0, "Overdue": 0}
    by_frequency = {}
    by_technician = {}
    for t in tasks:
        status = task_status(t["next_due"], ref_date)
        counts[status] += 1
        by_frequency[t["frequency"]] = by_frequency.get(t["frequency"], 0) + 1
        by_technician[t["technician"]] = by_technician.get(t["technician"], 0) + 1

    open_wos = [w for w in work_orders if w["status"] != "Closed"]
    overdue_wos = [w for w in open_wos
                   if date.fromisoformat(w["due_date"]) < ref_date]

    print("\nPreventive Maintenance Summary Report")
    print(f"Reference date: {ref_date.isoformat()}")
    print("=" * 60)
    print(f"Equipment tracked:        {equipment}")
    print(f"Maintenance tasks:        {len(tasks)}")
    print(f"Work orders:              {len(work_orders)} "
          f"({len(open_wos)} open, {len(overdue_wos)} open and overdue)")
    print()
    print("Task status:")
    for status in ("Overdue", "Due Soon", "OK"):
        print(f"  {status:<9} {counts[status]}")
    print()
    print("Tasks by frequency:")
    for freq in ("Daily", "Weekly", "Monthly", "Quarterly", "Yearly"):
        print(f"  {freq:<10} {by_frequency.get(freq, 0)}")
    print()
    print("Tasks by technician:")
    for tech in sorted(by_technician):
        print(f"  {tech:<13} {by_technician[tech]}")
    print()
    if counts["Overdue"]:
        print("Action required: overdue tasks need scheduling first — "
              "see --due for the list.")
    else:
        print("No overdue tasks. All maintenance is on schedule.")
    print()


def main():
    args = parse_args()
    ref_date = get_reference_date(args.as_of)

    if args.init:
        init_db(args.db)
        # --init on its own just builds the database.
        if not (args.list or args.due or args.report or args.work_orders):
            return

    require_db(args.db)
    conn = connect(args.db)
    try:
        did_something = False
        if args.list:
            list_equipment(conn)
            did_something = True
        if args.due:
            list_due_tasks(conn, ref_date)
            did_something = True
        if args.work_orders:
            list_work_orders(conn)
            did_something = True
        if args.report:
            print_report(conn, ref_date)
            did_something = True
        if not did_something:
            print("Nothing to do. Try one of: --init, --list, --due, "
                  "--report, --work-orders")
            print("Run with --help for full usage.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
