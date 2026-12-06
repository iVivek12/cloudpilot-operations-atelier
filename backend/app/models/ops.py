from datetime import datetime, timezone
from sqlalchemy import DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.db import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Incident(Base):
    __tablename__ = "ops_incidents"
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    severity: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20), default="Open")
    assignee: Mapped[str | None] = mapped_column(String(80), nullable=True)
    service: Mapped[str] = mapped_column(String(80))
    summary: Mapped[str] = mapped_column(Text)


class Release(Base):
    __tablename__ = "ops_releases"
    seq: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    service: Mapped[str] = mapped_column(String(80))
    version: Mapped[str] = mapped_column(String(40))
    environment: Mapped[str] = mapped_column(String(20))
    released_by: Mapped[str] = mapped_column(String(160))
    time: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, index=True)
    status: Mapped[str] = mapped_column(String(20), default="Queued")


class TerraformPlan(Base):
    __tablename__ = "ops_terraform_plans"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    workspace: Mapped[str] = mapped_column(String(60))
    add: Mapped[int] = mapped_column(Integer)
    change: Mapped[int] = mapped_column(Integer)
    destroy: Mapped[int] = mapped_column(Integer)
    cost_delta_usd: Mapped[float] = mapped_column(Float)
    decision: Mapped[str] = mapped_column(String(20), default="Pending")
    decided_by: Mapped[str | None] = mapped_column(String(160), nullable=True)
    output: Mapped[str] = mapped_column(Text)  # newline-joined preview lines


class ActivityEvent(Base):
    __tablename__ = "ops_activity"
    seq: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event: Mapped[str] = mapped_column(String(240))
    actor: Mapped[str] = mapped_column(String(160))
    system: Mapped[str] = mapped_column(String(120))
    outcome: Mapped[str] = mapped_column(String(20), default="Healthy")
    time: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, index=True)
