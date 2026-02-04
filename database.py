"""
Database module for task storage using SQLite.
Handles all CRUD operations for tasks.
"""
import sqlite3
import os
from datetime import datetime, timedelta
from contextlib import contextmanager
from config import DATABASE_PATH, TIMEZONE

import pytz

TZ = pytz.timezone(TIMEZONE)


def now_th():
    """Get current datetime in Thailand timezone."""
    return datetime.now(TZ)


@contextmanager
def get_db():
    """Context manager for database connections."""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """Initialize the database schema."""
    with get_db() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                task_name TEXT NOT NULL,
                deadline TEXT NOT NULL,
                priority TEXT DEFAULT 'normal',
                status TEXT DEFAULT 'pending',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                notified_levels TEXT DEFAULT ''
            );

            CREATE INDEX IF NOT EXISTS idx_tasks_user_id ON tasks(user_id);
            CREATE INDEX IF NOT EXISTS idx_tasks_deadline ON tasks(deadline);
            CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
        """)


# =============================================
# Task CRUD Operations
# =============================================

def add_task(user_id: str, task_name: str, deadline: datetime) -> dict:
    """
    Add a new task for a user.

    Args:
        user_id: LINE user ID
        task_name: Name/description of the task
        deadline: Deadline datetime (timezone-aware)

    Returns:
        dict with task info
    """
    now = now_th()
    deadline_str = deadline.strftime("%Y-%m-%d %H:%M:%S")
    now_str = now.strftime("%Y-%m-%d %H:%M:%S")

    with get_db() as conn:
        cursor = conn.execute(
            """INSERT INTO tasks (user_id, task_name, deadline, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?)""",
            (user_id, task_name, deadline_str, now_str, now_str)
        )
        task_id = cursor.lastrowid

    return {
        "id": task_id,
        "task_name": task_name,
        "deadline": deadline,
        "deadline_str": deadline_str,
    }


def get_tasks_today(user_id: str) -> list:
    """
    Get all pending tasks for today for a user.
    Returns tasks sorted by deadline (earliest first).
    """
    now = now_th()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = now.replace(hour=23, minute=59, second=59, microsecond=0)

    with get_db() as conn:
        rows = conn.execute(
            """SELECT * FROM tasks
               WHERE user_id = ? AND status = 'pending'
                 AND deadline BETWEEN ? AND ?
               ORDER BY deadline ASC""",
            (user_id,
             today_start.strftime("%Y-%m-%d %H:%M:%S"),
             today_end.strftime("%Y-%m-%d %H:%M:%S"))
        ).fetchall()

    return [dict(row) for row in rows]


def get_all_pending_tasks(user_id: str) -> list:
    """
    Get all pending tasks for a user, sorted by deadline.
    """
    with get_db() as conn:
        rows = conn.execute(
            """SELECT * FROM tasks
               WHERE user_id = ? AND status = 'pending'
               ORDER BY deadline ASC""",
            (user_id,)
        ).fetchall()

    return [dict(row) for row in rows]


def get_task_by_id(task_id: int, user_id: str) -> dict | None:
    """Get a specific task by ID (scoped to user)."""
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM tasks WHERE id = ? AND user_id = ?",
            (task_id, user_id)
        ).fetchone()

    return dict(row) if row else None


def delete_task(task_id: int, user_id: str) -> bool:
    """
    Delete a task by ID.
    Returns True if deleted, False if not found.
    """
    with get_db() as conn:
        cursor = conn.execute(
            "DELETE FROM tasks WHERE id = ? AND user_id = ?",
            (task_id, user_id)
        )
    return cursor.rowcount > 0


def update_task(task_id: int, user_id: str, **kwargs) -> bool:
    """
    Update a task's fields.
    Supported kwargs: task_name, deadline (datetime), status
    Returns True if updated.
    """
    updates = []
    values = []

    if "task_name" in kwargs:
        updates.append("task_name = ?")
        values.append(kwargs["task_name"])

    if "deadline" in kwargs:
        updates.append("deadline = ?")
        dl = kwargs["deadline"]
        if isinstance(dl, datetime):
            values.append(dl.strftime("%Y-%m-%d %H:%M:%S"))
        else:
            values.append(dl)

    if "status" in kwargs:
        updates.append("status = ?")
        values.append(kwargs["status"])

    if not updates:
        return False

    updates.append("updated_at = ?")
    values.append(now_th().strftime("%Y-%m-%d %H:%M:%S"))
    values.extend([task_id, user_id])

    with get_db() as conn:
        cursor = conn.execute(
            f"UPDATE tasks SET {', '.join(updates)} WHERE id = ? AND user_id = ?",
            values
        )
    return cursor.rowcount > 0


def mark_task_done(task_id: int, user_id: str) -> bool:
    """Mark a task as completed."""
    return update_task(task_id, user_id, status="done")


def update_notified_level(task_id: int, level: str):
    """Record that a notification was sent for a specific reminder level."""
    with get_db() as conn:
        row = conn.execute(
            "SELECT notified_levels FROM tasks WHERE id = ?",
            (task_id,)
        ).fetchone()

        if row:
            current = row["notified_levels"] or ""
            levels = set(current.split(",")) if current else set()
            levels.add(str(level))
            new_levels = ",".join(sorted(levels))

            conn.execute(
                "UPDATE tasks SET notified_levels = ? WHERE id = ?",
                (new_levels, task_id)
            )


def get_tasks_needing_notification() -> list:
    """
    Get all pending tasks across all users that are approaching their deadline
    and haven't been fully notified yet.
    """
    with get_db() as conn:
        rows = conn.execute(
            """SELECT * FROM tasks
               WHERE status = 'pending'
                 AND deadline > ?
               ORDER BY deadline ASC""",
            (now_th().strftime("%Y-%m-%d %H:%M:%S"),)
        ).fetchall()

    return [dict(row) for row in rows]


def get_overdue_tasks(user_id: str) -> list:
    """Get tasks that are past their deadline."""
    now = now_th()
    with get_db() as conn:
        rows = conn.execute(
            """SELECT * FROM tasks
               WHERE user_id = ? AND status = 'pending'
                 AND deadline < ?
               ORDER BY deadline ASC""",
            (user_id, now.strftime("%Y-%m-%d %H:%M:%S"))
        ).fetchall()

    return [dict(row) for row in rows]
