"""Database layer: all SQL lives here. Every query is parameterized."""
from contextlib import contextmanager
from pathlib import Path

import mysql.connector
from mysql.connector import Error, errorcode

from config import DB_CONFIG, DB_NAME

SCHEMA_FILE = Path(__file__).with_name("schema.sql")


class DatabaseError(Exception):
    """Friendly, user-displayable database error."""


class DuplicateStudentError(DatabaseError):
    """Raised when a unique constraint (student ID / email) is violated."""


def _translate(err: Error) -> DatabaseError:
    if err.errno == errorcode.ER_DUP_ENTRY:
        if "email" in (err.msg or "").lower():
            return DuplicateStudentError("A student with this email already exists.")
        return DuplicateStudentError("A student with this Student ID already exists.")
    if err.errno == errorcode.ER_ACCESS_DENIED_ERROR:
        return DatabaseError("Access denied. Check DB_USER / DB_PASSWORD.")
    if err.errno in (2003, 2002, 2005):
        return DatabaseError("Cannot connect to MySQL. Is the server running?")
    return DatabaseError(f"Database error: {err.msg}")


class StudentDB:
    @contextmanager
    def _cursor(self, commit=False, use_db=True):
        conn = None
        try:
            params = dict(DB_CONFIG)
            if use_db:
                params["database"] = DB_NAME
            conn = mysql.connector.connect(**params)
            cur = conn.cursor(dictionary=True)
            yield cur
            if commit:
                conn.commit()
        except Error as err:
            if conn is not None and conn.is_connected():
                conn.rollback()
            raise _translate(err) from err
        finally:
            if conn is not None and conn.is_connected():
                conn.close()

    def initialize(self):
        """Create the database and table if they don't exist."""
        statements = [s.strip() for s in SCHEMA_FILE.read_text().split(";") if s.strip()]
        with self._cursor(commit=True, use_db=False) as cur:
            for stmt in statements:
                cur.execute(stmt)

    # ---------- CRUD ----------
    def add_student(self, s: dict):
        sql = """INSERT INTO students
                 (student_id, name, email, phone, department, year, date_of_birth)
                 VALUES (%(student_id)s, %(name)s, %(email)s, %(phone)s,
                         %(department)s, %(year)s, %(date_of_birth)s)"""
        with self._cursor(commit=True) as cur:
            cur.execute(sql, s)

    def get_all(self):
        with self._cursor() as cur:
            cur.execute("SELECT student_id, name, email, phone, department, year, "
                        "date_of_birth FROM students ORDER BY student_id")
            return cur.fetchall()

    def get_by_id(self, student_id: str):
        with self._cursor() as cur:
            cur.execute("SELECT * FROM students WHERE student_id = %s", (student_id,))
            return cur.fetchone()

    def search(self, term: str):
        like = f"%{term}%"
        with self._cursor() as cur:
            cur.execute("SELECT student_id, name, email, phone, department, year, "
                        "date_of_birth FROM students "
                        "WHERE student_id LIKE %s OR name LIKE %s ORDER BY student_id",
                        (like, like))
            return cur.fetchall()

    def update_student(self, s: dict) -> bool:
        """Update by student_id (the primary key itself is not editable)."""
        sql = """UPDATE students SET name=%(name)s, email=%(email)s, phone=%(phone)s,
                 department=%(department)s, year=%(year)s, date_of_birth=%(date_of_birth)s
                 WHERE student_id=%(student_id)s"""
        with self._cursor(commit=True) as cur:
            cur.execute(sql, s)
            return cur.rowcount > 0

    def delete_student(self, student_id: str) -> bool:
        with self._cursor(commit=True) as cur:
            cur.execute("DELETE FROM students WHERE student_id = %s", (student_id,))
            return cur.rowcount > 0

    # ---------- Dashboard ----------
    def get_stats(self) -> dict:
        with self._cursor() as cur:
            cur.execute("SELECT COUNT(*) AS total, COUNT(DISTINCT department) AS depts, "
                        "ROUND(AVG(TIMESTAMPDIFF(YEAR, date_of_birth, CURDATE())), 1) AS avg_age "
                        "FROM students")
            summary = cur.fetchone()
            cur.execute("SELECT department, COUNT(*) AS count FROM students "
                        "GROUP BY department ORDER BY count DESC, department")
            by_dept = cur.fetchall()
            cur.execute("SELECT year, COUNT(*) AS count FROM students "
                        "GROUP BY year ORDER BY year")
            by_year = cur.fetchall()
        return {
            "total": summary["total"],
            "departments": summary["depts"],
            "avg_age": float(summary["avg_age"]) if summary["avg_age"] is not None else 0.0,
            "by_department": by_dept,
            "by_year": by_year,
        }
