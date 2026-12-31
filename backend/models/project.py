# models/project.py

from sqlalchemy import Column, String, Text, ForeignKey, DateTime, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .base import Base, generate_uuid

class Project(Base):
    __tablename__ = 'projects'
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey('users.id', ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    framework_language = Column(String(50), nullable=False)
    framework_choice = Column(String(50), nullable=False)
    code_base_dir = Column(String(500), nullable=True)
    # conf_file_path removed - stored in code_base_dir/.config/
    status = Column(String(50), default='active') 
    environment_vars = Column(JSON, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_modified_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    owner = relationship("User", back_populates="projects")
    architecture = relationship("Architecture", back_populates="project", uselist=False, cascade="all, delete-orphan")
    logs = relationship("GenerationLog", back_populates="project", cascade="all, delete-orphan")