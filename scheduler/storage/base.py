"""
Abstract base class for storage backends.
"""
from abc import ABC, abstractmethod
from typing import List, Optional

from scheduler.core.task import Task


class BaseStorage(ABC):
    """All storage backends must implement this interface."""

    @abstractmethod
    def save_task(self, task: Task) -> None:
        """Persist a new task."""
        raise NotImplementedError

    @abstractmethod
    def get_task(self, task_id: str) -> Optional[Task]:
        """Retrieve a single task by id."""
        raise NotImplementedError

    @abstractmethod
    def get_all_tasks(self) -> List[Task]:
        """Retrieve all tasks."""
        raise NotImplementedError

    @abstractmethod
    def update_task(self, task: Task) -> None:
        """Persist changes to an existing task."""
        raise NotImplementedError

    @abstractmethod
    def delete_task(self, task_id: str) -> bool:
        """Delete a task by id. Returns True if a task was deleted."""
        raise NotImplementedError
