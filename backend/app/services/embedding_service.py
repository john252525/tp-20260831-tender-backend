import asyncio
from typing import List, Union
import httpx
from app.core.config import settings

async def generate_embedding(text: str) -> List[float]:
    """Вызывает OpenAI API для генерации эмбеддинга с таймаутом и ретраями."""
    if not settings.llm_api_key:
        raise RuntimeError('LLM_API_KEY is not configured')
    url = f'{settings.llm_api_base.rstrip("/")}/embeddings'
    headers = {'Authorization': f'Bearer {settings.llm_api_key}'}
    payload = {
        'model': settings.llm_model_embedding,
        'input': text,
    }
    timeout = httpx.Timeout(30.0, connect=10.0)
    max_retries = 3
    for attempt in range(max_retries):
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(url, json=payload, headers=headers)
                response.raise_for_status()
                data = response.json()
                return data['data'][0]['embedding']
        except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
            if attempt == max_retries - 1:
                raise
            await asyncio.sleep(2 ** attempt)

async def cosine_similarity(vec1: Union[List[float], object], vec2: Union[List[float], object]) -> float:
    """Косинусное сходство между векторами, принимает List или объекты с методом __iter__."""
    # Приводим к list, если передан другой тип (например, numpy.ndarray или pgvector)
    try:
        vec1 = list(vec1)
        vec2 = list(vec2)
    except TypeError:
        return 0.0
    if not vec1 or not vec2 or len(vec1) != len(vec2):
        return 0.0
    dot = sum(a * b for a, b in zip(vec1, vec2))
    norm1 = sum(a * a for a in vec1) ** 0.5
    norm2 = sum(b * b for b in vec2) ** 0.5
    if norm1 == 0 or norm2 == 0:
        return 0.0
    return dot / (norm1 * norm2)
