from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime

from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True)
    password = Column(String)

    sessions = relationship("Session", back_populates="user")


class Session(Base):
    __tablename__ = "sessions"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"))

    start_time = Column(DateTime)
    end_time = Column(DateTime)

    is_active = Column(Boolean, default=True)

    user = relationship("User", back_populates="sessions")


class Queue(Base):
    __tablename__ = "queue"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer)

    joined_at = Column(DateTime, default=datetime.utcnow)

    status = Column(String, default="waiting")