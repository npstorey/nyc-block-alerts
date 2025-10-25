"""User model."""
from sqlalchemy import Column, Integer, String, Boolean, TIMESTAMP, Numeric
from sqlalchemy.sql import func
from backend.db.database import Base


class User(Base):
    """User subscription model."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    phone = Column(String(20))
    address = Column(String(500), nullable=False)
    normalized_address = Column(String(500))
    latitude = Column(Numeric(10, 8))
    longitude = Column(Numeric(11, 8))
    block_id = Column(String(100), index=True)
    bbl = Column(String(20))
    verified = Column(Boolean, default=False, index=True)
    verification_token = Column(String(255), index=True)
    manage_token = Column(String(255), unique=True, index=True)
    active = Column(Boolean, default=True, index=True)
    created_at = Column(TIMESTAMP, server_default=func.now())
    last_notified_at = Column(TIMESTAMP)
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<User(id={self.id}, email={self.email}, block_id={self.block_id})>"
