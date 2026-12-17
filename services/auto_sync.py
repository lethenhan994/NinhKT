import re
from datetime import date, datetime
from email.utils import parsedate_to_datetime
from typing import Any

from services.rss_fetcher import DEFAULT_FEEDS, fetch_rss_articles, sanitize_link
from services.search_utils import strip_accents
from services.storage import normalize_regulation

# Regex nhận diện số hiệu văn bản pháp luật Việt Nam phổ biến
DOC_CODE_PATTERNS = [
    re.compile(r"\b(\d{1,4}/\d{4}/(?:NĐ-CP|ND-CP|TT-BTC|TT-NHNN|TT-BLĐTBXH|TT-BNV|TT-BTNMT|TT-BKHĐT|TT-BXD|QH\d{2}|QĐ-TTg|QD-TTg|NQ-CP|NQ-QH\d{2}|NQ-UBTVQH\d{2}|TTLT-[A-ZĐ-]+))\b", re.IGNORECASE),
    re.compile(r"(?:Nghị\s+định|Thông\s+tư|Luật|Nghị\s+quyết|Quyết\s+định)\s+(?:số\s+)?(\d{1,4}/\d{4}/[A-ZĐ0-9-]+)", re.IGNORECASE),
]

CATEGORY_RULES: list[tuple[str, list[str]]] = [
    ("ke-toan", ["ke toan", "thong tu 99", "tt 99", "bctc", "bao cao tai chinh", "chung tu ke toan"]),
    ("hoa-don", ["hoa don", "may tinh tien", "hddt", "chung tu dien tu"]),
    ("thue-gtgt", ["gtgt", "gia tri gia tang", "vat", "hoan thue gtgt", "khau tru thue"]),
    ("thue-tndn", ["tndn", "thu nhap doanh nghiep", "giao dich lien ket", "lai vay", "ebitda"]),
    ("thue-tncn", ["tncn", "thu nhap ca nhan", "giam tru gia canh", "nguoi phu thuoc"]),
    ("tmdt-nha-thau", ["nha thau", "thue nha thau", "fct", "01/ntnn"]),
    ("lao-dong-bhxh", ["bhxh", "bao hiem xa hoi", "luong toi thieu", "tien luong", "lao dong", "bhyt"]),
    ("xu-phat", ["xu phat", "vi pham hanh chinh", "cham nop", "tron thue"]),
    ("quan-ly-thue", ["quan ly thue", "dang ky thue", "ma so thue", "to khai", "cuc thue", "bo tai chinh", "khu cong nghiep", "tien thue dat", "dat dai", "moi truong"]),
]


# Loại trừ tin vụ án hình sự / giải trí / tiêu dùng / TMĐT nhỏ lẻ không thuộc mảng kế toán doanh nghiệp & KCN
NOISE_KEYWORDS = [
    "khoi to", "truy to", "bat giam", "bi can", "bi cao", "an tu", "danh bac", "lua dao",
    "ngay cua pho", "hoa hau", "ca si", "shark", "bong da", "ao dai", "vietjet", "ve so",
    "xo so", "kim cuong", "xe may", "ruou whisky", "trai cay", "cho truyen thong",
    "tieu thuong", "kieu bao", "chua ho", "kol", "koc", "tiep thi lien ket",
    "shopee", "tiktok shop", "lazada", "ho kinh doanh", "thuong mai dien tu",
    "online friday", "cho mang", "tram sac xe dien", "ban dan", "thuy san",
]

STRICT_POLICY_KEYWORDS = [
    "thue gtgt", "thue tndn", "thue tncn", "thue nha thau", "quan ly thue",
    "ke toan", "hoa don dien tu", "bhxh", "bao hiem xa hoi", "luong toi thieu",
    "giao dich lien ket", "bao cao tai chinh", "thong tu", "nghi dinh",
    "khu cong nghiep", "tien thue dat", "thue su dung dat", "giam thue gtgt",
    "hoan thue gtgt", "khau tru thue", "quyet toan thue", "kiem soat noi bo",
]


def is_relevant_policy_article(title: str, summary: str) -> bool:
    blob = strip_accents(f"{title} {summary}")
    if any(n in blob for n in NOISE_KEYWORDS):
        return False
    return any(k in blob for k in STRICT_POLICY_KEYWORDS)


def extract_doc_code(text: str) -> str | None:
    """Trích xuất số hiệu văn bản từ tiêu đề hoặc tóm tắt tin RSS."""
    for pat in DOC_CODE_PATTERNS:
        m = pat.search(text or "")
        if m:
            return m.group(1).strip().upper()
    return None


def infer_category(text: str) -> str:
    """Tự động phân loại lĩnh vực sắc luật dựa trên nội dung bài viết."""
    norm = strip_accents(text)
    best_cat = "quan-ly-thue"
    best_hits = 0
    for cat, kws in CATEGORY_RULES:
        hits = sum(1 for kw in kws if kw in norm)
        if hits > best_hits:
            best_hits = hits
            best_cat = cat
    return best_cat


def infer_issuer(code: str, text: str) -> str:
    code_up = (code or "").upper()
    norm = strip_accents(text)
    if "QH" in code_up or "quoc hoi" in norm:
        return "Quốc hội"
    if "NĐ-CP" in code_up or "ND-CP" in code_up or "NQ-CP" in code_up or "chinh phu" in norm:
        return "Chính phủ"
    if "TT-BTC" in code_up or "bo tai chinh" in norm:
        return "Bộ Tài chính"
    if "bhxh" in norm or "bao hiem xa hoi" in norm:
        return "BHXH Việt Nam / Chính phủ"
    return "Cổng TTĐT Chính phủ"


def parse_rss_pub_date(published_str: str | None) -> str:
    if not published_str:
        return date.today().strftime("%d/%m/%Y")
    try:
        dt = parsedate_to_datetime(published_str)
        return dt.strftime("%d/%m/%Y")
    except Exception:
        pass
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", published_str)
    if m:
        return f"{int(m.group(1)):02d}/{int(m.group(2)):02d}/{m.group(3)}"
    return date.today().strftime("%d/%m/%Y")


def extract_effective_date(text: str) -> str:
    """Tìm ngày hiệu lực trong đoạn tóm tắt nếu có đề cập rõ."""
    m = re.search(
        r"(?:hiệu\s+lực|áp\s+dụng)\s+(?:kể\s+)?từ\s+(?:ngày\s+)?(\d{1,2}/\d{1,2}/\d{4})",
        text or "",
        re.IGNORECASE,
    )
    if m:
        parts = m.group(1).split("/")
        return f"{int(parts[0]):02d}/{int(parts[1]):02d}/{parts[2]}"
    return "Đang cập nhật"


def article_to_regulation(art: dict[str, Any], feed_name: str = "RSS Chính phủ") -> dict[str, Any]:
    """Chuyển một bản tin RSS thành bản ghi văn bản chuẩn của Kế toán Gil."""
    title = str(art.get("title") or "").strip()
    summary = str(art.get("summary") or "").strip() or title
    combined = f"{title} {summary}"
    link = sanitize_link(art.get("link"))

    detected_code = extract_doc_code(combined)
    pub_date = parse_rss_pub_date(art.get("published"))
    eff_date = extract_effective_date(combined)
    cat = infer_category(combined)
    issuer = infer_issuer(detected_code or "", combined)

    if detected_code:
        code = detected_code
        impact = "Cao"
    else:
        # Tạo mã tin gọn theo ngày
        slug_date = pub_date.replace("/", "")
        short_hash = abs(hash(strip_accents(title))) % 1000
        code = f"TIN-{slug_date}-{short_hash:03d}"
        impact = "Trung bình"

    keywords = [cat, "cap nhat tu dong"]
    if detected_code:
        keywords.insert(0, detected_code.lower())

    return normalize_regulation(
        {
            "code": code,
            "title": title,
            "issuer": issuer,
            "category": cat,
            "issueDate": pub_date,
            "effectiveDate": eff_date,
            "impactLevel": impact,
            "replaces": f"Cập nhật từ {feed_name}",
            "summary": summary,
            "highlights": [summary] if summary != title else [title],
            "accountingTip": "Kiểm tra toàn văn tại liên kết nguồn để đối chiếu điều khoản áp dụng cụ thể cho đơn vị.",
            "checklist": [
                {"text": f"Rà soát nội dung mới: {title[:110]}"}
            ],
            "keywords": keywords,
            "sourceUrl": link,
            "isAutoSynced": True,
        }
    )


def _extract_code_keys(code_str: str) -> set[str]:
    """Chuẩn hóa số hiệu (không dấu) và tách các mã số/năm (VD: 174/2025) để chống trùng lặp khi đồng bộ RSS."""
    norm = strip_accents(code_str or "")
    keys: set[str] = set()
    if norm:
        keys.add(norm)
    for num_yr in re.findall(r"\b\d{1,4}/\d{4}\b", norm):
        keys.add(num_yr)
    return keys


def sync_all_feeds_into_regulations(
    existing_regs: list[dict[str, Any]],
    feeds: list[dict[str, str]] | None = None,
    limit_per_feed: int = 12,
    timeout: int = 12,
    require_doc_code: bool = True,
) -> tuple[list[dict[str, Any]], int, list[str]]:
    """Quét toàn bộ nguồn RSS, lọc trùng và ghép văn bản mới vào đầu danh sách.

    Mặc định chỉ nạp bản ghi có số hiệu văn bản QPPL hợp lệ (require_doc_code=True)
    để tránh tin báo chí thông thường làm nhiễu kho pháp luật.
    Returns (updated_regs, added_count, error_messages).
    """
    target_feeds = feeds or DEFAULT_FEEDS
    existing_urls = {
        str(r.get("sourceUrl") or "").strip().lower()
        for r in existing_regs
        if str(r.get("sourceUrl") or "").strip()
    }
    existing_titles = {strip_accents(str(r.get("title") or "")) for r in existing_regs}
    existing_code_keys: set[str] = set()
    for r in existing_regs:
        existing_code_keys.update(_extract_code_keys(str(r.get("code") or "")))

    new_items: list[dict[str, Any]] = []
    errors: list[str] = []

    for feed in target_feeds:
        articles, err = fetch_rss_articles(
            feed["url"],
            only_accounting=True,
            limit=limit_per_feed,
            timeout=timeout,
        )
        if err:
            errors.append(err)
            continue

        for art in articles:
            title_norm = strip_accents(art.get("title", ""))
            link_norm = sanitize_link(art.get("link", "")).lower()
            if not title_norm:
                continue
            if not is_relevant_policy_article(art.get("title", ""), art.get("summary", "")):
                continue
            if link_norm and link_norm in existing_urls:
                continue
            if title_norm in existing_titles:
                continue

            reg = article_to_regulation(art, feed_name=feed.get("name", "RSS Chính phủ"))
            code_low = reg["code"].strip().lower()
            if require_doc_code and code_low.startswith("tin-"):
                continue
            # Nếu trích xuất ra số hiệu đã tồn tại sẵn trong kho chính (kể cả khác dấu hoặc nằm trong mã gộp) thì bỏ qua
            reg_keys = _extract_code_keys(reg["code"])
            if not code_low.startswith("tin-") and (reg_keys & existing_code_keys):
                continue

            new_items.append(reg)
            existing_titles.add(title_norm)
            if link_norm:
                existing_urls.add(link_norm)
            existing_code_keys.update(reg_keys)

    updated = new_items + list(existing_regs)
    return updated, len(new_items), errors
