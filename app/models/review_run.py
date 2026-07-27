import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, Text, DateTime, ForeignKey, JSON, UniqueConstraint
from sqlalchemy.orm import relationship
from app.db.session import Base

class ReviewRun(Base):
    __tablename__ = "review_runs"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    review_id = Column(String, ForeignKey("reviews.id"), nullable=False)
    attempt_number = Column(Integer, nullable=False)
    status = Column(String(20), default="pending", nullable=False)
    prompt_version = Column(String(20), default="review-v1", nullable=False)
    model_name = Column(String(50), nullable=True)
    started_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    finished_at = Column(DateTime, nullable=True)
    latency_ms = Column(Integer, nullable=True)
    error_code = Column(String(50), nullable=True)
    error_message = Column(Text, nullable=True)
    parsed_analysis = Column(JSON, nullable=True)

    review = relationship("Review", back_populates="runs")

    __table_args__ = (
        UniqueConstraint('review_id', 'attempt_number', name='_review_attempt_uc'),
    )