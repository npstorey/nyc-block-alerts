"""Notification sent model."""
from sqlalchemy import Column, Integer, String, TIMESTAMP, ForeignKey, UniqueConstraint
from sqlalchemy.sql import func
from backend.db.database import Base


class NotificationSent(Base):
    """Notification sent log model."""

    __tablename__ = "notifications_sent"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    activity_id = Column(Integer, ForeignKey("block_activities.id", ondelete="CASCADE"), nullable=False, index=True)
    sent_at = Column(TIMESTAMP, server_default=func.now(), index=True)
    notification_type = Column(String(20))

    __table_args__ = (
        UniqueConstraint('user_id', 'activity_id', 'notification_type', name='unique_notification'),
    )

    def __repr__(self):
        return f"<NotificationSent(id={self.id}, user_id={self.user_id}, activity_id={self.activity_id})>"
