import pytest
from unittest.mock import patch, AsyncMock


# 1. Проверка /health эндпоинта
def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["database"] == "ok"


# 2. Отклонение пустого кода (422)
def test_reject_empty_code(client):
    payload = {
        "title": "Valid Title",
        "language": "python",
        "code": "   "
    }
    response = client.post("/api/v1/reviews/", json=payload)
    assert response.status_code == 422


# 3. Превышение лимита строк (800+ строк)
def test_reject_too_many_lines(client):
    long_code = "\n".join(["print('hello')" for _ in range(805)])
    payload = {
        "title": "Long Code",
        "language": "python",
        "code": long_code
    }
    response = client.post("/api/v1/reviews/", json=payload)
    assert response.status_code == 422


# 4. Успешное создание ревью при валидном ответе LLM
@patch("app.clients.llm_client.DeepSeekClient.analyze_code", new_callable=AsyncMock)
def test_create_review_success(mock_analyze, client):
    mock_analyze.return_value = {
        "summary": "Good code",
        "overall_risk": "low",
        "score": 95,
        "issues": [],
        "strengths": ["Readable"],
        "tests_to_add": [],
        "assumptions": []
    }

    payload = {
        "title": "Email Validator",
        "language": "python",
        "code": "def is_valid(email):\n    return '@' in email",
        "context": "Untrusted input"
    }

    response = client.post("/api/v1/reviews/", json=payload)

    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Email Validator"
    assert data["status"] == "completed"
    assert len(data["runs"]) == 1
    assert data["runs"][0]["status"] == "completed"


# 5. Получение списка с пагинацией
def test_get_reviews_list(client):
    for i in range(3):
        client.post("/api/v1/reviews/", json={
            "title": f"Review {i}",
            "language": "python",
            "code": f"x = {i}"
        })
    
    response = client.get("/api/v1/reviews/?limit=2&offset=0")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 3
    assert len(data["items"]) == 2


# 6. Получение карточки ревью по ID
def test_get_review_by_id(client):
    create_res = client.post("/api/v1/reviews/", json={
        "title": "Check ID",
        "language": "python",
        "code": "a = 1"
    })
    review_id = create_res.json()["id"]

    response = client.get(f"/api/v1/reviews/{review_id}")
    assert response.status_code == 200
    assert response.json()["id"] == review_id


# 7. Запрос несуществующего ревью (404)
def test_get_review_not_found(client):
    response = client.get("/api/v1/reviews/non-existent-uuid")
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "review_not_found"


# 8. Повторный запуск (Rerun) и сохранение двух попыток
def test_rerun_review(client):
    create_res = client.post("/api/v1/reviews/", json={
        "title": "Rerun Test",
        "language": "python",
        "code": "b = 2"
    })
    review_id = create_res.json()["id"]

    rerun_res = client.post(f"/api/v1/reviews/{review_id}/rerun")
    assert rerun_res.status_code == 200
    data = rerun_res.json()
    assert len(data["runs"]) == 2
    assert data["runs"][0]["attempt_number"] == 1
    assert data["runs"][1]["attempt_number"] == 2


# 9. Конфликт 409 при повторном запуске во время running
@pytest.mark.asyncio
async def test_rerun_already_running_conflict(client, db_session):
    create_res = client.post("/api/v1/reviews/", json={
        "title": "Running Conflict",
        "language": "python",
        "code": "c = 3"
    })
    review_id = create_res.json()["id"]

    # Искусственно меняем статус на running в БД
    from app.models.review import Review
    rev = db_session.query(Review).filter(Review.id == review_id).first()
    rev.status = "running"
    db_session.commit()

    rerun_res = client.post(f"/api/v1/reviews/{review_id}/rerun")
    assert rerun_res.status_code == 409
    assert rerun_res.json()["detail"]["code"] == "review_already_running"


# 10. Обработка синтаксически невалидного JSON от модели (502)
@patch("app.clients.llm_client.DeepSeekClient.analyze_code", new_callable=AsyncMock)
def test_invalid_json_response(mock_analyze, client):
    mock_analyze.return_value = "NOT A JSON STRING"

    response = client.post("/api/v1/reviews/", json={
        "title": "Bad JSON",
        "language": "python",
        "code": "d = 4"
    })
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "failed"
    assert data["runs"][0]["error_code"] == "model_invalid_json"


# 11. Обработка невалидной схемы Pydantic от модели (502 / failed)
@patch("app.clients.llm_client.DeepSeekClient.analyze_code", new_callable=AsyncMock)
def test_invalid_schema_response(mock_analyze, client):
    # Отсутствуют обязательные поля
    mock_analyze.return_value = {"summary": "Short"}

    response = client.post("/api/v1/reviews/", json={
        "title": "Bad Schema",
        "language": "python",
        "code": "e = 5"
    })
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "failed"
    assert data["runs"][0]["error_code"] == "model_schema_invalid"


# 12. Валидация номеров строк (line_end выходит за пределы кода)
@patch("app.clients.llm_client.DeepSeekClient.analyze_code", new_callable=AsyncMock)
def test_line_number_out_of_bounds(mock_analyze, client):
    mock_analyze.return_value = {
        "summary": "Valid summary text",
        "overall_risk": "low",
        "score": 80,
        "issues": [
            {
                "title": "Out of bounds issue",
                "severity": "low",
                "category": "bug",
                "line_start": 1,
                "line_end": 100,  # В коде всего 1 строка!
                "explanation": "Test explanation",
                "recommendation": "Test fix"
            }
        ],
        "strengths": [],
        "tests_to_add": [],
        "assumptions": []
    }

    response = client.post("/api/v1/reviews/", json={
        "title": "Line Bounds",
        "language": "python",
        "code": "print('one line')"
    })
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "failed"
    assert data["runs"][0]["error_code"] == "model_schema_invalid"


# 13. Обработка исключения сетевого вызова / недоступности LLM
@patch("app.clients.llm_client.DeepSeekClient.analyze_code", new_callable=AsyncMock)
def test_llm_unavailable_error(mock_analyze, client):
    mock_analyze.side_effect = Exception("Connection refused")

    response = client.post("/api/v1/reviews/", json={
        "title": "LLM Down",
        "language": "python",
        "code": "f = 6"
    })
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "failed"
    assert data["runs"][0]["error_code"] == "llm_unavailable"