"""
OpenAI-сервис: промпты и вызовы для анализа текста и изображений.
Доработанные JSON-ответы для скриншотов: design_score (0–10), animation_potential.
"""
import json
import re
from typing import Any

from openai import OpenAI

from backend.config import settings

TEXT_ANALYSIS_SYSTEM = """Ты — аналитик маркетинга и копирайтинга. Проанализируй текст конкурента и верни ТОЛЬКО валидный JSON без markdown и пояснений.
Структура ответа:
{
  "strengths": ["сильная сторона 1", "сильная сторона 2", ...],
  "weaknesses": ["слабая сторона 1", ...],
  "unique_offers": ["уникальное предложение 1", ...],
  "recommendations": ["рекомендация 1", ...],
  "summary": "Краткое резюме анализа в 1-2 предложениях"
}
Списки — массивы строк. Поля обязательны. summary — одна строка."""

IMAGE_ANALYSIS_SYSTEM = """Ты — эксперт по визуальному маркетингу и UI/UX. Проанализируй изображение: баннер, скриншот сайта или упаковку товара. Верни ТОЛЬКО валидный JSON без markdown.
Структура ответа:
{
  "description": "Краткое описание изображения и контента",
  "design_score": число от 0 до 10 (оценка визуального стиля и дизайна: типографика, сетка, контраст, бренд)",
  "visual_style_analysis": "Развёрнутый разбор визуального стиля, цветов, композиции",
  "animation_potential": "Потенциал анимации для скриншота: что можно оживить (кнопки, появление блоков, микро-интеракции), идеи для видео/гифок, приоритетные элементы. 1-3 предложения.",
  "marketing_insights": ["инсайт 1", "инсайт 2", ...],
  "recommendations": ["рекомендация по улучшению 1", ...]
}
design_score — целое число 0-10. animation_potential — одна строка. Остальные списки — массивы строк."""


def _client() -> OpenAI:
    if not settings.openai_api_key or not settings.openai_api_key.strip():
        raise ValueError(
            "Не задан OPENAI_API_KEY. Создайте файл .env в корне проекта и добавьте строку: OPENAI_API_KEY=sk-..."
        )
    return OpenAI(api_key=settings.openai_api_key)


def _parse_json_from_content(content: str) -> dict[str, Any]:
    """Извлечь JSON из ответа модели (может быть обёрнут в markdown)."""
    content = content.strip()
    match = re.search(r"\{[\s\S]*\}", content)
    if match:
        return json.loads(match.group())
    return json.loads(content)


def analyze_text(text: str) -> dict[str, Any]:
    """Структурированный анализ текста: strengths, weaknesses, unique_offers, recommendations, summary."""
    client = _client()
    resp = client.chat.completions.create(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": TEXT_ANALYSIS_SYSTEM},
            {"role": "user", "content": text},
        ],
        temperature=0.3,
    )
    raw = resp.choices[0].message.content or "{}"
    data = _parse_json_from_content(raw)
    return {
        "strengths": data.get("strengths") or [],
        "weaknesses": data.get("weaknesses") or [],
        "unique_offers": data.get("unique_offers") or [],
        "recommendations": data.get("recommendations") or [],
        "summary": data.get("summary") or "",
    }


def analyze_image(image_base64: str, mime_type: str) -> dict[str, Any]:
    """
    Анализ изображения (скриншот, баннер, упаковка).
    Возвращает description, design_score (0–10), visual_style_score (для совместимости),
    visual_style_analysis, animation_potential, marketing_insights, recommendations.
    """
    client = _client()
    resp = client.chat.completions.create(
        model=settings.openai_vision_model,
        messages=[
            {"role": "system", "content": IMAGE_ANALYSIS_SYSTEM},
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{mime_type};base64,{image_base64}"},
                    },
                ],
            },
        ],
        temperature=0.3,
        max_tokens=1024,
    )
    raw = resp.choices[0].message.content or "{}"
    data = _parse_json_from_content(raw)

    design_score = data.get("design_score", 5)
    if isinstance(design_score, (int, float)):
        design_score = max(0, min(10, int(design_score)))
    else:
        design_score = 5
    # Для совместимости с фронтом оставляем visual_style_score = design_score
    visual_style_score = design_score

    return {
        "description": data.get("description") or "",
        "design_score": design_score,
        "visual_style_score": visual_style_score,
        "visual_style_analysis": data.get("visual_style_analysis") or "",
        "animation_potential": data.get("animation_potential") or "",
        "marketing_insights": data.get("marketing_insights") or [],
        "recommendations": data.get("recommendations") or [],
    }
