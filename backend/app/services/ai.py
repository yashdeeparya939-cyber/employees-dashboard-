import json
import httpx
from ..config import settings

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"


class AIServiceError(Exception):
    pass


def _headers() -> dict[str, str]:
    if not settings.openrouter_api_key:
        raise AIServiceError("OPENROUTER_API_KEY is not configured")
    return {
        "Authorization": f"Bearer {settings.openrouter_api_key}",
        "Content-Type": "application/json",
    }


def chat_completion(messages: list[dict], response_format: dict | None = None, timeout: float = 30.0) -> dict:
    payload = {
        "model": settings.openrouter_model,
        "messages": messages,
        "temperature": 0.2,
    }
    if response_format:
        payload["response_format"] = response_format
    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.post(OPENROUTER_URL, headers=_headers(), json=payload)
    except httpx.TimeoutException as e:
        raise AIServiceError("AI request timed out") from e
    except httpx.HTTPError as e:
        raise AIServiceError("AI provider request failed") from e
    if resp.status_code >= 400:
        raise AIServiceError(f"AI provider error ({resp.status_code})")
    data = resp.json()
    try:
        content = data["choices"][0]["message"]["content"]
    except Exception as e:
        raise AIServiceError("Invalid AI response") from e
    return {"content": content, "raw": data}


def simple_connectivity_check() -> dict:
    result = chat_completion(
        messages=[
            {"role": "system", "content": "Answer with only the number."},
            {"role": "user", "content": "What is 2+2?"},
        ],
        timeout=20.0,
    )
    return {"ok": True, "model": settings.openrouter_model, "answer": str(result["content"]).strip()}
