"""
Executor: runs a Task, whether it's a registered Python function or a
shell command, and reports the outcome.
"""
import logging
import subprocess
from typing import Callable, Dict, Any, Optional

from scheduler.core.task import Task
from scheduler.utils.retry import run_with_retry

logger = logging.getLogger("scheduler")


class ExecutionResult:
    def __init__(self, success: bool, output: Any = None, error: Optional[str] = None):
        self.success = success
        self.output = output
        self.error = error

    def __repr__(self):
        return f"ExecutionResult(success={self.success}, output={self.output!r}, error={self.error!r})"


class Executor:
    """Executes tasks. Maintains a registry of callable functions that
    tasks with task_type='function' can reference by name.
    """

    def __init__(self):
        self._registry: Dict[str, Callable] = {}

    def register(self, name: str, func: Callable) -> None:
        """Register a Python callable under a given name so tasks can invoke it."""
        self._registry[name] = func
        logger.debug("Registered function '%s'", name)

    def unregister(self, name: str) -> None:
        self._registry.pop(name, None)

    def is_registered(self, name: str) -> bool:
        return name in self._registry

    def execute(self, task: Task) -> ExecutionResult:
        """Executes a task (with retry support) and returns an ExecutionResult."""
        try:
            if task.task_type == "function":
                result = self._execute_function(task)
            elif task.task_type == "shell":
                result = self._execute_shell(task)
            else:
                raise ValueError(f"Unknown task_type: {task.task_type}")
            return ExecutionResult(success=True, output=result)
        except Exception as exc:
            logger.error("Task '%s' (%s) failed: %s", task.name, task.id[:8], exc)
            return ExecutionResult(success=False, error=str(exc))

    def _execute_function(self, task: Task):
        if not self.is_registered(task.func_name):
            raise KeyError(
                f"Function '{task.func_name}' is not registered with the Executor."
            )
        func = self._registry[task.func_name]

        def call():
            return func(*task.args, **task.kwargs)

        return run_with_retry(
            call, max_retries=task.max_retries, delay=task.retry_delay
        )

    def _execute_shell(self, task: Task):
        def call():
            proc = subprocess.run(
                task.command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=300,
            )
            if proc.returncode != 0:
                raise RuntimeError(
                    f"Command exited with code {proc.returncode}: {proc.stderr.strip()}"
                )
            return proc.stdout.strip()

        return run_with_retry(
            call, max_retries=task.max_retries, delay=task.retry_delay
        )
