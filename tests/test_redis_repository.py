from unittest import TestCase
from uuid import uuid4

import redis

from task_manager.repositories.redis_repository import RedisRepository

class TestRedisRepository(TestCase):

    def setUp(self) -> None:
        self.client = redis.Redis(
            host="localhost",
            port=6379,
            db=0,
            decode_responses=True
        )

        self.repository = RedisRepository(self.client)
        self.user_id = uuid4().int
        self.key = f"user:{self.user_id}"

    def tearDown(self) -> None:
        try:
            self.client.delete(self.key)
        finally:
            self.client.close()

    def test_set_user(self) -> None:
        name = "Иван Иванов"
        self.repository.set_user(self.user_id, name)

        result = self.client.get(self.key)

        self.assertEqual(result, name)

    def test_get_user(self) -> None:
        name = "Иван Иванов"

        self.client.set(self.key, name)

        result = self.repository.get_user(self.user_id)

        self.assertEqual(result, name)

    def test_delete_user(self) -> None:
        name = "Иван Иванов"

        self.client.set(self.key, name)

        self.repository.delete_user(self.user_id)

        self.assertIsNone(self.client.get(self.key))

    def test_get_missing_user(self) -> None:
        result = self.repository.get_user(self.user_id)

        self.assertIsNone(result)

    def test_delete_missing_user(self) -> None:
        self.repository.delete_user(self.user_id)

        self.assertIsNone(self.client.get(self.key))