from unittest import TestCase
from uuid import uuid4

from pymongo import MongoClient
from bson import ObjectId

from task_manager.repositories.mongo_repository import MongoTaskRepository


class TestMongoTaskRepository(TestCase):

    def setUp(self) -> None:
        self.client = MongoClient(
            "mongodb://localhost:27017",
            serverSelectionTimeoutMS=5000
        )

        self.database = self.client[f"test_{uuid4().hex}"]
        self.collection = self.database["tasks"]
        self.repository = MongoTaskRepository(self.database)

    def tearDown(self) -> None:
        try:
            self.client.drop_database(self.database.name)
        finally:
            self.client.close()

    def test_create_task(self) -> None:
        data = {
            "title": "Test task",
            "tags": ["python"],
            "custom_fields": {"priority": 5}
        }

        task_id = self.repository.create_task(data)

        result = self.collection.find_one({
            "_id": ObjectId(task_id)
        })

        self.assertEqual(
            result,
            {**data, "_id": ObjectId(task_id)}
        )

    def test_get_task_by_id(self) -> None:
        data = {"title": "Test task"}

        task_id = self.collection.insert_one(data).inserted_id

        result = self.repository.get_task_by_id(str(task_id))

        self.assertEqual(result, {**data, "_id": task_id})

    def test_get_missing_task(self) -> None:
        result = self.repository.get_task_by_id(str(ObjectId()))

        self.assertIsNone(result)

    def test_delete_task(self) -> None:
        task_id = self.collection.insert_one({
            "title": "Test task"
        }).inserted_id

        result = self.repository.delete_task(str(task_id))

        self.assertTrue(result)
        self.assertIsNone(
            self.collection.find_one({"_id": task_id})
        )

    def test_delete_missing_task(self) -> None:
        result = self.repository.delete_task(str(ObjectId()))

        self.assertFalse(result)

    def test_aggregate_by_tags(self) -> None:
        self.collection.insert_many([
            {"title": "Task 1", "tags": ["python", "banana"]},
            {"title": "Task 2", "tags": ["python"]},
            {"title": "Task 3", "tags": ["banana", "mongodb"]},
            {"title": "Task without tags"}
        ])

        result = self.repository.aggregate_by_tags()

        actual = {
            item["_id"]: item["count"]
            for item in result
        }

        expected = {
            "python": 2,
            "banana": 2,
            "mongodb": 1
        }

        self.assertEqual(actual, expected)

    def test_aggregate_empty_collection(self) -> None:
        self.assertEqual(self.repository.aggregate_by_tags(), [])