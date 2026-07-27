from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import text
import os

from app.db.session import get_db

router = APIRouter()

@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        db_status = "ok"
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "database_unavailable", "message": "Database is not reachable."}
        )

    api_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
    llm_configured = bool(api_key)

    return {
        "status": "ok",
        "database": db_status,
        "llm_configured": llm_configured
    }