
import sqlite3
from pathlib import Path

DB_DIR = Path(__file__).parent / "data"
DB_PATH = DB_DIR / "anchor.db"


def get_connection():
    DB_DIR.mkdir(exist_ok=True)

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def initialize_database():
    with get_connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT DEFAULT '',
                status TEXT DEFAULT 'active',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT DEFAULT '',
                priority TEXT DEFAULT 'medium',
                status TEXT DEFAULT 'pending',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (project_id)
                    REFERENCES projects(id)
            );
        """)


def create_project(name, description=""):
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO projects (name, description)
            VALUES (?, ?)
            """,
            (name, description)
        )


def get_projects():
    with get_connection() as conn:
        return conn.execute(
            """
            SELECT * FROM projects
            WHERE status = 'active'
            ORDER BY created_at DESC
            """
        ).fetchall()


def create_task(project_id, title, description="", priority="medium"):
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO tasks
            (project_id, title, description, priority)
            VALUES (?, ?, ?, ?)
            """,
            (project_id, title, description, priority)
        )


def get_tasks(project_id):
    with get_connection() as conn:
        return conn.execute(
            """
            SELECT * FROM tasks
            WHERE project_id = ?
            ORDER BY
                CASE priority
                    WHEN 'high' THEN 1
                    WHEN 'medium' THEN 2
                    WHEN 'low' THEN 3
                END,
                created_at DESC
            """,
            (project_id,)
        ).fetchall()


def complete_task(task_id):
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE tasks
            SET status = 'completed'
            WHERE id = ?
            """,
            (task_id,)
        )
