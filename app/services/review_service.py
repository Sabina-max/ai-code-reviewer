import json
import time
from datetime import datetime, timezone
from typing import Dict, Any, Tuple, Optional
from sqlalchemy.orm import Session
from pydantic import ValidationError

from app.models.review import Review
from app.models.review_run import ReviewRun
from app.schemas.review import ReviewCreateRequest, LLMReviewAnalysis
from app.clients.llm_client import get_llm_client


def validate_line_numbers(analysis: LLMReviewAnalysis, total_lines: int) -> Optional[str]:
    """Проверяет, чтобы line_start и line_end не выходили за границы кода."""
    for issue in analysis.issues:
        if issue.line_start is not None:
            if issue.line_start < 1 or issue.line_start > total_lines:
                return f"line_start {issue.line_start} out of bounds (1-{total_lines})"
        if issue.line_end is not None:
            if issue.line_end < 1 or issue.line_end > total_lines:
                return f"line_end {issue.line_end} out of bounds (1-{total_lines})"
        if issue.line_start is not None and issue.line_end is not None:
            if issue.line_start > issue.line_end:
                return f"line_start ({issue.line_start}) > line_end ({issue.line_end})"
    return None


async def execute_review_run(db: Session, review: Review, attempt_number: int) -> ReviewRun:
    """Выполняет попытку ревью с валидацией и сохранением в БД."""
    review_run = ReviewRun(
        review_id=review.id,
        attempt_number=attempt_number,
        status="running",
        started_at=datetime.now(timezone.utc)
    )
    db.add(review_run)
    review.status = "running"
    db.commit()
    db.refresh(review_run)

    start_time = time.time()
    llm_client = get_llm_client()

    try:
        raw_response = await llm_client.analyze_code(
            code=review.code,
            language=review.language,
            context=review.context
        )
        latency = int((time.time() - start_time) * 1000)

        # 1. Пытаемся распарсить JSON
        try:
            if isinstance(raw_response, str):
                data = json.loads(raw_response)
            else:
                data = raw_response
        except Exception as exc:
            review_run.status = "failed"
            review_run.error_code = "model_invalid_json"
            review_run.error_message = f"Invalid JSON output: {str(exc)}"
            review.status = "failed"
            review_run.finished_at = datetime.now(timezone.utc)
            review_run.latency_ms = latency
            db.commit()
            return review_run

        # 2. Валидируем через Pydantic-схему
        try:
            parsed_analysis = LLMReviewAnalysis(**data)
        except ValidationError as exc:
            review_run.status = "failed"
            review_run.error_code = "model_schema_invalid"
            review_run.error_message = f"Schema validation failed: {str(exc)}"
            review.status = "failed"
            review_run.finished_at = datetime.now(timezone.utc)
            review_run.latency_ms = latency
            db.commit()
            return review_run

        # 3. Проверяем номера строк
        total_lines = len(review.code.splitlines())
        line_error = validate_line_numbers(parsed_analysis, total_lines)
        if line_error:
            review_run.status = "failed"
            review_run.error_code = "model_schema_invalid"
            review_run.error_message = f"Line number validation failed: {line_error}"
            review.status = "failed"
            review_run.finished_at = datetime.now(timezone.utc)
            review_run.latency_ms = latency
            db.commit()
            return review_run

        # Успех
        review_run.status = "completed"
        review_run.parsed_analysis = parsed_analysis.model_dump()
        review.status = "completed"
        review_run.finished_at = datetime.now(timezone.utc)
        review_run.latency_ms = latency
        db.commit()
        db.refresh(review_run)
        return review_run

    except Exception as exc:
        latency = int((time.time() - start_time) * 1000)
        review_run.status = "failed"
        review_run.error_code = "llm_unavailable"
        review_run.error_message = str(exc)
        review.status = "failed"
        review_run.finished_at = datetime.now(timezone.utc)
        review_run.latency_ms = latency
        db.commit()
        return review_run


async def create_review(db: Session, req: ReviewCreateRequest) -> Tuple[Review, ReviewRun]:
    review = Review(
        title=req.title,
        language=req.language,
        code=req.code,
        context=req.context,
        status="pending"
    )
    db.add(review)
    db.commit()
    db.refresh(review)

    run = await execute_review_run(db, review, attempt_number=1)
    
    # 💡 Явно обновляем ORM-объект и подгружаем runs, чтобы FastAPI смог его сериализовать
    db.refresh(review)
    _ = review.runs  # Подгружаем связные данные в память
    
    return review, run