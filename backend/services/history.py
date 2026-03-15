"""
In-memory history store: last 10 requests for quick access.
"""
from datetime import datetime, timezone
from typing import Literal

MAX_ITEMS = 10

HistoryItem = dict  # request_type, request_summary, timestamp (ISO)

_items: list[HistoryItem] = []


def add(request_type: Literal["text", "image", "parse"], request_summary: str) -> None:
    global _items
    _items.insert(
        0,
        {
            "request_type": request_type,
            "request_summary": request_summary[:200] if request_summary else "",
            "timestamp": datetime.now(timezone.utc).isoformat()
        },
    )
    _items[:] = _items[:MAX_ITEMS]


def get_all() -> list[HistoryItem]:
    return list(_items)


def clear() -> None:
    global _items
    _items.clear()
