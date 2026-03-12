#!/usr/bin/env python3
"""Training attendance CLI tools for staff."""

from __future__ import annotations

import argparse
import csv
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


DEFAULT_DB = "training_attendance.db"


@dataclass
class AttendanceRow:
    staff_name: str
    department: str
    training_title: str
    session_date: str
    status: str


def connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS staff (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            department TEXT NOT NULL,
            email TEXT
        );

        CREATE TABLE IF NOT EXISTS trainings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            provider TEXT,
            mandatory INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            training_id INTEGER NOT NULL,
            session_date TEXT NOT NULL,
            location TEXT,
            FOREIGN KEY(training_id) REFERENCES trainings(id)
        );

        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            staff_id INTEGER NOT NULL,
            session_id INTEGER NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('present','absent','late','excused')),
            notes TEXT,
            UNIQUE(staff_id, session_id),
            FOREIGN KEY(staff_id) REFERENCES staff(id),
            FOREIGN KEY(session_id) REFERENCES sessions(id)
        );
        """
    )
    conn.commit()


def add_staff(conn: sqlite3.Connection, name: str, department: str, email: str | None) -> int:
    cur = conn.execute(
        "INSERT INTO staff(name, department, email) VALUES (?, ?, ?)",
        (name, department, email),
    )
    conn.commit()
    return cur.lastrowid


def add_training(conn: sqlite3.Connection, title: str, provider: str | None, mandatory: bool) -> int:
    cur = conn.execute(
        "INSERT INTO trainings(title, provider, mandatory) VALUES (?, ?, ?)",
        (title, provider, int(mandatory)),
    )
    conn.commit()
    return cur.lastrowid


def add_session(conn: sqlite3.Connection, training_id: int, session_date: str, location: str | None) -> int:
    cur = conn.execute(
        "INSERT INTO sessions(training_id, session_date, location) VALUES (?, ?, ?)",
        (training_id, session_date, location),
    )
    conn.commit()
    return cur.lastrowid


def mark_attendance(
    conn: sqlite3.Connection,
    staff_id: int,
    session_id: int,
    status: str,
    notes: str | None,
) -> int:
    cur = conn.execute(
        """
        INSERT INTO attendance(staff_id, session_id, status, notes)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(staff_id, session_id)
        DO UPDATE SET status=excluded.status, notes=excluded.notes
        """,
        (staff_id, session_id, status, notes),
    )
    conn.commit()
    return cur.lastrowid


def get_staff_report(conn: sqlite3.Connection, staff_id: int) -> list[AttendanceRow]:
    rows = conn.execute(
        """
        SELECT st.name AS staff_name,
               st.department AS department,
               t.title AS training_title,
               s.session_date AS session_date,
               a.status AS status
        FROM attendance a
        JOIN staff st ON st.id = a.staff_id
        JOIN sessions s ON s.id = a.session_id
        JOIN trainings t ON t.id = s.training_id
        WHERE st.id = ?
        ORDER BY s.session_date
        """,
        (staff_id,),
    ).fetchall()
    return [AttendanceRow(**dict(r)) for r in rows]


def get_training_report(conn: sqlite3.Connection, training_id: int) -> list[AttendanceRow]:
    rows = conn.execute(
        """
        SELECT st.name AS staff_name,
               st.department AS department,
               t.title AS training_title,
               s.session_date AS session_date,
               a.status AS status
        FROM attendance a
        JOIN staff st ON st.id = a.staff_id
        JOIN sessions s ON s.id = a.session_id
        JOIN trainings t ON t.id = s.training_id
        WHERE t.id = ?
        ORDER BY s.session_date, st.name
        """,
        (training_id,),
    ).fetchall()
    return [AttendanceRow(**dict(r)) for r in rows]


def export_report_csv(rows: Iterable[AttendanceRow], output_path: str) -> None:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["staff_name", "department", "training_title", "session_date", "status"])
        for row in rows:
            writer.writerow([
                row.staff_name,
                row.department,
                row.training_title,
                row.session_date,
                row.status,
            ])


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Training attendance tools for staff")
    p.add_argument("--db", default=DEFAULT_DB, help="Path to SQLite database")
    sp = p.add_subparsers(dest="command", required=True)

    sp.add_parser("init-db", help="Initialize the attendance database")

    p_staff = sp.add_parser("add-staff", help="Add a staff member")
    p_staff.add_argument("--name", required=True)
    p_staff.add_argument("--department", required=True)
    p_staff.add_argument("--email")

    p_training = sp.add_parser("add-training", help="Add a training")
    p_training.add_argument("--title", required=True)
    p_training.add_argument("--provider")
    p_training.add_argument("--mandatory", action="store_true")

    p_session = sp.add_parser("add-session", help="Add a training session")
    p_session.add_argument("--training-id", required=True, type=int)
    p_session.add_argument("--date", required=True, help="YYYY-MM-DD")
    p_session.add_argument("--location")

    p_att = sp.add_parser("mark-attendance", help="Mark attendance for staff")
    p_att.add_argument("--staff-id", required=True, type=int)
    p_att.add_argument("--session-id", required=True, type=int)
    p_att.add_argument("--status", required=True, choices=["present", "absent", "late", "excused"])
    p_att.add_argument("--notes")

    p_report_staff = sp.add_parser("report-staff", help="Report attendance by staff")
    p_report_staff.add_argument("--staff-id", required=True, type=int)
    p_report_staff.add_argument("--csv")

    p_report_training = sp.add_parser("report-training", help="Report attendance by training")
    p_report_training.add_argument("--training-id", required=True, type=int)
    p_report_training.add_argument("--csv")

    return p


def print_rows(rows: list[AttendanceRow]) -> None:
    if not rows:
        print("No attendance records found.")
        return
    for row in rows:
        print(
            f"{row.session_date} | {row.staff_name:<20} | {row.department:<15} | "
            f"{row.training_title:<30} | {row.status}"
        )


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    conn = connect(args.db)

    if args.command == "init-db":
        init_db(conn)
        print(f"Initialized database at {args.db}")
    elif args.command == "add-staff":
        staff_id = add_staff(conn, args.name, args.department, args.email)
        print(f"Added staff #{staff_id}")
    elif args.command == "add-training":
        training_id = add_training(conn, args.title, args.provider, args.mandatory)
        print(f"Added training #{training_id}")
    elif args.command == "add-session":
        session_id = add_session(conn, args.training_id, args.date, args.location)
        print(f"Added session #{session_id}")
    elif args.command == "mark-attendance":
        mark_attendance(conn, args.staff_id, args.session_id, args.status, args.notes)
        print("Attendance recorded")
    elif args.command == "report-staff":
        rows = get_staff_report(conn, args.staff_id)
        print_rows(rows)
        if args.csv:
            export_report_csv(rows, args.csv)
            print(f"Exported report to {args.csv}")
    elif args.command == "report-training":
        rows = get_training_report(conn, args.training_id)
        print_rows(rows)
        if args.csv:
            export_report_csv(rows, args.csv)
            print(f"Exported report to {args.csv}")


if __name__ == "__main__":
    main()
