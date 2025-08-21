from datetime import datetime
from typing import Optional, List
from sqlmodel import SQLModel, Field, Relationship

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(index=True, unique=True)
    name: str
    avatar: Optional[str] = None
    plan: str = "free"
    password_hash: Optional[str] = None
    role: str = "member"  # admin/member
    must_change_password: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)
    email_verified_at: datetime | None = None
    phone: str | None = None
    phone_verified_at: datetime | None = None

    tasks_assigned: List["Task"] = Relationship(back_populates="assignee")
    comments: List["Comment"] = Relationship(back_populates="author")

class TaskWatcher(SQLModel, table=True):
    user_id: int = Field(primary_key=True)
    task_id: int = Field(primary_key=True)

class Task(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    description: Optional[str] = ""
    status: str = "open"
    priority: str = "normal"
    due_date: Optional[datetime] = None
    labels: Optional[str] = ""
    creator_id: int
    assignee_id: Optional[int] = Field(default=None, foreign_key="user.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    assignee: Optional["User"] = Relationship(back_populates="tasks_assigned")
    watchers: List["TaskWatcher"] = Relationship()

class Comment(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    task_id: int = Field(foreign_key="task.id")
    author_id: int = Field(foreign_key="user.id")
    content: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

    author: "User" = Relationship(back_populates="comments")

class Notification(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    task_id: Optional[int] = None
    type: str = "info"
    text: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    read: bool = False

class OTP(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    type: str = "phone"  # phone or email (unused for email now)
    code_hash: str
    expires_at: datetime
    created_at: datetime = Field(default_factory=datetime.utcnow)
    attempts: int = 0
