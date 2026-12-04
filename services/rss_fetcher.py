import re
from typing import Any
import feedparser
import requests

DEFAULT_FEEDS = [
    {
        "name": "Báo Chính phủ — Chính sách mới",
        "url": "https://xaydungchinhsach.chinhphu.vn/rss/chinh-sach-moi.rss",
    },
    {
        "name": "Báo Chính phủ — Kinh tế & Tài chính",
        "url": "https://baochinhphu.vn/rss/kinh-te.rss",
    },
    {
        "name": "Báo Chính phủ — Tin mới nhất",
        "url": "https://baochinhphu.vn/rss/home.rss",
    },
]

ACCOUNTING_FILTER_KEYWORDS = [
    "thuế",
    "kế toán",
    "hóa đơn",
    "thông tư",
    "nghị định",
    "bộ tài chính",
    "bhxh",
    "bảo hiểm xã hội",
    "gtgt",
    "tndn",
    "tncn",
    "hộ kinh doanh",
    "thương mại điện tử",
    "lương tối thiểu",
    "giao dịch liên kết",
]


def _strip_html(text: str) -> str:
    clean = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", clean).strip()


def fetch_rss_articles(
    feed_url: str,
    only_accounting: bool = True,
    limit: int = 20,
    timeout: int = 12,
) -> tuple[list[dict[str, Any]], str | None]:
    """Fetch RSS entries safely. Returns (items, error_message)."""
    try:
        headers = {"User-Agent": "KeToanGil-RSS-Reader/2.0"}
        resp = requests.get(feed_url, headers=headers, timeout=timeout)
        resp.raise_for_status()
        parsed = feedparser.parse(resp.content)
        items = []
        for entry in parsed.entries:
            title = _strip_html(entry.get("title", ""))
            summary = _strip_html(entry.get("summary", entry.get("description", "")))
            link = entry.get("link", "")
            published = entry.get("published", entry.get("updated", ""))

            if only_accounting:
                blob = f"{title} {summary}".lower()
                if not any(kw in blob for kw in ACCOUNTING_FILTER_KEYWORDS):
                    continue

            items.append(
                {
                    "title": title,
                    "summary": summary,
                    "link": link,
                    "published": published,
                }
            )
            if len(items) >= limit:
                break
        return items, None
    except Exception as exc:
        return [], f"Không thể tải nguồn RSS ({feed_url}): {exc}"
