import json
import httpx
from typing import Dict, Any
from app.core.config import settings
from app.services.prompt_builder import build_review_prompt


class DeepSeekClient:
    def __init__(self):
        self.api_key = settings.DEEPSEEK_API_KEY
        self.base_url = settings.DEEPSEEK_BASE_URL
        self.model = settings.DEEPSEEK_MODEL
        self.timeout = settings.LLM_TIMEOUT_SECONDS

    async def analyze_code(self, code: str, language: str = "python") -> Dict[str, Any]:
        # Если API ключ не задан, возвращаем тестовый ответ (мок)
        if not self.api_key:
            return {
                "summary": "MOCK REVIEW: API ключ DeepSeek не задан в .env. Сервис работает в тестовом режиме.",
                "score": 10,
                "issues": [
                    {
                        "severity": "info",
                        "message": "Добавьте DEEPSEEK_API_KEY в файл .env для реального анализа через нейросеть.",
                        "line": "N/A"
                    }
                ],
                "suggestions": [
                    "Укажите ваш API-ключ в настройках."
                ]
            }

        prompt = build_review_prompt(code, language)

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": "You are a professional code reviewer that always responds in JSON format."},
                {"role": "user", "content": prompt}
            ],
            "response_format": {"type": "json_object"}
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload
            )
            response.raise_for_status()
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            
            try:
                return json.loads(content)
            except json.JSONDecodeError:
                return {"summary": "Ошибка парсинга JSON от LLM", "raw": content}


llm_client = DeepSeekClient()