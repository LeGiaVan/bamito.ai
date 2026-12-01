from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


class Venue(Base):
    __tablename__ = "venues"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    session_minutes: Mapped[int] = mapped_column(Integer, default=90)
    courts: Mapped[list["Court"]] = relationship(back_populates="venue")


class Court(Base):
    __tablename__ = "courts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    venue_id: Mapped[int] = mapped_column(ForeignKey("venues.id"))
    name: Mapped[str] = mapped_column(String(80))
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    sport: Mapped[str] = mapped_column(String(20))
    stream_path: Mapped[str] = mapped_column(String(80))
    active: Mapped[bool] = mapped_column(default=True)
    venue: Mapped[Venue] = relationship(back_populates="courts")
    sessions: Mapped[list["PlaySession"]] = relationship(back_populates="court")


class PlaySession(Base):
    __tablename__ = "play_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    court_id: Mapped[int] = mapped_column(ForeignKey("courts.id"), index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    ends_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    court: Mapped[Court] = relationship(back_populates="sessions")
