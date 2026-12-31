# models/custom_module.py

from sqlalchemy import Column, String, Text, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .base import Base, generate_uuid

class CustomModule(Base):
    __tablename__ = 'custom_modules'
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey('users.id', ondelete="CASCADE"), nullable=False)
    
    framework_language = Column(String(50), nullable=False)
    framework_choice = Column(String(50), nullable=False)
    module_name = Column(String(100), nullable=False)
    
    # Instead of a file path, we store the actual code as text
    stub_content = Column(Text, nullable=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    owner = relationship("User") # Assuming you don't need a back_populates in User for now to keep it simple
