import httpx
from typing import Dict, Any, Optional

from app.services.prompt_builder import build_review_prompt
from app.core.config import settings


class DeepSeekClient:
    def __init__(self):
        self.api_key = settings.DEEPSEEK_API_KEY
        self.base_url = settings.DEEPSEEK_BASE_URL.rstrip("/")
        self.model = settings.DEEPSEEK_MODEL
        self.timeout = settings.LLM_TIMEOUT_SECONDS

    async def analyze_code(
        self,
        code: str,
        language: str,
        context: Optional[str] = None,
    ) -> Dict[str, Any]:

        if not self.api_key:
            raise ValueError("DEEPSEEK_API_KEY не найден.")

        prompt = build_review_prompt(code, language)

        if context:
            prompt += f"\n\nДополнительный контекст:\n{context}"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a senior code reviewer. "
                        "Return ONLY valid JSON without markdown."
                    ),
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
            "temperature": 0.2,
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
            )

            print("STATUS:", response.status_code)
            print("BODY:", response.text)

            response.raise_for_status()

            result = response.json()

            if "choices" not in result:
                raise ValueError(f"Unexpected API response: {result}")

            return result["choices"][0]["message"]["content"]


def get_llm_client() -> DeepSeekClient:
    return DeepSeekClient()