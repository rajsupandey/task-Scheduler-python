# Python Task Scheduler

A lightweight, dependency-free task scheduler for Python. Supports **one-time**,
**interval**, and **daily** recurring tasks, running either registered Python
functions or shell commands, with retry logic, pluggable storage (JSON or
SQLite), and a simple CLI.

## Features

- ⏱ Three schedule types: `once`, `interval` (every N seconds), `daily` (HH:MM)
- 🐍 Run Python functions (via a name registry) or `shell` commands
- 🔁 Automatic retries with configurable delay per task
- 💾 Pluggable storage: JSON file or SQLite database
- 🧵 Concurrent execution via a thread pool
- 🖥 CLI to add / list / remove / enable / disable / run tasks
- 📜 File + console logging
- ✅ Unit tests (unittest, pytest-compatible)

## Project Structure

```
python-task-scheduler/
├── scheduler/
│   ├── core/          # Task, Scheduler, Executor
│   ├── storage/        # JSON & SQLite backends
│   ├── utils/           # logger, retry, validators
│   └── cli/              # argparse-based CLI
├── tests/                 # unit tests
├── config/                # config.json (+ generated tasks.json/db)
├── logs/                    # scheduler.log
├── main.py                   # entry point
└── requirements.txt
```

## Installation

```bash
cd python-task-scheduler
python -m venv venv
source venv/bin/activate    # Windows: venv\Scripts\activate
pip install -r requirements.txt   # only needed to run tests (pytest)
```

No external packages are required to actually run the scheduler — only the
standard library.

## Quick Start

### 1. Register your functions

Open `main.py` and add your own function to `DEFAULT_FUNCTIONS`, or register
one dynamically:

```python
from main import build_default_scheduler

scheduler = build_default_scheduler()
scheduler.executor.register("my_job", lambda: print("running my job"))
```

### 2. Add a task via the CLI

```bash
# Run say_hello every 30 seconds
python main.py add --name "Greeter" --type function --func say_hello \
    --schedule interval --value 30 --kwargs '{"name": "Claude"}'

# Run a shell command daily at 09:00
python main.py add --name "Daily Backup" --type shell \
    --command "echo backing up..." --schedule daily --value 09:00

# Run once at a specific time
python main.py add --name "One-off" --type function --func cleanup_temp_files \
    --schedule once --value 2026-08-13T10:00:00
```

### 3. List tasks

```bash
python main.py list
```

### 4. Start the scheduler loop

```bash
python main.py run
```

This blocks and polls for due tasks every `poll_interval` seconds (configurable
in `config/config.json`), dispatching them to a thread pool.

### 5. Run a task immediately (without waiting for its schedule)

```bash
python main.py run-once <task_id>
```

### 6. Enable / disable / remove tasks

```bash
python main.py disable <task_id>
python main.py enable <task_id>
python main.py remove <task_id>
```

## Using it as a library

```python
from main import build_default_scheduler

scheduler = build_default_scheduler()

task = scheduler.add_task(
    name="Send Report",
    task_type="function",
    func_name="say_hello",
    args=["Team"],
    schedule_type="interval",
    schedule_value=3600,   # every hour
    max_retries=3,
    retry_delay=10,
)

scheduler.start()   # non-blocking, runs in a background thread
...
scheduler.stop()
```

## Configuration

`config/config.json`:

```json
{
  "storage": {
    "backend": "json",        // "json" or "sqlite"
    "json_path": "config/tasks.json",
    "sqlite_path": "config/tasks.db"+
  },
  "scheduler": {
    "poll_interval": 1.0,
    "max_workers": 4
  },
  "logging": {
    "log_file": "logs/scheduler.log",
    "level": "INFO"
  }
}
```

Switch `storage.backend` to `"sqlite"` to persist tasks in a SQLite database
instead of JSON.

## Running Tests

```bash
pytest tests/ -v
# or
python -m unittest discover -s tests -v
```

## Retry Logic

Any task can specify `max_retries` and `retry_delay`. On failure, the
executor retries the function/command with a delay before giving up and
marking the task as `failed`.

## Extending

- **New storage backend**: implement `scheduler/storage/base.py`'s
  `BaseStorage` interface (Postgres, Redis, etc. all fit naturally).
- **New schedule type**: extend `Task.compute_initial_next_run` and
  `Task.compute_next_run_after_execution` in `scheduler/core/task.py`
  (e.g., cron expressions).

## License

MIT — use freely in your own projects.
