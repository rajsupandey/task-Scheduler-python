"""
Validation helpers for task data.
"""
import re
from datetime import datetime


class ValidationError(Exception):
    pass


DAILY_TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


def validate_task_data(data: dict) -> None:
    """Raises ValidationError if the task data dict is invalid."""
    if not data.get("name"):
        raise ValidationError("Task 'name' is required.")

    task_type = data.get("task_type", "function")
    if task_type not in ("function", "shell"):
        raise ValidationError(f"Invalid task_type: {task_type}")

    if task_type == "function" and not data.get("func_name"):
        raise ValidationError("'func_name' is required for task_type='function'.")
    if task_type == "shell" and not data.get("command"):
        raise ValidationError("'command' is required for task_type='shell'.")

    schedule_type = data.get("schedule_type", "once")
    schedule_value = data.get("schedule_value")

    if schedule_type == "once":
        try:
            datetime.fromisoformat(str(schedule_value))
        except (ValueError, TypeError):
            raise ValidationError(
                "For schedule_type='once', schedule_value must be a valid ISO datetime "
                "string, e.g. '2026-08-13T10:00:00'."
            )
    elif schedule_type == "interval":
        try:
            seconds = float(schedule_value)
            if seconds <= 0:
                raise ValueError
        except (ValueError, TypeError):
            raise ValidationError(
                "For schedule_type='interval', schedule_value must be a positive number of seconds."
            )
    elif schedule_type == "daily":
        if not DAILY_TIME_RE.match(str(schedule_value)):
            raise ValidationError(
                "For schedule_type='daily', schedule_value must be in 'HH:MM' 24-hour format."
            )
    else:
        raise ValidationError(f"Invalid schedule_type: {schedule_type}")

    max_retries = data.get("max_retries", 0)
    if not isinstance(max_retries, int) or max_retries < 0:
        raise ValidationError("'max_retries' must be a non-negative integer.")

    retry_delay = data.get("retry_delay", 5.0)
    if not isinstance(retry_delay, (int, float)) or retry_delay < 0:
        raise ValidationError("'retry_delay' must be a non-negative number.")
