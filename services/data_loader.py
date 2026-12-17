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
    "co", "khong", "duoc", "phai", "bi", "den", "ve", "theo", "trong",
    "ngoai", "tren", "duoi", "nay", "kia", "do", "day", "nao", "sao", "bao",
    "nhieu", "hay", "hoac", "ma", "neu", "de", "tai", "bang", "vao", "ra",
    "len", "xuong", "con", "da", "dang", "se", "vua", "nguoi",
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
    """Tách từ khóa có nghĩa (không dấu, đã loại stopwords; giữ lại các token số như '5')."""
    norm = strip_accents(text)
    tokens = re.findall(r"[a-z0-9/.-]+", norm)
    return [t for t in tokens if (len(t) >= 2 or t.isdigit()) and t not in VIETNAMESE_STOPWORDS]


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


def _token_in_text(tok: str, text: str) -> bool:
    """Kiểm tra token xuất hiện trong văn bản (dùng ranh giới từ cho số ngắn để '5' không khớp '15'/'50')."""
    if tok.isdigit() and len(tok) <= 2:
        return re.search(rf"(?<![0-9]){re.escape(tok)}(?![0-9])", text) is not None
    return tok in text


def score_regulation_search(reg: dict[str, Any], query: str) -> int:
    """Tính điểm độ liên quan của văn bản với truy vấn (0 nếu không khớp)."""
    q_norm = strip_accents(query)
    if not q_norm:
        return 1

    code_norm = strip_accents(reg.get("code", ""))
    title_norm = strip_accents(reg.get("title", ""))
    cat_norm = strip_accents(reg.get("categoryLabel", ""))
    summary_norm = strip_accents(reg.get("summary", ""))
    highlights_norm = strip_accents(" ".join(str(h) for h in (reg.get("highlights") or [])))
    keywords_norm = [strip_accents(str(k)) for k in (reg.get("keywords") or [])]
    keywords_joined = " ".join(keywords_norm)
    risk_norm = strip_accents(reg.get("riskAndPenalty", ""))
    tip_norm = strip_accents(reg.get("accountingTip", ""))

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
    diffs_norm = strip_accents(" ".join(diff_parts))

    haystack = " ".join(
        [
            code_norm,
            title_norm,
            cat_norm,
            summary_norm,
            strip_accents(reg.get("issuer", "")),
            strip_accents(reg.get("replaces", "")),
            tip_norm,
            risk_norm,
            highlights_norm,
            keywords_joined,
            diffs_norm,
        ]
    )

    tokens = tokenize_query(query)
    exact_phrase = q_norm in haystack
    all_tokens = bool(tokens) and all(_token_in_text(tok, haystack) for tok in tokens)
    if not exact_phrase and not all_tokens:
        return 0

    score = 1
    if q_norm == code_norm:
        score += 100
    elif q_norm in code_norm:
        score += 60
    if q_norm in title_norm:
        score += 40
    if any(q_norm == kw or (kw and q_norm in kw) for kw in keywords_norm):
        score += 35
    if q_norm in summary_norm or q_norm in highlights_norm:
        score += 20
    if q_norm in diffs_norm:
        score += 15
    if q_norm in risk_norm:
        score += 5

    for tok in tokens:
        if _token_in_text(tok, code_norm):
            score += 18
        if _token_in_text(tok, title_norm):
            score += 10
        if _token_in_text(tok, keywords_joined):
            score += 8
        if _token_in_text(tok, summary_norm) or _token_in_text(tok, highlights_norm):
            score += 5
        if _token_in_text(tok, diffs_norm):
            score += 4

    # Hỗ trợ tìm kiếm viết tắt kiểu "tt 99", "nd 70", "tt 32", "nd 125" khớp thẳng số hiệu gốc (ví dụ 99/2025/tt-btc)
    short_match = re.fullmatch(r"(tt|nd|luat|nq)\s+(\d+(?:/\d{4})?)", q_norm)
    if short_match:
        doc_num = short_match.group(2)
        if code_norm.startswith(f"{doc_num}/") or code_norm == doc_num:
            score += 95

    # Ưu tiên đúng văn bản trọng tâm cho các cụm nghiệp vụ phổ biến
    if any(k in q_norm for k in ("5 trieu", "khau tru gtgt")) and reg.get("id") == "gtgt2025":
        score += 25
    if any(k in q_norm for k in ("cham nop", "xu phat", "phat")) and reg.get("id") == "nd125":
        score += 25
    if any(k in q_norm for k in ("tt 99", "99/2025")) and reg.get("id") == "tt99":
        score += 25
    if "hoa don sai sot" in q_norm and reg.get("id") == "nd70":
        score += 25

    return score


def regulation_matches_query(reg: dict[str, Any], query: str) -> bool:
    """Kiểm tra văn bản có khớp truy vấn (hỗ trợ cả tiếng Việt có dấu và không dấu)."""
    return score_regulation_search(reg, query) > 0


def search_and_rank_regulations(regs: list[dict[str, Any]], query: str) -> list[dict[str, Any]]:
    """Lọc và sắp xếp văn bản theo mức độ liên quan khi có từ khóa tìm kiếm."""
    if not strip_accents(query):
        return list(regs)
    scored: list[tuple[int, int, dict[str, Any]]] = []
    for idx, reg in enumerate(regs):
        s = score_regulation_search(reg, query)
        if s > 0:
            scored.append((s, -idx, reg))
    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return [reg for _, _, reg in scored]


def format_vnd(amount: float) -> str:
    """Định dạng số tiền VND phân tách hàng nghìn bằng dấu chấm."""
    rounded = int(round(amount))
    return f"{rounded:,}".replace(",", ".") + " đ"
