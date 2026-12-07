import re
import unicodedata
from datetime import date, datetime
from typing import Any
from urllib.parse import quote_plus

VIETNAMESE_STOPWORDS = {
    "la", "va", "cua", "cho", "voi", "cac", "nhung", "mot", "nhu", "khi", "thi",
    "co", "khong", "duoc", "phai", "bi", "tu", "den", "ve", "theo", "trong",
    "ngoai", "tren", "duoi", "nay", "kia", "do", "day", "nao", "sao", "bao",
    "nhieu", "hay", "hoac", "nhung", "ma", "neu", "de", "tai", "bang", "vao",
    "ra", "len", "xuong", "con", "da", "dang", "se", "vua", "moi", "cu", "cac",
    "nguoi", "viec", "can", "muon", "hoi", "xin", "gi", "the", "a", "u", "o",
}


def strip_accents(text: str) -> str:
    """Chuyển chuỗi tiếng Việt về dạng không dấu, chữ thường để tìm kiếm chính xác."""
    if not text:
        return ""
    text = text.replace("đ", "d").replace("Đ", "D")
    decomposed = unicodedata.normalize("NFD", text)
    stripped = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return stripped.lower().strip()


def tokenize_query(text: str) -> list[str]:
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
    ref_day = as_of or date.today()
    eff_day = parse_vn_date(effective_date_str)
    if eff_day is None:
        return "unknown", "Đang cập nhật hiệu lực"
    delta = (eff_day - ref_day).days
    if delta <= 0:
        return "active", "Đang có hiệu lực"
    return "upcoming", f"Sắp có hiệu lực (còn {delta} ngày)"


def regulation_matches_query(reg: dict[str, Any], query: str) -> bool:
    """Kiểm tra văn bản có khớp truy vấn (hỗ trợ không dấu và nhiều từ khóa)."""
    q_norm = strip_accents(query)
    if not q_norm:
        return True

    diff_parts = []
    for d in reg.get("diffs") or []:
        if isinstance(d, dict):
            diff_parts.extend([d.get("topic", ""), d.get("citation", ""), d.get("oldRule", ""), d.get("newRule", "")])

    haystack = strip_accents(
        " ".join(
            [
                str(reg.get("code", "")),
                str(reg.get("title", "")),
                str(reg.get("summary", "")),
                str(reg.get("issuer", "")),
                str(reg.get("replaces", "")),
                str(reg.get("accountingTip", "")),
                *(str(h) for h in (reg.get("highlights") or [])),
                *(str(k) for k in (reg.get("keywords") or [])),
                *(str(p) for p in diff_parts),
            ]
        )
    )
    if q_norm in haystack:
        return True

    tokens = tokenize_query(query)
    if not tokens:
        return True
    return all(tok in haystack for tok in tokens)


def build_official_fulltext_links(doc_code: str, title: str = "") -> list[tuple[str, str]]:
    """Sinh bộ liên kết tra cứu toàn văn bản gốc trên các cổng pháp luật chính thống Việt Nam."""
    raw_code = str(doc_code or "").strip()
    # Lấy mã chính đầu tiên nếu chuỗi có gộp nhiều số hiệu (VD "48/2024/QH15 & NĐ 181/2025")
    primary = raw_code.split("&")[0].strip()
    if not primary or primary.upper().startswith("TIN-"):
        query_term = title.strip()[:90] or raw_code
    else:
        query_term = primary
    q_enc = quote_plus(query_term)
    return [
        ("Toàn văn trên VBPL Quốc gia", f"https://vbpl.vn/Pages/vbpq-timkiem.aspx?dvid=13&Keyword={q_enc}"),
        ("Cổng Văn bản Chính phủ", f"https://vanban.chinhphu.vn/he-thong-van-ban?keyword={q_enc}"),
        ("Tra cứu Thư viện Pháp luật", f"https://thuvienphapluat.vn/page/tim-van-ban.aspx?keyword={q_enc}"),
    ]


def truncate_clean(text: str, max_len: int = 58) -> str:
    """Rút gọn chuỗi theo ranh giới từ (không bao giờ cắt cụt giữa chữ)."""
    s = str(text or "").strip()
    if len(s) <= max_len:
        return s
    cut = s[:max_len].rsplit(" ", 1)[0].rstrip(" ,;:-")
    return f"{cut}..."
