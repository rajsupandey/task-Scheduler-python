"""
SQLite-based storage backend.
"""
import json
import os
import sqlite3
import threading
from typing import List, Optional

from scheduler.storage.base import BaseStorage
from scheduler.core.task import Task

_SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    task_type TEXT NOT NULL,
    func_name TEXT,
    command TEXT,
    args TEXT,
    kwargs TEXT,
    schedule_type TEXT NOT NULL,
    schedule_value TEXT,
    max_retries INTEGER,
    retry_delay REAL,
    status TEXT,
    enabled INTEGER,
    created_at TEXT,
    last_run TEXT,
    next_run TEXT,
    run_count INTEGER,
    last_error TEXT
);
"""


class SQLiteStorage(BaseStorage):
    def __init__(self, db_path: str = "config/tasks.db"):
        self.db_path = db_path
        self._lock = threading.Lock()
        directory = os.path.dirname(db_path)
        if directory and not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(_SCHEMA)

    @staticmethod
    def _task_to_row(task: Task) -> dict:
        d = task.to_dict()
        d["args"] = json.dumps(d["args"])
        d["kwargs"] = json.dumps(d["kwargs"])
        d["enabled"] = int(d["enabled"])
        return d

    @staticmethod
    def _row_to_task(row: sqlite3.Row) -> Task:
        d = dict(row)
        d["args"] = json.loads(d["args"] or "[]")
        d["kwargs"] = json.loads(d["kwargs"] or "{}")
        d["enabled"] = bool(d["enabled"])
        return Task.from_dict(d)

    def save_task(self, task: Task) -> None:
        row = self._task_to_row(task)
        columns = ", ".join(row.keys())
        placeholders = ", ".join(f":{k}" for k in row.keys())
        with self._lock, self._connect() as conn:
            conn.execute(
                f"INSERT OR REPLACE INTO tasks ({columns}) VALUES ({placeholders})", row
            )

    def get_task(self, task_id: str) -> Optional[Task]:
        with self._lock, self._connect() as conn:
            cur = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
            row = cur.fetchone()
            return self._row_to_task(row) if row else None

    def get_all_tasks(self) -> List[Task]:
        with self._lock, self._connect() as conn:
            cur = conn.execute("SELECT * FROM tasks")
            return [self._row_to_task(row) for row in cur.fetchall()]

    def update_task(self, task: Task) -> None:
        self.save_task(task)

    def delete_task(self, task_id: str) -> bool:
        with self._lock, self._connect() as conn:
            cur = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            return cur.rowcount > 0
