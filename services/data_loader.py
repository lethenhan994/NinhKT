import json
import re
import unicodedata
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover
    ZoneInfo = None  # type: ignore[assignment]

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
REGULATIONS_PATH = DATA_DIR / "regulations.json"
ACCOUNTS_MAPPING_PATH = DATA_DIR / "accounts_mapping.json"

VN_TZ_FALLBACK = timezone(timedelta(hours=7))

LAW_GROUPS: list[str] = [
    "Chế độ kế toán",
    "Hóa đơn điện tử",
    "Thuế GTGT",
    "Thuế TNDN",
    "Giao dịch liên kết",
    "Quản lý thuế",
    "Xử phạt VPHC",
    "TMĐT & Nhà thầu",
    "TNCN & BHXH",
]

FEATURED_REG_IDS: list[str] = [
    "tt99",
    "nd70",
    "tt32",
    "gtgt2025",
    "tndn2025",
]

VIETNAMESE_STOPWORDS: set[str] = {
    "la", "va", "cua", "cho", "voi", "cac", "nhung", "mot", "nhu", "khi", "thi",
    "co", "khong", "duoc", "phai", "bi", "tu", "den", "ve", "theo", "trong",
    "ngoai", "tren", "duoi", "nay", "kia", "do", "day", "nao", "sao", "bao",
    "nhieu", "hay", "hoac", "ma", "neu", "de", "tai", "bang", "vao", "ra",
    "len", "xuong", "con", "da", "dang", "se", "vua", "moi", "cu", "nguoi",
    "viec", "can", "muon", "hoi", "xin", "gi", "the", "a", "u", "o",
}


def get_vn_now() -> datetime:
    """Trả về thời gian hiện tại theo múi giờ Asia/Ho_Chi_Minh."""
    if ZoneInfo is not None:
        try:
            return datetime.now(ZoneInfo("Asia/Ho_Chi_Minh"))
        except Exception:
            pass
    return datetime.now(VN_TZ_FALLBACK)


def get_vn_today() -> date:
    """Trả về ngày hiện tại theo múi giờ Asia/Ho_Chi_Minh."""
    return get_vn_now().date()


def strip_accents(text: str | None) -> str:
    """Chuyển chuỗi tiếng Việt về dạng không dấu, chữ thường để tìm kiếm chính xác."""
    if not text:
        return ""
    s = str(text).replace("đ", "d").replace("Đ", "D")
    decomposed = unicodedata.normalize("NFD", s)
    stripped = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", stripped).lower().strip()


def tokenize_query(text: str | None) -> list[str]:
    """Tách từ khóa có nghĩa (không dấu, đã loại stopwords)."""
    norm = strip_accents(text)
    tokens = re.findall(r"[a-z0-9/.-]+", norm)
    return [t for t in tokens if len(t) >= 2 and t not in VIETNAMESE_STOPWORDS]


def parse_vn_date(date_str: str | None) -> date | None:
    """Parse ngày định dạng DD/MM/YYYY. Trả về None nếu không hợp lệ."""
    if not date_str:
        return None
    cleaned = str(date_str).strip()
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(cleaned, fmt).date()
        except ValueError:
            continue
    return None


def get_effective_status(effective_date_str: str | None, as_of: date | None = None) -> tuple[str, str]:
    """Trả về (status_code, label) tại mốc thời gian as_of.

    status_code thuộc: 'active', 'upcoming', 'unknown'.
    """
    ref_day = as_of or get_vn_today()
    eff_day = parse_vn_date(effective_date_str)
    if eff_day is None:
        return "unknown", "Đang cập nhật"
    delta = (eff_day - ref_day).days
    if delta <= 0:
        return "active", "Đang có hiệu lực"
    return "upcoming", f"Sắp có hiệu lực (còn {delta} ngày)"


def load_regulations(path: Path | None = None) -> list[dict[str, Any]]:
    """Đọc danh sách văn bản pháp luật từ data/regulations.json."""
    target = path or REGULATIONS_PATH
    raw = json.loads(target.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        return []
    return raw


def load_accounts_mapping(path: Path | None = None) -> list[dict[str, Any]]:
    """Đọc bảng ánh xạ tài khoản TT 200 -> TT 99/2025 từ data/accounts_mapping.json."""
    target = path or ACCOUNTS_MAPPING_PATH
    raw = json.loads(target.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        return []
    return raw


def regulation_matches_query(reg: dict[str, Any], query: str) -> bool:
    """Kiểm tra văn bản có khớp truy vấn (hỗ trợ cả tiếng Việt có dấu và không dấu)."""
    q_norm = strip_accents(query)
    if not q_norm:
        return True

    diff_parts: list[str] = []
    for d in reg.get("diffs") or []:
        if isinstance(d, dict):
            diff_parts.extend(
                [
                    str(d.get("topic", "")),
                    str(d.get("citation", "")),
                    str(d.get("oldRule", "")),
                    str(d.get("newRule", "")),
                    str(d.get("action", "")),
                ]
            )

    haystack = strip_accents(
        " ".join(
            [
                str(reg.get("code", "")),
                str(reg.get("title", "")),
                str(reg.get("categoryLabel", "")),
                str(reg.get("summary", "")),
                str(reg.get("issuer", "")),
                str(reg.get("replaces", "")),
                str(reg.get("accountingTip", "")),
                str(reg.get("riskAndPenalty", "")),
                *(str(h) for h in (reg.get("highlights") or [])),
                *(str(k) for k in (reg.get("keywords") or [])),
                *diff_parts,
            ]
        )
    )
    if q_norm in haystack:
        return True

    tokens = tokenize_query(query)
    if not tokens:
        return True
    return all(tok in haystack for tok in tokens)


def format_vnd(amount: float) -> str:
    """Định dạng số tiền VND phân tách hàng nghìn bằng dấu chấm."""
    rounded = int(round(amount))
    return f"{rounded:,}".replace(",", ".") + " đ"
