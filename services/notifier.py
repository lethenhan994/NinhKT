import json
import os
import threading
import urllib.request
from datetime import datetime, timedelta, timezone
from typing import Any

VN_TZ = timezone(timedelta(hours=7))


def parse_device_info(user_agent: str | None) -> str:
    """Rút gọn chuỗi User-Agent thành mô tả Thiết bị & Trình duyệt dễ đọc."""
    ua = str(user_agent or "").strip()
    if not ua:
        return "Không rõ thiết bị"

    ua_low = ua.lower()
    if "iphone" in ua_low:
        device = "Điện thoại (iPhone)"
    elif "ipad" in ua_low:
        device = "Máy tính bảng (iPad)"
    elif "android" in ua_low:
        device = "Điện thoại (Android)"
    elif "macintosh" in ua_low or "mac os" in ua_low:
        device = "Máy tính (macOS)"
    elif "windows" in ua_low:
        device = "Máy tính (Windows)"
    elif "linux" in ua_low:
        device = "Máy tính (Linux)"
    else:
        device = "Thiết bị khác"

    if "zalo" in ua_low:
        browser = "Zalo Browser"
    elif "edg/" in ua_low:
        browser = "Edge"
    elif "chrome/" in ua_low and "safari/" in ua_low:
        browser = "Chrome"
    elif "firefox/" in ua_low:
        browser = "Firefox"
    elif "safari/" in ua_low:
        browser = "Safari"
    else:
        browser = "Trình duyệt"

    return f"{device} · {browser}"


def build_visit_message(
    visit_number: int,
    user_agent: str | None = None,
    referer: str | None = None,
    now_vn: datetime | None = None,
) -> str:
    ts = (now_vn or datetime.now(VN_TZ)).strftime("%d/%m/%Y %H:%M:%S")
    device_str = parse_device_info(user_agent)
    src = str(referer or "").strip() or "Mở trực tiếp"
    if len(src) > 90:
        src = src[:87] + "..."

    return (
        "🔔 [Kế toán Gil] Có lượt truy cập mới\n"
        f"• Thời gian: {ts} (GMT+7)\n"
        f"• Thiết bị: {device_str}\n"
        f"• Nguồn: {src}\n"
        f"• Lượt phiên: #{visit_number}"
    )


def _post_telegram_sync(bot_token: str, chat_id: str, text: str, timeout: int = 4) -> bool:
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = json.dumps({"chat_id": chat_id, "text": text}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status == 200
    except Exception:
        return False


def send_telegram_visit_alert_async(
    bot_token: str | None,
    chat_id: str | None,
    visit_number: int,
    user_agent: str | None = None,
    referer: str | None = None,
) -> bool:
    """Gửi thông báo truy cập về Telegram ở luồng nền (không chặn giao diện)."""
    token = str(bot_token or "").strip()
    cid = str(chat_id or "").strip()
    if not token or not cid:
        return False

    msg = build_visit_message(visit_number=visit_number, user_agent=user_agent, referer=referer)
    t = threading.Thread(target=_post_telegram_sync, args=(token, cid, msg), daemon=True)
    t.start()
    return True


def resolve_telegram_credentials(st_secrets: Any = None) -> tuple[str, str]:
    """Đọc TELEGRAM_BOT_TOKEN & TELEGRAM_CHAT_ID từ Streamlit Secrets hoặc biến môi trường."""
    token = ""
    chat_id = ""
    if st_secrets is not None:
        try:
            token = str(st_secrets.get("TELEGRAM_BOT_TOKEN", "") or "").strip()
            chat_id = str(st_secrets.get("TELEGRAM_CHAT_ID", "") or "").strip()
        except Exception:
            pass
    if not token:
        token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not chat_id:
        chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    return token, chat_id
