import ipaddress
import re
import socket
from typing import Any
from urllib.parse import urlparse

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

    # Kiểm tra nếu host là IP trực tiếp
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

    # Phân giải DNS để chặn tên miền trỏ về IP nội bộ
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
        import feedparser
        import requests

        headers = {"User-Agent": "KeToanGil-RSS-Reader/2.1"}
        resp = requests.get(feed_url, headers=headers, timeout=timeout, allow_redirects=True)
        resp.raise_for_status()
        # Kiểm tra lại URL đích sau redirect
        if resp.url and resp.url != feed_url:
            ok_redir, reason_redir = is_safe_public_url(resp.url)
            if not ok_redir:
                return [], f"Đường dẫn chuyển hướng không hợp lệ: {reason_redir}"

        parsed = feedparser.parse(resp.content)
        items = []
        for entry in parsed.entries:
            title = _strip_html(entry.get("title", ""))
            summary = _strip_html(entry.get("summary", entry.get("description", "")))
            link = sanitize_link(entry.get("link", ""))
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
