import ipaddress
import re
import socket
import urllib.request
import xml.etree.ElementTree as ET
from typing import Any
from urllib.parse import urlparse

DEFAULT_FEEDS = [
    {
        "name": "Công báo Chính phủ — Văn bản mới ban hành",
        "url": "https://congbao.chinhphu.vn/cac-van-ban-moi-ban-hanh.rss",
    },
    {
        "name": "VnExpress — Kinh doanh & Thuế",
        "url": "https://vnexpress.net/rss/kinh-doanh.rss",
    },
    {
        "name": "VnExpress — Pháp luật",
        "url": "https://vnexpress.net/rss/phap-luat.rss",
    },
    {
        "name": "Tuổi Trẻ — Kinh doanh",
        "url": "https://tuoitre.vn/rss/kinh-doanh.rss",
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
    "khu công nghiệp",
    "tiền thuê đất",
    "đất đai",
    "lương tối thiểu",
    "giao dịch liên kết",
]


def _strip_html(text: str) -> str:
    clean = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", clean).strip()


def is_safe_public_url(url: str) -> tuple[bool, str]:
    """Kiểm tra URL hợp lệ (http/https) và chặn địa chỉ mạng nội bộ / localhost (chống SSRF)."""
    try:
        parsed = urlparse(url.strip())
    except Exception:
        return False, "Đường dẫn không hợp lệ."

    if parsed.scheme not in ("http", "https"):
        return False, "Chỉ chấp nhận đường dẫn bắt đầu bằng http:// hoặc https://."

    host = (parsed.hostname or "").strip().lower()
    if not host:
        return False, "Thiếu tên miền trong đường dẫn."

    if host in {"localhost", "127.0.0.1", "0.0.0.0", "::1"} or host.endswith(".local") or host.endswith(".internal"):
        return False, "Không cho phép truy cập địa chỉ mạng nội bộ."

    try:
        ip_obj = ipaddress.ip_address(host)
        if (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_reserved
            or ip_obj.is_multicast
        ):
            return False, "Không cho phép truy cập địa chỉ IP nội bộ hoặc link-local."
        return True, ""
    except ValueError:
        pass

    try:
        infos = socket.getaddrinfo(host, None)
        for info in infos:
            ip_str = info[4][0]
            ip_obj = ipaddress.ip_address(ip_str)
            if (
                ip_obj.is_private
                or ip_obj.is_loopback
                or ip_obj.is_link_local
                or ip_obj.is_reserved
                or ip_obj.is_multicast
            ):
                return False, "Tên miền phân giải về địa chỉ mạng nội bộ bị chặn."
    except socket.gaierror:
        return False, f"Không thể phân giải tên miền: {host}"

    return True, ""


def sanitize_link(url: str | None) -> str:
    """Chỉ giữ lại link bắt đầu bằng http:// hoặc https:// để tránh chèn mã độc vào Markdown."""
    raw = str(url or "").strip()
    if raw.startswith(("http://", "https://")):
        return raw.replace(")", "%29").replace("(", "%28")
    return ""


def _download_feed_bytes(feed_url: str, timeout: int) -> tuple[bytes, str]:
    headers = {"User-Agent": "KeToanGil-RSS-Reader/2.2"}
    try:
        import requests

        resp = requests.get(feed_url, headers=headers, timeout=timeout, allow_redirects=True)
        resp.raise_for_status()
        return resp.content, resp.url or feed_url
    except ImportError:
        req = urllib.request.Request(feed_url, headers=headers)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read(), resp.geturl() or feed_url


def _parse_rss_entries(content: bytes) -> list[dict[str, str]]:
    try:
        import feedparser

        parsed = feedparser.parse(content)
        entries = []
        for entry in parsed.entries:
            entries.append(
                {
                    "title": entry.get("title", ""),
                    "summary": entry.get("summary", entry.get("description", "")),
                    "link": entry.get("link", ""),
                    "published": entry.get("published", entry.get("updated", "")),
                }
            )
        return entries
    except ImportError:
        root = ET.fromstring(content)
        entries = []
        for item in root.findall(".//item"):
            entries.append(
                {
                    "title": (item.findtext("title") or ""),
                    "summary": (item.findtext("description") or ""),
                    "link": (item.findtext("link") or ""),
                    "published": (item.findtext("pubDate") or ""),
                }
            )
        return entries


def fetch_rss_articles(
    feed_url: str,
    only_accounting: bool = True,
    limit: int = 20,
    timeout: int = 12,
) -> tuple[list[dict[str, Any]], str | None]:
    """Fetch RSS entries safely with SSRF guard. Returns (items, error_message)."""
    ok, reason = is_safe_public_url(feed_url)
    if not ok:
        return [], f"Đường dẫn RSS bị từ chối: {reason}"

    try:
        content, final_url = _download_feed_bytes(feed_url, timeout=timeout)
        if final_url and final_url != feed_url:
            ok_redir, reason_redir = is_safe_public_url(final_url)
            if not ok_redir:
                return [], f"Đường dẫn chuyển hướng không hợp lệ: {reason_redir}"

        raw_entries = _parse_rss_entries(content)
        items = []
        for entry in raw_entries:
            title = _strip_html(entry.get("title", ""))
            summary = _strip_html(entry.get("summary", ""))
            if not title and summary:
                title = summary[:180].strip()
            link = sanitize_link(entry.get("link", ""))
            published = entry.get("published", "")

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
