from datetime import datetime
from typing import List, Optional, Literal
from pydantic import BaseModel, Field, field_validator, ConfigDict


# --- Схемы для ответа LLM ---

class IssueSchema(BaseModel):
    title: str = Field(..., max_length=200)
    severity: Literal["info", "low", "medium", "high", "critical"]
    category: Literal["bug", "security", "performance", "maintainability", "style", "testing"]
    line_start: Optional[int] = None
    line_end: Optional[int] = None
    explanation: str = Field(..., max_length=1000)
    recommendation: str = Field(..., max_length=1000)


class LLMReviewAnalysis(BaseModel):
    summary: str = Field(..., min_length=1, max_length=1200)
    overall_risk: Literal["low", "medium", "high"]
    score: int = Field(..., ge=0, le=100)
    issues: List[IssueSchema] = Field(default_factory=list, max_length=20)
    strengths: List[str] = Field(default_factory=list, max_length=10)
    tests_to_add: List[str] = Field(default_factory=list, max_length=10)
    assumptions: List[str] = Field(default_factory=list, max_length=10)


# --- Схемы для API запросов и ответов ---

class ReviewCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=120)
    language: str = Field(..., min_length=2, max_length=30)
    code: str = Field(..., max_length=20000)
    context: Optional[str] = Field(None, max_length=2000)

    @field_validator("code")
    @classmethod
    def validate_code(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Code must not be empty after stripping whitespace")
        if len(stripped.splitlines()) > 800:
            raise ValueError("Code must not exceed 800 lines")
        return v


class ReviewRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    attempt_number: int
    status: str
    prompt_version: Optional[str] = "review-v1"
    model_name: Optional[str] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    latency_ms: Optional[int] = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    parsed_analysis: Optional[LLMReviewAnalysis] = None


class ReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    language: str
    code: str
    context: Optional[str] = None
    status: str
    created_at: datetime
    updated_at: datetime
    runs: List[ReviewRunResponse] = []


class ReviewListItem(BaseModel):
    id: str
    title: str
    language: str
    status: str
    latest_score: Optional[int] = None
    run_count: int
    created_at: datetime
    updated_at: datetime


class ReviewListResponse(BaseModel):
    items: List[ReviewListItem]
    total: int
    limit: int
    offset: int