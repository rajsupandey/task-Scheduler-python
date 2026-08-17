import os
import sys
import unittest
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scheduler.core.task import Task


class TestTask(unittest.TestCase):
    def test_once_task_next_run(self):
        future = (datetime.now() + timedelta(hours=1)).isoformat()
        task = Task(name="t1", task_type="function", func_name="f",
                    schedule_type="once", schedule_value=future)
        self.assertEqual(task.next_run, datetime.fromisoformat(future).isoformat())
        self.assertFalse(task.is_due())

    def test_interval_task_due_immediately(self):
        task = Task(name="t2", task_type="function", func_name="f",
                    schedule_type="interval", schedule_value=60)
        self.assertTrue(task.is_due())

    def test_daily_task_schedules_correctly(self):
        task = Task(name="t3", task_type="function", func_name="f",
                    schedule_type="daily", schedule_value="00:00")
        next_run = datetime.fromisoformat(task.next_run)
        self.assertEqual(next_run.hour, 0)
        self.assertEqual(next_run.minute, 0)

    def test_invalid_task_type_raises(self):
        with self.assertRaises(ValueError):
            Task(name="bad", task_type="invalid", schedule_type="once",
                 schedule_value=datetime.now().isoformat())

    def test_function_task_requires_func_name(self):
        with self.assertRaises(ValueError):
            Task(name="bad", task_type="function", schedule_type="once",
                 schedule_value=datetime.now().isoformat())

    def test_shell_task_requires_command(self):
        with self.assertRaises(ValueError):
            Task(name="bad", task_type="shell", schedule_type="once",
                 schedule_value=datetime.now().isoformat())

    def test_serialization_round_trip(self):
        task = Task(name="t4", task_type="shell", command="echo hi",
                    schedule_type="interval", schedule_value=30)
        data = task.to_dict()
        restored = Task.from_dict(data)
        self.assertEqual(task.id, restored.id)
        self.assertEqual(task.command, restored.command)

    def test_compute_next_run_after_execution_once(self):
        future = (datetime.now() + timedelta(minutes=5)).isoformat()
        task = Task(name="t5", task_type="function", func_name="f",
                    schedule_type="once", schedule_value=future)
        self.assertIsNone(task.compute_next_run_after_execution())

    def test_compute_next_run_after_execution_interval(self):
        task = Task(name="t6", task_type="function", func_name="f",
                    schedule_type="interval", schedule_value=10)
        next_run = task.compute_next_run_after_execution()
        self.assertIsNotNone(next_run)
        self.assertGreater(datetime.fromisoformat(next_run), datetime.now())


if __name__ == "__main__":
    unittest.main()
