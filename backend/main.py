"""
FastAPI app for Competitor Monitor.
Serves static frontend and API routes.
"""
from pathlib import Path

import base64

import httpx
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend.config import settings
from backend.services import history as history_service
from backend.services import analyze as analyze_service
from backend.services import parser as parser_service
from backend.services import parsingservice as parsingservice_module

app = FastAPI(
    title="Мониторинг конкурентов",
    description="AI-ассистент: анализ текста, изображений, парсинг сайтов",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:*", "http://127.0.0.1:*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
if frontend_dir.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_dir)), name="static")


@app.get("/")
async def root():
    """Serve index.html for SPA."""
    index_path = frontend_dir / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return {"message": "Frontend not found. Add frontend/index.html"}


class AnalyzeTextBody(BaseModel):
    text: str


@app.post("/analyze_text")
async def analyze_text_endpoint(body: AnalyzeTextBody):
    text = (body.text or "").strip()
    if len(text) < 10:
        raise HTTPException(400, "Введите текст минимум 10 символов для анализа")
    try:
        analysis = analyze_service.analyze_text(text)
        summary = text[:50] + "..." if len(text) > 50 else text
        history_service.add("text", summary)
        return {"success": True, "analysis": analysis}
    except ValueError as e:
        raise HTTPException(500, str(e))
    except Exception as e:
        from backend.config import logger
        logger.exception("analyze_text failed")
        return {"success": False, "error": str(e)}


ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}
MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10 MB


@app.post("/analyze_image")
async def analyze_image_endpoint(file: UploadFile = File(...)):
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(400, "Разрешены только изображения: JPEG, PNG, WebP, GIF")
    raw = await file.read()
    if len(raw) > MAX_IMAGE_SIZE:
        raise HTTPException(400, "Размер файла не более 10 МБ")
    b64 = base64.standard_b64encode(raw).decode("ascii")
    mime = file.content_type or "image/jpeg"
    try:
        analysis = analyze_service.analyze_image(b64, mime)
        history_service.add("image", f"Изображение: {file.filename or 'файл'}")
        return {"success": True, "analysis": analysis}
    except ValueError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        from backend.config import logger
        logger.exception("analyze_image failed")
        return {"success": False, "error": str(e)}


class ParseDemoBody(BaseModel):
    url: str


@app.post("/parse_demo")
async def parse_demo_endpoint(body: ParseDemoBody):
    url = (body.url or "").strip()
    if not url:
        raise HTTPException(400, "Введите URL сайта для парсинга")
    try:
        data = parser_service.parse_site(url, run_analysis=True)
        summary = data.get("title") or data.get("url") or url
        history_service.add("parse", summary[:200])
        return {"success": True, "data": data}
    except httpx.HTTPError as e:
        from backend.config import logger
        logger.warning("parse_demo HTTP error: %s", e)
        return {"success": False, "error": f"Не удалось загрузить страницу: {e}"}
    except Exception as e:
        from backend.config import logger
        logger.exception("parse_demo failed")
        return {"success": False, "error": str(e)}


@app.post("/competitors/collect")
async def collect_competitors(run_analysis: bool = True):
    """
    Собрать данные со всех URL конкурентов из config (COMPETITOR_URLS) через Selenium.
    """
    import asyncio
    try:
        loop = asyncio.get_event_loop()
        results = await loop.run_in_executor(
            None,
            lambda: parsingservice_module.collect_from_competitors(run_analysis=run_analysis),
        )
        return {"success": True, "items": results, "count": len(results)}
    except Exception as e:
        from backend.config import logger
        logger.exception("collect_competitors failed")
        return {"success": False, "error": str(e), "items": []}


@app.get("/history")
async def get_history():
    return {"items": history_service.get_all()}


@app.delete("/history")
async def clear_history():
    history_service.clear()
    return {"success": True}
