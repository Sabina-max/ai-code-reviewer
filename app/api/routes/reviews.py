from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.db.session import get_db
from app.models.review import Review
from app.models.review_run import ReviewRun
from app.schemas.review import (
    ReviewCreateRequest,
    ReviewResponse,
    ReviewListResponse,
    ReviewListItem,
)
from app.services.review_service import create_review, execute_review_run

router = APIRouter()


@router.post("/", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
async def create_new_review(
    req: ReviewCreateRequest,
    db: Session = Depends(get_db)
):
    review, run = await create_review(db, req)
    return review


@router.get("/", response_model=ReviewListResponse)
def get_reviews_list(
    limit: int = Query(10, ge=1, le=50),
    offset: int = Query(0, ge=0),
    status: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    query = db.query(Review)
    if status:
        query = query.filter(Review.status == status)
    
    total = query.count()
    reviews = query.order_by(Review.created_at.desc()).offset(offset).limit(limit).all()

    items = []
    for r in reviews:
        # Находим последнюю успешную оценку (если есть)
        latest_score = None
        for run in sorted(r.runs, key=lambda x: x.attempt_number, reverse=True):
            if run.parsed_analysis and "score" in run.parsed_analysis:
                latest_score = run.parsed_analysis["score"]
                break

        items.append(
            ReviewListItem(
                id=r.id,
                title=r.title,
                language=r.language,
                status=r.status,
                latest_score=latest_score,
                run_count=len(r.runs),
                created_at=r.created_at,
                updated_at=r.updated_at
            )
        )

    return ReviewListResponse(
        items=items,
        total=total,
        limit=limit,
        offset=offset
    )


@router.get("/{review_id}", response_model=ReviewResponse)
def get_review_by_id(
    review_id: str,
    db: Session = Depends(get_db)
):
    review = db.query(Review).filter(Review.id == review_id).first()
    if not review:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "review_not_found",
                "message": f"Review with id {review_id} not found."
            }
        )
    return review


@router.post("/{review_id}/rerun", response_model=ReviewResponse)
async def rerun_review(
    review_id: str,
    db: Session = Depends(get_db)
):
    review = db.query(Review).filter(Review.id == review_id).first()
    if not review:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "review_not_found",
                "message": f"Review with id {review_id} not found."
            }
        )
    
    if review.status == "running":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "review_already_running",
                "message": "Review is currently running. Please wait for completion.",
                "review_id": review.id
            }
        )

    next_attempt = len(review.runs) + 1
    await execute_review_run(db, review, attempt_number=next_attempt)
    db.refresh(review)
    return review