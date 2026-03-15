"""
Текстовый и визуальный анализ через OpenAI.
Использует backend.services.openaiservice для промптов и вызовов.
"""
from typing import Any

from backend.services import openaiservice


def analyze_text(text: str) -> dict[str, Any]:
    """Структурированный анализ текста конкурента."""
    return openaiservice.analyze_text(text)


def analyze_image(image_base64: str, mime_type: str) -> dict[str, Any]:
    """
    Анализ изображения (скриншот, баннер, упаковка).
    Возвращает description, design_score (0–10), visual_style_score,
    visual_style_analysis, animation_potential, marketing_insights, recommendations.
    """
    return openaiservice.analyze_image(image_base64, mime_type)
