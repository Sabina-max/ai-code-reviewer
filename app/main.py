from fastapi import FastAPI
from app.db.session import engine, Base
from app.api.routes.health import router as health_router
from app.api.routes.reviews import router as review_router
import app.models

# Создаем таблицы в БД при старте
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AI Code Reviewer API",
    description="Backend-first сервис ревью кода с DeepSeek API",
    version="0.1.0",
)

# Подключаем роутер здоровья и роутер ревью с префиксом
app.include_router(health_router)
app.include_router(review_router, prefix="/api/v1/reviews", tags=["reviews"])


@app.get("/")
def root():
    return {"message": "AI Code Reviewer API is running. Go to /docs"}