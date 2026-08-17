"""
Task model: represents a single schedulable unit of work.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from typing import Any, Optional


VALID_TASK_TYPES = ("function", "shell")
VALID_SCHEDULE_TYPES = ("once", "interval", "daily")
VALID_STATUSES = ("pending", "running", "success", "failed", "disabled")

# Sentinel used to distinguish "next_run not provided" (compute it) from
# "next_run explicitly set to None" (e.g. a completed one-time task, which
# must NOT be recomputed when reloaded from storage).
_UNSET = object()


@dataclass
class Task:
    """Represents a schedulable task.

    schedule_type:
        - "once":     schedule_value = ISO datetime string, e.g. "2026-08-13T10:00:00"
        - "interval": schedule_value = seconds between runs (int/float)
        - "daily":    schedule_value = "HH:MM" (24h) time of day to run

    task_type:
        - "function": func_name must be registered in the Executor's registry
        - "shell":    command is executed as a shell command
    """

    name: str
    task_type: str = "function"
    func_name: Optional[str] = None
    command: Optional[str] = None
    args: list = field(default_factory=list)
    kwargs: dict = field(default_factory=dict)

    schedule_type: str = "once"
    schedule_value: Any = None

    max_retries: int = 0
    retry_delay: float = 5.0

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    status: str = "pending"
    enabled: bool = True

    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    last_run: Optional[str] = None
    next_run: Any = _UNSET
    run_count: int = 0
    last_error: Optional[str] = None

    def __post_init__(self):
        if self.task_type not in VALID_TASK_TYPES:
            raise ValueError(f"Invalid task_type: {self.task_type}")
        if self.schedule_type not in VALID_SCHEDULE_TYPES:
            raise ValueError(f"Invalid schedule_type: {self.schedule_type}")
        if self.task_type == "function" and not self.func_name:
            raise ValueError("func_name is required when task_type='function'")
        if self.task_type == "shell" and not self.command:
            raise ValueError("command is required when task_type='shell'")
        if self.next_run is _UNSET:
            self.next_run = self.compute_initial_next_run()

    # ------------------------------------------------------------------ #
    # Scheduling logic
    # ------------------------------------------------------------------ #
    def compute_initial_next_run(self) -> str:
        now = datetime.now()
        if self.schedule_type == "once":
            dt = datetime.fromisoformat(self.schedule_value)
            return dt.isoformat()
        if self.schedule_type == "interval":
            return now.isoformat()  # run immediately, then every N seconds
        if self.schedule_type == "daily":
            hour, minute = map(int, str(self.schedule_value).split(":"))
            candidate = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if candidate <= now:
                candidate += timedelta(days=1)
            return candidate.isoformat()
        raise ValueError(f"Unknown schedule_type: {self.schedule_type}")

    def compute_next_run_after_execution(self) -> Optional[str]:
        """Called after a successful/failed run to determine the next run time."""
        now = datetime.now()
        if self.schedule_type == "once":
            return None  # one-time tasks don't repeat
        if self.schedule_type == "interval":
            return (now + timedelta(seconds=float(self.schedule_value))).isoformat()
        if self.schedule_type == "daily":
            hour, minute = map(int, str(self.schedule_value).split(":"))
            candidate = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if candidate <= now:
                candidate += timedelta(days=1)
            return candidate.isoformat()
        return None

    def is_due(self, now: Optional[datetime] = None) -> bool:
        if not self.enabled or self.next_run is None:
            return False
        now = now or datetime.now()
        return datetime.fromisoformat(self.next_run) <= now

    # ------------------------------------------------------------------ #
    # Serialization
    # ------------------------------------------------------------------ #
    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Task":
        data = dict(data)  # shallow copy so we don't mutate caller's dict
        return cls(**data)

    def __repr__(self) -> str:
        return (
            f"Task(id={self.id[:8]}, name={self.name!r}, status={self.status}, "
            f"schedule={self.schedule_type}:{self.schedule_value}, next_run={self.next_run})"
        )
