"""Block activity model."""
from sqlalchemy import Column, Integer, String, Text, TIMESTAMP, JSON
from sqlalchemy.sql import func
from geoalchemy2 import Geometry
from backend.db.database import Base


class BlockActivity(Base):
    """Block activity (permit/event) model."""

    __tablename__ = "block_activities"

    id = Column(Integer, primary_key=True, index=True)
    source = Column(String(50), nullable=False, index=True)
    external_id = Column(String(200), index=True)
    activity_type = Column(String(200))
    title = Column(String(500))
    description = Column(Text)
    location_address = Column(String(500))
    location_details = Column(Text)
    location_block_id = Column(String(100), index=True)
    location_geometry = Column(Geometry(geometry_type='POINT', srid=4326))
    location_geometry_nyc = Column(Geometry(geometry_type='POINT', srid=2263))
    start_date = Column(TIMESTAMP, index=True)
    end_date = Column(TIMESTAMP, index=True)
    details = Column(JSON)
    created_at = Column(TIMESTAMP, server_default=func.now(), index=True)
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<BlockActivity(id={self.id}, source={self.source}, type={self.activity_type})>"
