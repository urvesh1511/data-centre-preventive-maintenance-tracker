-- Data Centre Preventive Maintenance Tracker — database schema
-- SQLite. Run with: sqlite3 maintenance.db < schema.sql
-- or let maintenance_tracker.py --init create the tables for you.

CREATE TABLE IF NOT EXISTS equipment (
    equipment_id TEXT PRIMARY KEY,
    name         TEXT NOT NULL,
    type         TEXT NOT NULL,
    location     TEXT NOT NULL,
    manufacturer TEXT,
    model        TEXT,
    install_date TEXT,          -- ISO date YYYY-MM-DD
    criticality  TEXT NOT NULL CHECK (criticality IN ('Critical', 'High', 'Medium', 'Low'))
);

CREATE TABLE IF NOT EXISTS maintenance_tasks (
    task_id        TEXT PRIMARY KEY,
    equipment_id   TEXT NOT NULL REFERENCES equipment (equipment_id),
    task_description TEXT NOT NULL,
    frequency      TEXT NOT NULL CHECK (frequency IN ('Daily', 'Weekly', 'Monthly', 'Quarterly', 'Yearly')),
    last_completed TEXT,        -- ISO date YYYY-MM-DD
    next_due       TEXT NOT NULL, -- ISO date YYYY-MM-DD
    technician     TEXT NOT NULL,
    notes          TEXT
);

CREATE TABLE IF NOT EXISTS work_orders (
    work_order_id TEXT PRIMARY KEY,
    task_id       TEXT REFERENCES maintenance_tasks (task_id),
    equipment_id  TEXT NOT NULL REFERENCES equipment (equipment_id),
    title         TEXT NOT NULL,
    technician    TEXT NOT NULL,
    opened_date   TEXT NOT NULL, -- ISO date YYYY-MM-DD
    due_date      TEXT NOT NULL, -- ISO date YYYY-MM-DD
    status        TEXT NOT NULL CHECK (status IN ('Open', 'In Progress', 'Closed')),
    priority      TEXT NOT NULL CHECK (priority IN ('High', 'Medium', 'Low')),
    notes         TEXT
);

-- Helpful indexes for the tracker's most common queries.
CREATE INDEX IF NOT EXISTS idx_tasks_next_due ON maintenance_tasks (next_due);
CREATE INDEX IF NOT EXISTS idx_tasks_equipment ON maintenance_tasks (equipment_id);
CREATE INDEX IF NOT EXISTS idx_work_orders_status ON work_orders (status);
