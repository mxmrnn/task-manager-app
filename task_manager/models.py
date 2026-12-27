from __future__ import annotations

from datetime import date, datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    Column as SAColumn,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    String,
    Table,
    Text,
    Uuid,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


task_watchers = Table(
    "task_watchers",
    Base.metadata,
    SAColumn("task_id", Uuid(as_uuid=True), ForeignKey("task.id"), primary_key=True),
    SAColumn("user_id", Uuid(as_uuid=True), ForeignKey("user.id"), primary_key=True),
)

task_executors = Table(
    "task_executors",
    Base.metadata,
    SAColumn("task_id", Uuid(as_uuid=True), ForeignKey("task.id"), primary_key=True),
    SAColumn("user_id", Uuid(as_uuid=True), ForeignKey("user.id"), primary_key=True),
)


class User(Base):
    __tablename__ = "user"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)

    authored_tasks: Mapped[list[Task]] = relationship(
        back_populates="author", foreign_keys="Task.author_id"
    )
    assigned_tasks: Mapped[list[Task]] = relationship(
        back_populates="assignee", foreign_keys="Task.assignee_id"
    )
    watched_tasks: Mapped[list[Task]] = relationship(
        secondary=task_watchers, back_populates="watchers"
    )
    executed_tasks: Mapped[list[Task]] = relationship(
        secondary=task_executors, back_populates="executors"
    )


class Board(Base):
    __tablename__ = "board"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)

    columns: Mapped[list[Column]] = relationship(back_populates="board")
    tasks: Mapped[list[Task]] = relationship(back_populates="board")


class Column(Base):
    __tablename__ = "column"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    board_id: Mapped[UUID] = mapped_column(ForeignKey("board.id"), nullable=False)

    board: Mapped[Board] = relationship(back_populates="columns")
    tasks: Mapped[list[Task]] = relationship(back_populates="column")


class Sprint(Base):
    __tablename__ = "sprint"
    __table_args__ = (
        CheckConstraint("start_date <= end_date", name="ck_sprint_dates"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    tasks: Mapped[list[Task]] = relationship(back_populates="sprint")


class Group(Base):
    __tablename__ = "group"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)

    tasks: Mapped[list[Task]] = relationship(back_populates="group")


class Task(Base):
    __tablename__ = "task"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        Enum("todo", "in_progress", "done", name="task_status", create_constraint=True),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.utcnow, index=True
    )

    author_id: Mapped[UUID] = mapped_column(ForeignKey("user.id"), nullable=False)
    assignee_id: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"), nullable=True)
    column_id: Mapped[UUID | None] = mapped_column(ForeignKey("column.id"), nullable=True)
    sprint_id: Mapped[UUID | None] = mapped_column(ForeignKey("sprint.id"), nullable=True)
    board_id: Mapped[UUID | None] = mapped_column(ForeignKey("board.id"), nullable=True)
    group_id: Mapped[UUID | None] = mapped_column(ForeignKey("group.id"), nullable=True)

    author: Mapped[User] = relationship(back_populates="authored_tasks", foreign_keys=[author_id])
    assignee: Mapped[User | None] = relationship(
        back_populates="assigned_tasks", foreign_keys=[assignee_id]
    )
    column: Mapped[Column | None] = relationship(back_populates="tasks")
    sprint: Mapped[Sprint | None] = relationship(back_populates="tasks")
    board: Mapped[Board | None] = relationship(back_populates="tasks")
    group: Mapped[Group | None] = relationship(back_populates="tasks")

    watchers: Mapped[list[User]] = relationship(
        secondary=task_watchers, back_populates="watched_tasks"
    )
    executors: Mapped[list[User]] = relationship(
        secondary=task_executors, back_populates="executed_tasks"
    )
