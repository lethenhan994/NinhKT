import contextlib
import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any, Iterator

CATEGORY_LABELS = {
    "all": "Tất cả lĩnh vực",
    "ke-toan": "Chế độ kế toán",
    "hoa-don": "Hóa đơn điện tử",
    "thue-gtgt": "Thuế GTGT",
    "thue-tndn": "Thuế TNDN",
    "thue-tncn": "Thuế TNCN",
    "quan-ly-thue": "Quản lý thuế & Đất đai",
    "xu-phat": "Xử phạt thuế & HĐ",
    "tmdt-nha-thau": "Thuế Nhà thầu nước ngoài",
    "lao-dong-bhxh": "Lao động & BHXH",
}

DEFAULT_PROFILE = {
    "id": "co-gilimex-bn",
    "companyName": "Công ty TNHH Khu công nghiệp Gilimex Bắc Ninh",
    "businessType": "kcn-ha-tang",
    "revenueTier": "tren-50ty",
    "regime": "tt99",
}

DEFAULT_COMPANIES = [
    DEFAULT_PROFILE,
    {
        "id": "co-minh-anh",
        "companyName": "Công ty TNHH Thương mại Minh Anh",
        "businessType": "thuong-mai",
        "revenueTier": "3-50ty",
        "regime": "tt99",
    },
    {
        "id": "co-viet-hung",
        "companyName": "Công ty TNHH Sản xuất Việt Hưng",
        "businessType": "san-xuat",
        "revenueTier": "duoi-3ty",
        "regime": "tt133",
    },
]


def normalize_regulation(raw: dict[str, Any]) -> dict[str, Any]:
    """Chuẩn hóa dữ liệu văn bản, đảm bảo ID duy nhất và schema an toàn cho UI."""
    reg_id = str(raw.get("id") or "").strip() or f"doc-{uuid.uuid4().hex[:10]}"
    cat = str(raw.get("category") or "quan-ly-thue").strip()
    if cat not in CATEGORY_LABELS or cat == "all":
        cat = "quan-ly-thue"

    checklist_items = []
    for idx, c in enumerate(raw.get("checklist") or [], start=1):
        if isinstance(c, dict):
            txt = str(c.get("text") or "").strip()
            cid = str(c.get("id") or "").strip() or f"{reg_id}-{idx}"
        else:
            txt = str(c or "").strip()
            cid = f"{reg_id}-{idx}"
        if txt:
            checklist_items.append({"id": cid, "text": txt})

    normalized_diffs = []
    for d in raw.get("diffs") or []:
        if isinstance(d, dict):
            topic = str(d.get("topic") or "").strip()
            old_rule = str(d.get("oldRule") or "").strip()
            new_rule = str(d.get("newRule") or "").strip()
            citation = str(d.get("citation") or "").strip()
            if topic or old_rule or new_rule:
                normalized_diffs.append(
                    {
                        "topic": topic or "Nội dung sửa đổi",
                        "citation": citation,
                        "oldRule": old_rule,
                        "newRule": new_rule,
                    }
                )

    highlights = [str(h).strip() for h in (raw.get("highlights") or []) if str(h).strip()]
    keywords = [str(k).strip().lower() for k in (raw.get("keywords") or []) if str(k).strip()]
    code = str(raw.get("code") or "Văn bản mới").strip()
    if code.lower() not in keywords:
        keywords.insert(0, code.lower())

    affected_types = raw.get("affectedTypes")
    if not isinstance(affected_types, list) or not affected_types:
        affected_types = ["kcn-ha-tang", "thuong-mai", "san-xuat", "xnk"]
    else:
        affected_types = [t for t in affected_types if t != "tmdt-hkd"] or ["kcn-ha-tang", "thuong-mai", "san-xuat", "xnk"]

    affected_regimes = raw.get("affectedRegimes")
    if not isinstance(affected_regimes, list) or not affected_regimes:
        affected_regimes = ["tt99", "tt133"]
    else:
        affected_regimes = [g for g in affected_regimes if g != "hkd"] or ["tt99", "tt133"]

    return {
        "id": reg_id,
        "code": code,
        "title": str(raw.get("title") or "Chưa có tiêu đề").strip(),
        "issuer": str(raw.get("issuer") or "Bộ Tài chính").strip(),
        "category": cat,
        "categoryLabel": CATEGORY_LABELS[cat],
        "issueDate": str(raw.get("issueDate") or "Đang cập nhật").strip(),
        "effectiveDate": str(raw.get("effectiveDate") or "Đang cập nhật").strip(),
        "impactLevel": str(raw.get("impactLevel") or "Cao").strip(),
        "replaces": str(raw.get("replaces") or "Quy định trước đây").strip(),
        "affectedTypes": affected_types,
        "affectedRegimes": affected_regimes,
        "summary": str(raw.get("summary") or "").strip(),
        "highlights": highlights,
        "accountingTip": str(raw.get("accountingTip") or "").strip(),
        "diffs": normalized_diffs,
        "checklist": checklist_items,
        "keywords": keywords,
        "sourceUrl": str(raw.get("sourceUrl") or "").strip(),
        "isAutoSynced": bool(raw.get("isAutoSynced", False)),
    }


class AppStorage:
    """Lưu trữ SQLite cục bộ cho kho văn bản và trạng thái người dùng."""

    def __init__(self, db_path: Path, seed_json_path: Path):
        self.db_path = Path(db_path)
        self.seed_json_path = Path(seed_json_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    @contextlib.contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.row_factory = sqlite3.Row
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS regulations (
                    id TEXT PRIMARY KEY,
                    position INTEGER NOT NULL,
                    code TEXT NOT NULL,
                    payload TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS app_state (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
                """
            )
            count = conn.execute("SELECT COUNT(*) FROM regulations").fetchone()[0]
            if self.seed_json_path.exists():
                with open(self.seed_json_path, "r", encoding="utf-8") as f:
                    seed_regs = json.load(f)
                if count == 0:
                    self._replace_all_regulations_conn(conn, seed_regs)
                else:
                    # Tự động bổ sung các văn bản mới từ regulations.json và dọn sạch tin rác TIN-... / văn bản cũ
                    existing_rows = conn.execute("SELECT payload FROM regulations ORDER BY position ASC").fetchall()
                    deprecated_ids = {"tt88", "nd117", "tt40"}
                    existing = []
                    for r in existing_rows:
                        item = json.loads(r["payload"])
                        if item.get("id") in deprecated_ids:
                            continue
                        if item.get("isAutoSynced") and str(item.get("code", "")).upper().startswith("TIN-"):
                            continue
                        existing.append(item)
                    removed_deprecated = len(existing) != len(existing_rows)
                    existing_ids = {r["id"] for r in existing}
                    existing_codes = {str(r.get("code", "")).strip().lower() for r in existing}
                    existing_urls = {
                        str(r.get("sourceUrl", "")).strip().lower()
                        for r in existing
                        if str(r.get("sourceUrl", "")).strip()
                    }
                    additions = []
                    for raw in seed_regs:
                        norm = normalize_regulation(raw)
                        url_low = norm.get("sourceUrl", "").strip().lower()
                        if norm["id"] in existing_ids:
                            continue
                        if url_low and url_low in existing_urls:
                            continue
                        if norm["code"].strip().lower() in existing_codes:
                            continue
                        additions.append(norm)
                        existing_ids.add(norm["id"])
                        existing_codes.add(norm["code"].strip().lower())
                        if url_low:
                            existing_urls.add(url_low)
                    if additions or removed_deprecated:
                        self._replace_all_regulations_conn(conn, additions + existing)

    def _replace_all_regulations_conn(self, conn: sqlite3.Connection, regs: list[dict[str, Any]]) -> None:
        conn.execute("DELETE FROM regulations")
        seen_ids: set[str] = set()
        for pos, raw in enumerate(regs):
            norm = normalize_regulation(raw)
            while norm["id"] in seen_ids:
                norm["id"] = f"doc-{uuid.uuid4().hex[:10]}"
            seen_ids.add(norm["id"])
            conn.execute(
                "INSERT INTO regulations (id, position, code, payload) VALUES (?, ?, ?, ?)",
                (norm["id"], pos, norm["code"], json.dumps(norm, ensure_ascii=False)),
            )

    def load_regulations(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT payload FROM regulations ORDER BY position ASC").fetchall()
            return [json.loads(r["payload"]) for r in rows]

    def save_regulations(self, regs: list[dict[str, Any]]) -> None:
        with self._connect() as conn:
            self._replace_all_regulations_conn(conn, regs)

    def upsert_regulation(self, reg: dict[str, Any], insert_first: bool = True) -> dict[str, Any]:
        norm = normalize_regulation(reg)
        regs = self.load_regulations()
        existing_idx = next((i for i, r in enumerate(regs) if r["id"] == norm["id"]), None)
        if existing_idx is not None:
            regs[existing_idx] = norm
        elif insert_first:
            regs.insert(0, norm)
        else:
            regs.append(norm)
        self.save_regulations(regs)
        return norm

    def delete_regulation(self, reg_id: str) -> bool:
        regs = self.load_regulations()
        new_regs = [r for r in regs if r["id"] != reg_id]
        if len(new_regs) == len(regs):
            return False
        self.save_regulations(new_regs)
        return True

    def code_exists(self, code: str, exclude_id: str | None = None) -> bool:
        target = code.strip().lower()
        if not target:
            return False
        for r in self.load_regulations():
            if exclude_id and r["id"] == exclude_id:
                continue
            if str(r.get("code", "")).strip().lower() == target:
                return True
        return False

    def load_state(self, key: str, default: Any) -> Any:
        with self._connect() as conn:
            row = conn.execute("SELECT value FROM app_state WHERE key = ?", (key,)).fetchone()
            if row is None:
                return default
            try:
                return json.loads(row["value"])
            except Exception:
                return default

    def save_state(self, key: str, value: Any) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO app_state (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, json.dumps(value, ensure_ascii=False)),
            )

    def load_companies(self) -> list[dict[str, Any]]:
        companies = self.load_state("companies", None)
        if isinstance(companies, list) and companies:
            changed = False
            # Loại bỏ hồ sơ HKD/TMĐT cũ nếu còn trong SQLite và chuẩn hóa tên đầy đủ cho Gilimex Bắc Ninh
            cleaned = []
            for c in companies:
                if c.get("businessType") == "tmdt-hkd" or c.get("regime") == "hkd":
                    changed = True
                    continue
                if c.get("id") == DEFAULT_PROFILE["id"] and c.get("companyName") != DEFAULT_PROFILE["companyName"]:
                    c = {**c, "companyName": DEFAULT_PROFILE["companyName"]}
                    changed = True
                cleaned.append(c)
            if not any(c.get("id") == DEFAULT_PROFILE["id"] for c in cleaned):
                cleaned = [dict(DEFAULT_PROFILE)] + cleaned
                changed = True
            if changed:
                self.save_state("companies", cleaned)
            return cleaned
        self.save_state("companies", DEFAULT_COMPANIES)
        return [dict(c) for c in DEFAULT_COMPANIES]

    def save_companies(self, companies: list[dict[str, Any]]) -> None:
        self.save_state("companies", companies)

    def load_company_state(self, company_id: str, key: str, default: Any) -> Any:
        scoped_key = f"{company_id}::{key}"
        val = self.load_state(scoped_key, None)
        if val is not None:
            return val
        # Tương thích ngược với dữ liệu cũ của công ty mặc định đầu tiên
        if company_id == DEFAULT_PROFILE["id"]:
            legacy = self.load_state(key, None)
            if legacy is not None:
                return legacy
        return default

    def save_company_state(self, company_id: str, key: str, value: Any) -> None:
        self.save_state(f"{company_id}::{key}", value)

    def load_fulltext(self, reg_id: str) -> str:
        val = self.load_state(f"fulltext::{reg_id}", "")
        return str(val or "")

    def save_fulltext(self, reg_id: str, text: str) -> None:
        self.save_state(f"fulltext::{reg_id}", str(text or ""))
