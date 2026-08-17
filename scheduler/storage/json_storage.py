"""
JSON file-based storage backend. Thread-safe via a module-level lock.
"""
import json
import os
import threading
from typing import List, Optional

from scheduler.storage.base import BaseStorage
from scheduler.core.task import Task


class JSONStorage(BaseStorage):
    def __init__(self, filepath: str = "config/tasks.json"):
        self.filepath = filepath
        self._lock = threading.Lock()
        self._ensure_file()

    def _ensure_file(self) -> None:
        directory = os.path.dirname(self.filepath)
        if directory and not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)
        if not os.path.exists(self.filepath):
            with open(self.filepath, "w", encoding="utf-8") as f:
                json.dump({}, f)

    def _read_all(self) -> dict:
        with open(self.filepath, "r", encoding="utf-8") as f:
            content = f.read().strip()
            return json.loads(content) if content else {}

    def _write_all(self, data: dict) -> None:
        with open(self.filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, default=str)

    def save_task(self, task: Task) -> None:
        with self._lock:
            data = self._read_all()
            data[task.id] = task.to_dict()
            self._write_all(data)

    def get_task(self, task_id: str) -> Optional[Task]:
        with self._lock:
            data = self._read_all()
            record = data.get(task_id)
            return Task.from_dict(record) if record else None

    def get_all_tasks(self) -> List[Task]:
        with self._lock:
            data = self._read_all()
            return [Task.from_dict(record) for record in data.values()]

    def update_task(self, task: Task) -> None:
        self.save_task(task)  # overwrite semantics are identical here

    def delete_task(self, task_id: str) -> bool:
        with self._lock:
            data = self._read_all()
            if task_id in data:
                del data[task_id]
                self._write_all(data)
                return True
            return False
