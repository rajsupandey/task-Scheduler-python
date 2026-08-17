import os
import sys
import shutil
import tempfile
import unittest
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scheduler.core.task import Task
from scheduler.storage.json_storage import JSONStorage
from scheduler.storage.sqlite_storage import SQLiteStorage


def make_task(name="test-task"):
    future = (datetime.now() + timedelta(hours=1)).isoformat()
    return Task(name=name, task_type="function", func_name="f",
                schedule_type="once", schedule_value=future)


class BaseStorageTestMixin:
    storage = None  # set in subclasses

    def test_save_and_get_task(self):
        task = make_task()
        self.storage.save_task(task)
        fetched = self.storage.get_task(task.id)
        self.assertIsNotNone(fetched)
        self.assertEqual(fetched.id, task.id)
        self.assertEqual(fetched.name, task.name)

    def test_get_all_tasks(self):
        t1, t2 = make_task("a"), make_task("b")
        self.storage.save_task(t1)
        self.storage.save_task(t2)
        all_tasks = self.storage.get_all_tasks()
        ids = {t.id for t in all_tasks}
        self.assertIn(t1.id, ids)
        self.assertIn(t2.id, ids)

    def test_update_task(self):
        task = make_task()
        self.storage.save_task(task)
        task.status = "success"
        self.storage.update_task(task)
        fetched = self.storage.get_task(task.id)
        self.assertEqual(fetched.status, "success")

    def test_delete_task(self):
        task = make_task()
        self.storage.save_task(task)
        self.assertTrue(self.storage.delete_task(task.id))
        self.assertIsNone(self.storage.get_task(task.id))
        self.assertFalse(self.storage.delete_task(task.id))

    def test_get_nonexistent_task(self):
        self.assertIsNone(self.storage.get_task("does-not-exist"))


class TestJSONStorage(BaseStorageTestMixin, unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.storage = JSONStorage(os.path.join(self.tmpdir, "tasks.json"))

    def tearDown(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)


class TestSQLiteStorage(BaseStorageTestMixin, unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.storage = SQLiteStorage(os.path.join(self.tmpdir, "tasks.db"))

    def tearDown(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
