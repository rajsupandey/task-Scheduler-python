#!/usr/bin/env python3
"""
Entry point for the Python Task Scheduler.

Run `python main.py --help` to see available CLI commands, or import
`build_default_scheduler()` to embed the scheduler in your own app.
"""
import json
import logging
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scheduler.core.scheduler import Scheduler
from scheduler.core.executor import Executor
from scheduler.storage.json_storage import JSONStorage
from scheduler.storage.sqlite_storage import SQLiteStorage
from scheduler.utils.logger import setup_logger


CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config", "config.json")


def load_config(path: str = CONFIG_PATH) -> dict:
    default = {
        "storage": {"backend": "json", "json_path": "config/tasks.json", "sqlite_path": "config/tasks.db"},
        "scheduler": {"poll_interval": 1.0, "max_workers": 4},
        "logging": {"log_file": "logs/scheduler.log", "level": "INFO"},
    }
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            user_cfg = json.load(f)
        for section, values in user_cfg.items():
            default.setdefault(section, {}).update(values)
    return default


# --------------------------------------------------------------------- #
# Example registered functions. Register your own real functions here
# (or dynamically via `scheduler.executor.register(name, func)`).
# --------------------------------------------------------------------- #
def say_hello(name: str = "World") -> str:
    message = f"Hello, {name}!"
    print(message)
    return message


def cleanup_temp_files() -> str:
    print("Pretending to clean up temp files...")
    return "cleanup complete"


def flaky_task(fail_times: int = 0) -> str:
    """Demo task used to show off retry logic."""
    state_file = ".flaky_state"
    count = int(open(state_file).read()) if os.path.exists(state_file) else 0
    if count < fail_times:
        with open(state_file, "w") as f:
            f.write(str(count + 1))
        raise RuntimeError(f"Simulated failure #{count + 1}")
    if os.path.exists(state_file):
        os.remove(state_file)
    return "flaky_task succeeded"


DEFAULT_FUNCTIONS = {
    "say_hello": say_hello,
    "cleanup_temp_files": cleanup_temp_files,
    "flaky_task": flaky_task,
}


def build_default_scheduler(config_path: str = CONFIG_PATH) -> Scheduler:
    config = load_config(config_path)

    log_level = getattr(logging, config["logging"].get("level", "INFO").upper(), logging.INFO)
    setup_logger(name="scheduler", log_file=config["logging"]["log_file"], level=log_level)

    backend = config["storage"].get("backend", "json")
    if backend == "sqlite":
        storage = SQLiteStorage(config["storage"]["sqlite_path"])
    else:
        storage = JSONStorage(config["storage"]["json_path"])

    executor = Executor()
    for name, func in DEFAULT_FUNCTIONS.items():
        executor.register(name, func)

    scheduler = Scheduler(
        storage=storage,
        executor=executor,
        poll_interval=config["scheduler"].get("poll_interval", 1.0),
        max_workers=config["scheduler"].get("max_workers", 4),
    )
    return scheduler


def main() -> int:
    from scheduler.cli.commands import build_parser, handle_command

    parser = build_parser()
    args = parser.parse_args()
    scheduler = build_default_scheduler()
    return handle_command(scheduler, args)


if __name__ == "__main__":
    sys.exit(main())
