from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, event, inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from task_manager.models import Board, Column, Group, Sprint, Task, User, task_watchers

ROOT = Path(__file__).resolve().parents[1]


class SchemaTest(TestCase):
    def test_migration_and_relationships(self):
        with TemporaryDirectory() as directory:
            url = f"sqlite:///{Path(directory, 'test.db').as_posix()}"
            config = Config(str(ROOT / "alembic.ini"))
            with patch.dict("os.environ", {"DATABASE_URL": url}):
                command.upgrade(config, "head")
                command.check(config)

                engine = create_engine(url)

                @event.listens_for(engine, "connect")
                def enable_foreign_keys(connection, _):
                    connection.execute("PRAGMA foreign_keys=ON")

                try:
                    inspector = inspect(engine)
                    self.assertTrue(
                        {"user", "task", "board", "column", "sprint", "group", "task_watchers", "task_executors"}
                        <= set(inspector.get_table_names())
                    )
                    self.assertIn("ix_task_created_at", {i["name"] for i in inspector.get_indexes("task")})

                    with Session(engine) as session:
                        author = User(full_name="Alice", email="alice@example.org")
                        executor = User(full_name="Bob", email="bob@example.org")
                        board = Board(name="Development")
                        column = Column(name="Backlog", board=board)
                        sprint = Sprint(name="Sprint 1", start_date=date(2026, 12, 27), end_date=date(2027, 1, 10))
                        group = Group(name="Backend")
                        task = Task(
                            title="Create models", status="todo", author=author, assignee=executor,
                            column=column, board=board, sprint=sprint, group=group,
                            watchers=[author], executors=[executor],
                        )
                        session.add(task)
                        session.commit()
                        persisted = session.scalar(select(Task).where(Task.id == task.id))
                        self.assertEqual(persisted.author, author)
                        self.assertEqual(persisted.assignee, executor)
                        self.assertIn(persisted, board.tasks)
                        self.assertIn(persisted, column.tasks)
                        self.assertIn(persisted, sprint.tasks)
                        self.assertIn(persisted, group.tasks)
                        self.assertIn(persisted, author.watched_tasks)
                        self.assertIn(persisted, executor.executed_tasks)
                        self.assertIsNotNone(persisted.created_at)

                        session.add(User(full_name="Duplicate", email=author.email))
                        with self.assertRaises(IntegrityError):
                            session.commit()
                        session.rollback()

                        session.add(Sprint(name="Bad dates", start_date=date(2027, 1, 10), end_date=date(2026, 12, 27)))
                        with self.assertRaises(IntegrityError):
                            session.commit()
                        session.rollback()

                        session.add(Task(title="Invalid status", status="unknown", author=author))
                        with self.assertRaises(IntegrityError):
                            session.commit()
                        session.rollback()

                        session.add(Task(title="Invalid author", status="todo", author_id=uuid4()))
                        with self.assertRaises(IntegrityError):
                            session.commit()
                        session.rollback()

                        with self.assertRaises(IntegrityError):
                            session.execute(task_watchers.insert().values(task_id=task.id, user_id=author.id))
                        session.rollback()
                finally:
                    engine.dispose()

                command.downgrade(config, "base")
                engine = create_engine(url)
                try:
                    self.assertNotIn("task", inspect(engine).get_table_names())
                finally:
                    engine.dispose()
