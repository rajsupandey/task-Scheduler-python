"""
Command-line interface for the task scheduler.

Usage examples:
    python main.py add --name "Say Hello" --type function --func say_hello --schedule interval --value 10
    python main.py add --name "Backup" --type shell --command "echo backing up" --schedule daily --value 09:30
    python main.py list
    python main.py remove <task_id>
    python main.py run              # starts the scheduler loop (blocking)
    python main.py run-once <task_id>
"""
import argparse
import json
import sys

from scheduler.core.scheduler import Scheduler
from scheduler.utils.validators import ValidationError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="task-scheduler", description="Python Task Scheduler CLI")
    sub = parser.add_subparsers(dest="action", required=True)

    add_p = sub.add_parser("add", help="Add a new task")
    add_p.add_argument("--name", required=True)
    add_p.add_argument("--type", choices=["function", "shell"], default="function", dest="task_type")
    add_p.add_argument("--func", dest="func_name", help="Registered function name (for type=function)")
    add_p.add_argument("--command", help="Shell command (for type=shell)")
    add_p.add_argument("--args", default="[]", help="JSON list of positional args")
    add_p.add_argument("--kwargs", default="{}", help="JSON object of keyword args")
    add_p.add_argument("--schedule", choices=["once", "interval", "daily"], required=True, dest="schedule_type")
    add_p.add_argument("--value", required=True, dest="schedule_value",
                        help="ISO datetime (once) / seconds (interval) / HH:MM (daily)")
    add_p.add_argument("--max-retries", type=int, default=0, dest="max_retries")
    add_p.add_argument("--retry-delay", type=float, default=5.0, dest="retry_delay")

    sub.add_parser("list", help="List all tasks")

    remove_p = sub.add_parser("remove", help="Remove a task")
    remove_p.add_argument("task_id")

    enable_p = sub.add_parser("enable", help="Enable a task")
    enable_p.add_argument("task_id")

    disable_p = sub.add_parser("disable", help="Disable a task")
    disable_p.add_argument("task_id")

    run_p = sub.add_parser("run", help="Start the scheduler loop (blocking)")
    run_p.add_argument("--poll-interval", type=float, default=1.0)

    run_once_p = sub.add_parser("run-once", help="Immediately execute one task by id")
    run_once_p.add_argument("task_id")

    return parser


def _print_task_table(tasks) -> None:
    if not tasks:
        print("No tasks found.")
        return
    header = f"{'ID':<10} {'NAME':<20} {'TYPE':<10} {'SCHEDULE':<20} {'STATUS':<10} {'NEXT RUN':<26} {'ENABLED'}"
    print(header)
    print("-" * len(header))
    for t in tasks:
        sched = f"{t.schedule_type}:{t.schedule_value}"
        print(f"{t.id[:8]:<10} {t.name[:20]:<20} {t.task_type:<10} {sched[:20]:<20} "
              f"{t.status:<10} {str(t.next_run)[:26]:<26} {t.enabled}")


def handle_command(scheduler: Scheduler, args: argparse.Namespace) -> int:
    if args.action == "add":
        try:
            task = scheduler.add_task(
                name=args.name,
                task_type=args.task_type,
                func_name=args.func_name,
                command=args.command,
                args=json.loads(args.args),
                kwargs=json.loads(args.kwargs),
                schedule_type=args.schedule_type,
                schedule_value=args.schedule_value,
                max_retries=args.max_retries,
                retry_delay=args.retry_delay,
            )
            print(f"Task created: {task.id}")
        except (ValidationError, ValueError, json.JSONDecodeError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1

    elif args.action == "list":
        _print_task_table(scheduler.list_tasks())

    elif args.action == "remove":
        ok = scheduler.remove_task(args.task_id)
        print("Removed." if ok else "Task not found.")
        if not ok:
            return 1

    elif args.action == "enable":
        ok = scheduler.enable_task(args.task_id)
        print("Enabled." if ok else "Task not found.")
        if not ok:
            return 1

    elif args.action == "disable":
        ok = scheduler.disable_task(args.task_id)
        print("Disabled." if ok else "Task not found.")
        if not ok:
            return 1

    elif args.action == "run":
        scheduler.poll_interval = args.poll_interval
        print("Scheduler running. Press Ctrl+C to stop.")
        try:
            scheduler.start(blocking=True)
        except KeyboardInterrupt:
            scheduler.stop()
            print("\nStopped.")

    elif args.action == "run-once":
        task = scheduler.get_task(args.task_id)
        if not task:
            print("Task not found.", file=sys.stderr)
            return 1
        scheduler.run_task_now(task)
        print("Executed.")

    return 0


def main(argv=None) -> int:
    from main import build_default_scheduler  # local import avoids circularity at module load

    parser = build_parser()
    args = parser.parse_args(argv)
    scheduler = build_default_scheduler()
    return handle_command(scheduler, args)


if __name__ == "__main__":
    sys.exit(main())
