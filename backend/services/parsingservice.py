"""
Автоматический сбор данных с сайтов конкурентов через Selenium.
URL конкурентов задаются в config.py (COMPETITOR_URLS).
"""
from typing import Any

from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

from backend.config import settings, logger


def _chrome_options() -> Options:
    """Настройки Chrome для Selenium (headless)."""
    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--window-size=1920,1080")
    opts.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
    return opts


def _get_driver() -> webdriver.Chrome:
    """Создать и вернуть экземпляр Chrome WebDriver."""
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=_chrome_options())


def _normalize_url(url: str) -> str:
    url = url.strip()
    if not url:
        return url
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    return url


def _extract_from_html(html: str, url: str) -> dict[str, Any]:
    """Извлечь title, h1, first_paragraph из HTML."""
    soup = BeautifulSoup(html, "lxml")

    title = ""
    tag = soup.find("title")
    if tag and tag.string:
        title = tag.string.strip()

    h1 = ""
    for tag in soup.find_all("h1", limit=1):
        if tag.get_text():
            h1 = tag.get_text(strip=True)
            break

    first_paragraph = ""
    for tag in soup.find_all("p"):
        t = tag.get_text(strip=True)
        if len(t) > 30:
            first_paragraph = t
            break
    if not first_paragraph and soup.find("p"):
        first_paragraph = (soup.find("p").get_text(strip=True) or "")

    return {
        "url": url,
        "title": title or "Не найден",
        "h1": h1 or "Не найден",
        "first_paragraph": first_paragraph or "Не найден",
    }


def fetch_with_selenium(url: str, timeout_seconds: int = 15) -> str:
    """
    Открыть URL в Selenium, дождаться загрузки, вернуть HTML страницы.
    Подходит для сайтов с JavaScript-рендерингом.
    """
    url = _normalize_url(url)
    if not url:
        raise ValueError("URL обязателен")

    driver = None
    try:
        driver = _get_driver()
        driver.set_page_load_timeout(timeout_seconds)
        driver.get(url)
        # Краткая пауза для подгрузки динамического контента
        driver.implicitly_wait(3)
        return driver.page_source
    finally:
        if driver:
            driver.quit()


def parse_site_with_selenium(url: str, run_analysis: bool = False) -> dict[str, Any]:
    """
    Собрать данные с одной страницы конкурента через Selenium.
    Возвращает dict: url, title, h1, first_paragraph, analysis (если run_analysis=True).
    """
    from backend.services import analyze as analyze_service

    url = _normalize_url(url)
    html = fetch_with_selenium(url)
    result = _extract_from_html(html, url)

    if run_analysis:
        combined = " ".join(filter(None, [
            result["title"] if result["title"] != "Не найден" else "",
            result["h1"] if result["h1"] != "Не найден" else "",
            result["first_paragraph"] if result["first_paragraph"] != "Не найден" else "",
        ])).strip()
        if len(combined) >= 10:
            try:
                result["analysis"] = analyze_service.analyze_text(combined)
            except Exception as e:
                logger.warning("Selenium parse: text analysis failed for %s: %s", url, e)
                result["analysis"] = None
        else:
            result["analysis"] = None
    else:
        result["analysis"] = None

    return result


def collect_from_competitors(run_analysis: bool = False) -> list[dict[str, Any]]:
    """
    Автоматически собрать данные со всех URL конкурентов из config (COMPETITOR_URLS).
    Возвращает список результатов по каждому URL.
    """
    urls = settings.competitor_urls_list
    if not urls:
        logger.info("parsingservice: COMPETITOR_URLS пуст, нечего собирать")
        return []

    results = []
    for url in urls:
        try:
            data = parse_site_with_selenium(url, run_analysis=run_analysis)
            results.append(data)
            logger.info("parsingservice: собрано %s", url)
        except Exception as e:
            logger.exception("parsingservice: ошибка для %s: %s", url, e)
            results.append({
                "url": _normalize_url(url),
                "title": "Ошибка",
                "h1": "Не найден",
                "first_paragraph": str(e),
                "analysis": None,
            })
    return results
