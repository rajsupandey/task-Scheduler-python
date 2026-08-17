import os
import sys
import shutil
import tempfile
import time
import unittest
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scheduler.core.scheduler import Scheduler
from scheduler.core.executor import Executor
from scheduler.storage.json_storage import JSONStorage
from scheduler.utils.validators import ValidationError

calls = []


def sample_func(x=1):
    calls.append(x)
    return x * 2


def failing_func():
    raise RuntimeError("boom")


class TestScheduler(unittest.TestCase):
    def setUp(self):
        calls.clear()
        self.tmpdir = tempfile.mkdtemp()
        storage = JSONStorage(os.path.join(self.tmpdir, "tasks.json"))
        executor = Executor()
        executor.register("sample_func", sample_func)
        executor.register("failing_func", failing_func)
        self.scheduler = Scheduler(storage=storage, executor=executor, poll_interval=0.2)

    def tearDown(self):
        self.scheduler.stop()
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_add_task_validates_input(self):
        with self.assertRaises(ValidationError):
            self.scheduler.add_task(name="", task_type="function", func_name="sample_func",
                                     schedule_type="interval", schedule_value=5)

    def test_add_and_list_tasks(self):
        self.scheduler.add_task(name="t1", task_type="function", func_name="sample_func",
                                 schedule_type="interval", schedule_value=5)
        tasks = self.scheduler.list_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0].name, "t1")

    def test_run_task_now_success(self):
        task = self.scheduler.add_task(
            name="t2", task_type="function", func_name="sample_func",
            args=[5], schedule_type="interval", schedule_value=100,
        )
        self.scheduler.run_task_now(task)
        updated = self.scheduler.get_task(task.id)
        self.assertEqual(updated.status, "success")
        self.assertEqual(updated.run_count, 1)
        self.assertIn(5, calls)

    def test_run_task_now_failure_marks_failed(self):
        task = self.scheduler.add_task(
            name="t3", task_type="function", func_name="failing_func",
            schedule_type="interval", schedule_value=100,
        )
        self.scheduler.run_task_now(task)
        updated = self.scheduler.get_task(task.id)
        self.assertEqual(updated.status, "failed")
        self.assertIsNotNone(updated.last_error)

    def test_once_task_disables_after_run(self):
        soon = datetime.now().isoformat()
        task = self.scheduler.add_task(
            name="t4", task_type="function", func_name="sample_func",
            schedule_type="once", schedule_value=soon,
        )
        self.scheduler.run_task_now(task)
        updated = self.scheduler.get_task(task.id)
        self.assertFalse(updated.enabled)
        self.assertIsNone(updated.next_run)

    def test_remove_task(self):
        task = self.scheduler.add_task(
            name="t5", task_type="function", func_name="sample_func",
            schedule_type="interval", schedule_value=100,
        )
        self.assertTrue(self.scheduler.remove_task(task.id))
        self.assertIsNone(self.scheduler.get_task(task.id))

    def test_poll_once_dispatches_due_tasks(self):
        self.scheduler.add_task(
            name="t6", task_type="function", func_name="sample_func",
            args=[7], schedule_type="interval", schedule_value=1000,
        )
        dispatched = self.scheduler.poll_once()
        self.assertEqual(dispatched, 1)
        time.sleep(0.3)  # allow thread pool to finish
        self.assertIn(7, calls)

    def test_disable_prevents_dispatch(self):
        task = self.scheduler.add_task(
            name="t7", task_type="function", func_name="sample_func",
            schedule_type="interval", schedule_value=1000,
        )
        self.scheduler.disable_task(task.id)
        dispatched = self.scheduler.poll_once()
        self.assertEqual(dispatched, 0)


if __name__ == "__main__":
    unittest.main()
