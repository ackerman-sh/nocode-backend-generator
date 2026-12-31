from sqlalchemy import Column, DateTime, Integer, JSON, String, Text
from sqlalchemy.sql import func

from .base import Base, generate_uuid


class GeminiUsageLog(Base):
    __tablename__ = 'gemini_usage_logs'

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), nullable=True)
    project_name = Column(String(255), nullable=True)
    operation = Column(String(50), nullable=False)
    model_name = Column(String(120), nullable=False)
    api_key_label = Column(String(120), nullable=False)
    api_key_index = Column(Integer, nullable=False, default=0)
    status = Column(String(50), nullable=False)
    prompt_tokens = Column(Integer, nullable=False, default=0)
    completion_tokens = Column(Integer, nullable=False, default=0)
    total_tokens = Column(Integer, nullable=False, default=0)
    request_chars = Column(Integer, nullable=False, default=0)
    response_chars = Column(Integer, nullable=False, default=0)
    error_message = Column(Text, nullable=True)
    usage_payload = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
