# models/default_module.py

from sqlalchemy import Column, String, Text, JSON, UniqueConstraint
from .base import Base, generate_uuid

class DefaultModule(Base):
    __tablename__ = 'default_modules'
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    framework_language = Column(String(50), nullable=False)
    framework_choice = Column(String(50), nullable=False)
    module_name = Column(String(100), nullable=False)
    category = Column(String(50), nullable=False)
    description = Column(Text, nullable=True)
    version = Column(String(20), default='1.0.0')
    stub_file_path = Column(String(500), nullable=False)
    default_config = Column(JSON, nullable=True)
    dependencies = Column(JSON, nullable=True)

    # Enforce unique module names per framework combination
    __table_args__ = (
        UniqueConstraint('framework_language', 'framework_choice', 'module_name', name='uix_framework_module'),
    )