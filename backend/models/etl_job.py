"""ETL job tracking model."""
from sqlalchemy import Column, Integer, String, Text, TIMESTAMP
from sqlalchemy.sql import func
from backend.db.database import Base


class ETLJob(Base):
    """ETL job tracking model."""

    __tablename__ = "etl_jobs"

    id = Column(Integer, primary_key=True, index=True)
    job_type = Column(String(50), nullable=False, index=True)
    started_at = Column(TIMESTAMP, server_default=func.now())
    completed_at = Column(TIMESTAMP)
    status = Column(String(20), index=True)  # 'running', 'completed', 'failed'
    records_processed = Column(Integer, default=0)
    records_inserted = Column(Integer, default=0)
    records_updated = Column(Integer, default=0)
    error_message = Column(Text)

    def __repr__(self):
        return f"<ETLJob(id={self.id}, job_type={self.job_type}, status={self.status})>"
