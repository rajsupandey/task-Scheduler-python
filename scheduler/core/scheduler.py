"""
Scheduler: orchestrates tasks, storage, and the executor. Runs a polling
loop that dispatches due tasks concurrently via a thread pool.
"""
import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import List, Optional

from scheduler.core.task import Task
from scheduler.core.executor import Executor
from scheduler.storage.base import BaseStorage
from scheduler.utils.validators import validate_task_data, ValidationError

logger = logging.getLogger("scheduler")


class Scheduler:
    def __init__(self, storage: BaseStorage, executor: Optional[Executor] = None,
                 poll_interval: float = 1.0, max_workers: int = 4):
        self.storage = storage
        self.executor = executor or Executor()
        self.poll_interval = poll_interval
        self._pool = ThreadPoolExecutor(max_workers=max_workers)
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None

    # ------------------------------------------------------------------ #
    # Task management
    # ------------------------------------------------------------------ #
    def add_task(self, **kwargs) -> Task:
        validate_task_data(kwargs)
        task = Task(**kwargs)
        self.storage.save_task(task)
        logger.info("Added task '%s' (%s)", task.name, task.id[:8])
        return task

    def remove_task(self, task_id: str) -> bool:
        removed = self.storage.delete_task(task_id)
        if removed:
            logger.info("Removed task %s", task_id[:8])
        return removed

    def list_tasks(self) -> List[Task]:
        return self.storage.get_all_tasks()

    def get_task(self, task_id: str) -> Optional[Task]:
        return self.storage.get_task(task_id)

    def enable_task(self, task_id: str) -> bool:
        task = self.storage.get_task(task_id)
        if not task:
            return False
        task.enabled = True
        self.storage.update_task(task)
        return True

    def disable_task(self, task_id: str) -> bool:
        task = self.storage.get_task(task_id)
        if not task:
            return False
        task.enabled = False
        self.storage.update_task(task)
        return True

    # ------------------------------------------------------------------ #
    # Execution
    # ------------------------------------------------------------------ #
    def run_task_now(self, task: Task) -> None:
        """Executes a single task and updates its state in storage."""
        task.status = "running"
        self.storage.update_task(task)
        logger.info("Running task '%s' (%s)", task.name, task.id[:8])

        result = self.executor.execute(task)

        task.last_run = datetime.now().isoformat()
        task.run_count += 1

        if result.success:
            task.status = "success"
            task.last_error = None
            logger.info("Task '%s' (%s) completed successfully.", task.name, task.id[:8])
        else:
            task.status = "failed"
            task.last_error = result.error
            logger.warning("Task '%s' (%s) failed: %s", task.name, task.id[:8], result.error)

        task.next_run = task.compute_next_run_after_execution()
        if task.next_run is None:
            task.enabled = False  # one-time tasks disable themselves after running

        self.storage.update_task(task)

    def poll_once(self) -> int:
        """Checks all tasks and dispatches the due ones. Returns count dispatched."""
        now = datetime.now()
        dispatched = 0
        for task in self.storage.get_all_tasks():
            if task.is_due(now):
                self._pool.submit(self.run_task_now, task)
                dispatched += 1
        return dispatched

    # ------------------------------------------------------------------ #
    # Loop control
    # ------------------------------------------------------------------ #
    def _loop(self) -> None:
        logger.info("Scheduler loop started (poll_interval=%.1fs).", self.poll_interval)
        while not self._stop_event.is_set():
            try:
                self.poll_once()
            except Exception as exc:
                logger.error("Error during poll cycle: %s", exc)
            self._stop_event.wait(self.poll_interval)
        logger.info("Scheduler loop stopped.")

    def start(self, blocking: bool = False) -> None:
        if self._thread and self._thread.is_alive():
            logger.warning("Scheduler is already running.")
            return
        self._stop_event.clear()
        if blocking:
            self._loop()
        else:
            self._thread = threading.Thread(target=self._loop, daemon=True)
            self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=self.poll_interval + 2)
        self._pool.shutdown(wait=True)
        logger.info("Scheduler shut down.")
