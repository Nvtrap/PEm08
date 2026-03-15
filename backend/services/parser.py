"""
Fetch and parse page content by URL.
"""
from typing import Any
import httpx
from bs4 import BeautifulSoup

from backend.config import logger
from backend.services import analyze as analyze_service

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)
TIMEOUT = 15.0


def normalize_url(url: str) -> str:
    url = url.strip()
    if not url:
        return url
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    return url


def parse_site(url: str, run_analysis: bool = True) -> dict[str, Any]:
    """
    Fetch URL, extract title, h1, first paragraph.
    If run_analysis and we have text, run text analysis and include in result.
    Returns dict: url, title, h1, first_paragraph, analysis (optional).
    """
    url = normalize_url(url)
    if not url:
        raise ValueError("URL обязателен")

    with httpx.Client(timeout=TIMEOUT, follow_redirects=True) as client:
        resp = client.get(url, headers={"User-Agent": USER_AGENT})
        resp.raise_for_status()
        html = resp.text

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
        first_paragraph = soup.find("p").get_text(strip=True) or ""

    result = {
        "url": url,
        "title": title or "Не найден",
        "h1": h1 or "Не найден",
        "first_paragraph": first_paragraph or "Не найден",
    }

    combined_text = " ".join(filter(None, [title, h1, first_paragraph])).strip()
    if run_analysis and len(combined_text) >= 10:
        try:
            result["analysis"] = analyze_service.analyze_text(combined_text)
        except Exception as e:
            logger.warning("Site text analysis failed: %s", e)
            result["analysis"] = None
    else:
        result["analysis"] = None

    return result
