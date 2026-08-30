from typing import List
import structlog

logger = structlog.get_logger()

async def generate_embedding(text: str) -> List[float]:
    """Заглушка для генерации эмбеддинга через LLM API.
    Реализация появится в этапе 3."""
    logger.warning('embedding_service.stub_used', text_length=len(text))
    # Возвращаем нулевой вектор нужной размерности
    return [0.0] * 1536

async def cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
    """Заглушка для косинусного сходства."""
    return 0.0
