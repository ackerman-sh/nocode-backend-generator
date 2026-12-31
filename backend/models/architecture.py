# models/architecture.py 

from sqlalchemy import Column, String, ForeignKey, DateTime, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .base import Base, generate_uuid

class Architecture(Base):
    __tablename__ = 'architectures'
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    
    # Added unique=True to strictly enforce the 1-to-1 relationship at the DB level
    project_id = Column(String(36), ForeignKey('projects.id', ondelete="CASCADE"), nullable=False, unique=True)
    
    nodes_data = Column(JSON, nullable=True)
    edges_data = Column(JSON, nullable=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    project = relationship("Project", back_populates="architecture")