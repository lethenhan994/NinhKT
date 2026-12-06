import csv
import html
import io
import json
import os
import uuid
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st
from pypdf import PdfReader

from services.ai_helper import answer_question_with_ai, summarize_text_to_regulation
from services.auto_sync import article_to_regulation, sync_all_feeds_into_regulations
from services.calculators import (
    FCT_INDUSTRY_RATES,
    TT200_TO_TT99_MAPPING,
    build_tax_calendar_ics,
    calc_cit,
    calc_ebitda_interest_cap,
    calc_fct,
    calc_late_payment_and_penalty,
    calc_pit_and_insurance,
    check_vat_deduction,
    generate_tax_calendar,
)
from services.rss_fetcher import DEFAULT_FEEDS, fetch_rss_articles, sanitize_link
from services.search_utils import get_effective_status, parse_vn_date, regulation_matches_query, strip_accents
from services.storage import (
    CATEGORY_LABELS,
    DEFAULT_PROFILE,
    AppStorage,
    normalize_regulation,
)

st.set_page_config(
    page_title="Kế toán Gil — Hệ thống Văn bản Pháp luật Kế toán & Thuế",
    page_icon="G",
    layout="wide",
    initial_sidebar_state="expanded",
)

# =========================================================================
# 1. BESPOKE EDITORIAL CSS
# =========================================================================
st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500;600&display=swap');

      html, body, [class*="css"] {
        font-family: 'Be Vietnam Pro', -apple-system, BlinkMacSystemFont, sans-serif;
        color: #111827;
      }

      [data-testid="stDecoration"] { display: none; }
      #MainMenu { visibility: hidden; }
      footer { visibility: hidden; }
      header[data-testid="stHeader"] {
        background-color: rgba(250, 249, 246, 0.85);
        backdrop-filter: blur(8px);
        border-bottom: 1px solid #E5E7EB;
      }

      .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1180px;
      }

      section[data-testid="stSidebar"] {
        background-color: #F3F2EE;
        border-right: 1px solid #E2E0D8;
      }
      section[data-testid="stSidebar"] .block-container {
        padding-top: 1.5rem;
      }

      .gil-brand {
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 4px 0 18px 0;
        border-bottom: 1px solid #DDDAD0;
        margin-bottom: 16px;
      }
      .gil-mark {
        width: 38px;
        height: 38px;
        background: #0F172A;
        color: #FAF9F6;
        font-family: 'IBM Plex Mono', monospace;
        font-weight: 600;
        font-size: 13px;
        letter-spacing: 0.08em;
        display: flex;
        align-items: center;
        justify-content: center;
        border-radius: 6px;
        flex-shrink: 0;
      }
      .gil-title {
        font-size: 17px;
        font-weight: 700;
        color: #0F172A;
        letter-spacing: -0.02em;
        line-height: 1.15;
      }
      .gil-sub {
        font-size: 11px;
        color: #64748B;
        letter-spacing: 0.02em;
        margin-top: 2px;
      }

      .gil-page-kicker {
        font-size: 11px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.09em;
        color: #0F766E;
        margin-bottom: 4px;
      }
      .gil-page-h1 {
        font-size: 26px;
        font-weight: 700;
        color: #0F172A;
        letter-spacing: -0.025em;
        line-height: 1.25;
        margin: 0 0 6px 0;
      }
      .gil-page-lead {
        font-size: 13.5px;
        color: #475569;
        margin: 0 0 22px 0;
      }

      .gil-kpi-grid {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 14px;
        margin-bottom: 22px;
      }
      @media (max-width: 768px) {
        .gil-kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      }
      .gil-kpi {
        background: #FFFFFF;
        border: 1px solid #E5E4DE;
        border-radius: 8px;
        padding: 16px 18px;
      }
      .gil-kpi-label {
        font-size: 11px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #64748B;
      }
      .gil-kpi-val {
        font-family: 'IBM Plex Mono', monospace;
        font-size: 24px;
        font-weight: 600;
        color: #0F172A;
        margin-top: 6px;
        font-variant-numeric: tabular-nums;
      }
      .gil-kpi-sub {
        font-size: 12px;
        color: #64748B;
        margin-top: 4px;
      }

      .gil-card {
        background: #FFFFFF;
        border: 1px solid #E5E4DE;
        border-radius: 8px;
        padding: 20px 22px;
        margin-bottom: 14px;
      }
      .gil-meta-row {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
        margin-bottom: 10px;
      }
      .gil-code {
        font-family: 'IBM Plex Mono', monospace;
        font-size: 12px;
        font-weight: 600;
        color: #0F172A;
        background: #F1F5F9;
        border: 1px solid #CBD5E1;
        padding: 2px 8px;
        border-radius: 4px;
      }
      .gil-tag {
        font-size: 11.5px;
        font-weight: 500;
        color: #475569;
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        padding: 2px 8px;
        border-radius: 4px;
      }
      .gil-tag-high {
        font-size: 11.5px;
        font-weight: 600;
        color: #9F1239;
        background: #FFF1F2;
        border: 1px solid #FECDD3;
        padding: 2px 8px;
        border-radius: 4px;
      }
      .gil-tag-match {
        font-size: 11.5px;
        font-weight: 600;
        color: #0F766E;
        background: #F0FDFA;
        border: 1px solid #99F6E4;
        padding: 2px 8px;
        border-radius: 4px;
      }
      .gil-tag-upcoming {
        font-size: 11.5px;
        font-weight: 600;
        color: #92400E;
        background: #FFFBEB;
        border: 1px solid #FDE68A;
        padding: 2px 8px;
        border-radius: 4px;
      }
      .gil-doc-title {
        font-size: 16.5px;
        font-weight: 700;
        color: #0F172A;
        line-height: 1.38;
        margin: 0 0 6px 0;
      }
      .gil-doc-dates {
        font-size: 12.5px;
        color: #64748B;
        margin-bottom: 10px;
      }
      .gil-doc-dates strong {
        color: #0F172A;
        font-weight: 600;
      }
      .gil-doc-summary {
        font-size: 14px;
        color: #334155;
        line-height: 1.65;
        margin: 0;
      }

      .gil-diff-wrap {
        background: #FFFFFF;
        border: 1px solid #E5E4DE;
        border-radius: 8px;
        overflow: hidden;
        margin-bottom: 16px;
      }
      .gil-diff-head {
        background: #F8F7F4;
        border-bottom: 1px solid #E5E4DE;
        padding: 12px 18px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 8px;
      }
      .gil-diff-topic {
        font-size: 14.5px;
        font-weight: 700;
        color: #0F172A;
      }
      .gil-diff-cite {
        font-family: 'IBM Plex Mono', monospace;
        font-size: 11.5px;
        color: #475569;
      }
      .gil-diff-cols {
        display: grid;
        grid-template-columns: 1fr 1fr;
      }
      @media (max-width: 768px) {
        .gil-diff-cols { grid-template-columns: 1fr; }
      }
      .gil-diff-old {
        padding: 16px 18px;
        border-right: 1px solid #E5E4DE;
        border-left: 3px solid #BE123C;
        background: #FFFDFD;
      }
      .gil-diff-new {
        padding: 16px 18px;
        border-left: 3px solid #0F766E;
        background: #FAFEFD;
      }
      .gil-diff-lbl {
        font-size: 11px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.07em;
        margin-bottom: 6px;
      }
      .gil-diff-lbl-old { color: #9F1239; }
      .gil-diff-lbl-new { color: #0F766E; }
      .gil-diff-txt {
        font-size: 13.5px;
        line-height: 1.6;
        color: #1E293B;
        margin: 0;
      }

      .gil-note-box {
        background: #F8F7F4;
        border: 1px solid #E2E0D8;
        border-left: 3px solid #0F172A;
        border-radius: 6px;
        padding: 14px 16px;
        font-size: 13.5px;
        color: #1E293B;
        line-height: 1.6;
        margin-top: 12px;
      }
      .gil-note-box strong { color: #0F172A; }

      .gil-res-ok {
        background: #F0FDFA;
        border: 1px solid #99F6E4;
        border-left: 3px solid #0F766E;
        border-radius: 6px;
        padding: 12px 14px;
        font-size: 13px;
        color: #134E4A;
        line-height: 1.55;
      }
      .gil-res-err {
        background: #FFF1F2;
        border: 1px solid #FECDD3;
        border-left: 3px solid #BE123C;
        border-radius: 6px;
        padding: 12px 14px;
        font-size: 13px;
        color: #881337;
        line-height: 1.55;
      }
      .gil-disclaimer {
        margin-top: 28px;
        padding-top: 12px;
        border-top: 1px solid #E5E4DE;
        font-size: 12px;
        color: #64748B;
      }

      div.stButton > button {
        border-radius: 6px;
        font-weight: 500;
        font-size: 13px;
        border: 1px solid #CBD5E1;
      }
      div.stButton > button[kind="primary"] {
        background-color: #0F172A;
        border-color: #0F172A;
        color: #FFFFFF;
      }
      div.stButton > button[kind="primary"]:hover {
        background-color: #1E293B;
        border-color: #1E293B;
      }
      div.stDownloadButton > button {
        border-radius: 6px;
        font-weight: 500;
        font-size: 13px;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

# =========================================================================
# 2. CONSTANTS, STORAGE & HELPERS
# =========================================================================
DATA_DIR = Path(__file__).parent / "data"
SEED_FILE = DATA_DIR / "regulations.json"
DB_FILE = DATA_DIR / "ketoan_gil.db"

storage = AppStorage(db_path=DB_FILE, seed_json_path=SEED_FILE)

BUSINESS_TYPE_LABELS = {
    "thuong-mai": "Thương mại & Dịch vụ",
    "san-xuat": "Sản xuất & Chế biến",
    "xnk": "Xuất nhập khẩu",
    "tmdt-hkd": "TMĐT / Hộ kinh doanh",
}

REVENUE_LABELS = {
    "duoi-3ty": "≤ 3 tỷ đồng/năm",
    "3-50ty": "3 – 50 tỷ đồng/năm",
    "tren-50ty": "> 50 tỷ đồng/năm",
}

REVENUE_DEFAULTS_BILLION = {
    "duoi-3ty": 2.5,
    "3-50ty": 12.0,
    "tren-50ty": 65.0,
}

REGIME_LABELS = {
    "tt99": "Thông tư 99/2025/TT-BTC",
    "tt133": "Thông tư 133/2016/TT-BTC",
    "hkd": "Hộ kinh doanh (TT 88)",
}

PROFILE_PRESETS = {
    "DN Thương mại (TT 99)": {
        "companyName": "Công ty TNHH Thương mại Minh Anh",
        "businessType": "thuong-mai",
        "revenueTier": "3-50ty",
        "regime": "tt99",
    },
    "DN SME Sản xuất (TT 133)": {
        "companyName": "Công ty TNHH Sản xuất Việt Hưng",
        "businessType": "san-xuat",
        "revenueTier": "duoi-3ty",
        "regime": "tt133",
    },
    "Hộ KD sàn TMĐT (TT 88)": {
        "companyName": "Hộ kinh doanh Gia dụng Hoàng Nam",
        "businessType": "tmdt-hkd",
        "revenueTier": "duoi-3ty",
        "regime": "hkd",
    },
}


def esc(val: str) -> str:
    return html.escape(str(val or ""))


def get_api_key() -> str:
    if st.session_state.get("gemini_api_key"):
        return st.session_state["gemini_api_key"].strip()
    try:
        secret_key = st.secrets.get("GEMINI_API_KEY", "")
        if secret_key:
            return str(secret_key).strip()
    except Exception:
        pass
    return os.environ.get("GEMINI_API_KEY", "").strip()


def is_matching_profile(reg: dict, profile: dict) -> bool:
    """Khớp đúng cả lĩnh vực kinh doanh VÀ chế độ kế toán của đơn vị."""
    types = reg.get("affectedTypes") or []
    regimes = reg.get("affectedRegimes") or []
    return (profile["businessType"] in types) and (profile["regime"] in regimes)


# =========================================================================
# 3. PERSISTENT SESSION STATE (SQLite-backed)
# =========================================================================
if "regulations" not in st.session_state:
    st.session_state.regulations = storage.load_regulations()

if "profile" not in st.session_state:
    st.session_state.profile = storage.load_state("profile", DEFAULT_PROFILE)

if "bookmarks" not in st.session_state:
    st.session_state.bookmarks = storage.load_state("bookmarks", [])

if "checked_tasks" not in st.session_state:
    st.session_state.checked_tasks = storage.load_state("checked_tasks", {})

if "custom_tasks" not in st.session_state:
    st.session_state.custom_tasks = storage.load_state("custom_tasks", [])

if "notes" not in st.session_state:
    st.session_state.notes = storage.load_state("notes", {})

if "rss_cache" not in st.session_state:
    st.session_state.rss_cache = []

if "chat_messages" not in st.session_state:
    total_docs = len(st.session_state.regulations)
    total_cats = len({r.get("category") for r in st.session_state.regulations if r.get("category")})
    st.session_state.chat_messages = [
        {
            "role": "assistant",
            "text": (
                f"Hệ thống tra cứu **Kế toán Gil** hiện có **{total_docs} văn bản** thuộc **{total_cats} nhóm sắc luật**. "
                "Bạn có thể nhập câu hỏi (có dấu hoặc không dấu) hoặc chọn nhanh các tình huống mẫu bên trên để đối chiếu căn cứ pháp lý."
            ),
            "citations": [],
            "mode": "Hệ thống",
        }
    ]


def persist_regulations() -> None:
    storage.save_regulations(st.session_state.regulations)


def get_all_tasks() -> list[dict]:
    tasks = []
    for reg in st.session_state.regulations:
        for item in reg.get("checklist", []):
            tasks.append({"id": item["id"], "regCode": reg["code"], "text": item["text"], "isCustom": False})
    for t in st.session_state.custom_tasks:
        tasks.append({**t, "isCustom": True})
    return tasks


def on_toggle_task(task_id: str, widget_key: str) -> None:
    st.session_state.checked_tasks[task_id] = bool(st.session_state.get(widget_key, False))
    storage.save_state("checked_tasks", st.session_state.checked_tasks)


def on_change_note(reg_id: str, widget_key: str) -> None:
    st.session_state.notes[reg_id] = st.session_state.get(widget_key, "")
    storage.save_state("notes", st.session_state.notes)


def build_csv_bytes() -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["So hieu", "Linh vuc", "Hieu luc", "Hang muc kiem soat", "Trang thai", "Ghi chu"])
    for reg in st.session_state.regulations:
        note = st.session_state.notes.get(reg["id"], "").replace("\n", " ")
        for item in reg.get("checklist", []):
            status = "Hoan thanh" if st.session_state.checked_tasks.get(item["id"]) else "Chua thuc hien"
            writer.writerow([reg["code"], reg["categoryLabel"], reg["effectiveDate"], item["text"], status, note])
    for t in st.session_state.custom_tasks:
        status = "Hoan thanh" if st.session_state.checked_tasks.get(t["id"]) else "Chua thuc hien"
        writer.writerow([t.get("regCode", "Noi bo"), "Hang muc noi bo", "-", t["text"], status, ""])
    return ("\ufeff" + buf.getvalue()).encode("utf-8")


def build_import_template_csv() -> bytes:
    df = pd.DataFrame(
        [
            {
                "code": "99/2025/TT-BTC",
                "title": "Thông tư mẫu hướng dẫn chế độ kế toán",
                "issuer": "Bộ Tài chính",
                "category": "ke-toan",
                "issueDate": "27/10/2025",
                "effectiveDate": "01/01/2026",
                "impactLevel": "Cao",
                "replaces": "Thông tư cũ",
                "summary": "Tóm tắt ngắn gọn phạm vi điều chỉnh và tác động chính.",
                "highlights": "Điểm mới 1 | Điểm mới 2 | Điểm mới 3",
                "accountingTip": "Lưu ý hạch toán thực tế",
                "checklist": "Đầu việc 1 | Đầu việc 2",
                "keywords": "tt99 | che do ke toan",
            }
        ]
    )
    return ("\ufeff" + df.to_csv(index=False)).encode("utf-8")


def parse_sheet_rows_to_regulations(df: pd.DataFrame) -> tuple[list[dict], int]:
    """Chuyển DataFrame (Excel/CSV) thành danh sách văn bản hợp lệ, bỏ qua dòng thiếu code/title."""
    parsed_regs: list[dict] = []
    skipped = 0
    for _, row in df.iterrows():
        raw_dict: dict[str, object] = {}
        for k, v in row.to_dict().items():
            key_clean = str(k).strip()
            raw_dict[key_clean] = "" if pd.isna(v) else v

        code_val = str(raw_dict.get("code", "")).strip()
        title_val = str(raw_dict.get("title", "")).strip()
        if not code_val or not title_val:
            skipped += 1
            continue

        raw_dict["highlights"] = [
            x.strip() for x in str(raw_dict.get("highlights", "")).split("|") if x.strip()
        ]
        raw_dict["checklist"] = [
            {"text": x.strip()} for x in str(raw_dict.get("checklist", "")).split("|") if x.strip()
        ]
        raw_dict["keywords"] = [
            x.strip() for x in str(raw_dict.get("keywords", "")).split("|") if x.strip()
        ]
        parsed_regs.append(normalize_regulation(raw_dict))
    return parsed_regs, skipped


def render_page_header(kicker: str, title: str, lead: str) -> None:
    st.markdown(
        f"""
        <div class="gil-page-kicker">{esc(kicker)}</div>
        <h1 class="gil-page-h1">{esc(title)}</h1>
        <p class="gil-page-lead">{lead}</p>
        """,
        unsafe_allow_html=True,
    )


def render_disclaimer() -> None:
    st.markdown(
        '<div class="gil-disclaimer">'
        "Lưu ý: Thông tin tổng hợp và công cụ ước tính trên Kế toán Gil phục vụ mục đích tra cứu nhanh và tham khảo nghiệp vụ; "
        "vui lòng đối chiếu toàn văn bản quy phạm pháp luật gốc khi áp dụng quyết toán hoặc giải trình cơ quan thuế."
        "</div>",
        unsafe_allow_html=True,
    )


# =========================================================================
# 4. SIDEBAR
# =========================================================================
with st.sidebar:
    st.markdown(
        """
        <div class="gil-brand">
          <div class="gil-mark">GIL</div>
          <div>
            <div class="gil-title">Kế toán Gil</div>
            <div class="gil-sub">Cổng văn bản kế toán &amp; thuế</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    nav_page = st.radio(
        "Danh mục",
        [
            "Văn bản pháp luật",
            "Đối chiếu Cũ – Mới",
            "Lịch thuế & Hiệu lực",
            "Kiểm soát & Công cụ",
            "Tra cứu nghiệp vụ",
            "Nguồn tin tự động",
            "Quản trị dữ liệu",
            "Hồ sơ đã lưu",
        ],
        label_visibility="collapsed",
    )

    st.divider()
    st.caption("Chuyển nhanh hồ sơ mẫu")
    for preset_name, preset_data in PROFILE_PRESETS.items():
        if st.button(preset_name, key=f"preset_{preset_name}", use_container_width=True):
            st.session_state.profile = dict(preset_data)
            storage.save_state("profile", st.session_state.profile)
            st.rerun()

    with st.expander("Tùy chỉnh hồ sơ đơn vị", expanded=False):
        with st.form("profile_form"):
            c_name = st.text_input("Tên đơn vị", value=st.session_state.profile["companyName"])
            b_type = st.selectbox(
                "Lĩnh vực chính",
                options=list(BUSINESS_TYPE_LABELS.keys()),
                format_func=lambda k: BUSINESS_TYPE_LABELS[k],
                index=list(BUSINESS_TYPE_LABELS.keys()).index(st.session_state.profile["businessType"]),
            )
            r_tier = st.selectbox(
                "Quy mô doanh thu",
                options=list(REVENUE_LABELS.keys()),
                format_func=lambda k: REVENUE_LABELS[k],
                index=list(REVENUE_LABELS.keys()).index(st.session_state.profile["revenueTier"]),
            )
            regime = st.selectbox(
                "Chế độ kế toán",
                options=list(REGIME_LABELS.keys()),
                format_func=lambda k: REGIME_LABELS[k],
                index=list(REGIME_LABELS.keys()).index(st.session_state.profile["regime"]),
            )
            if st.form_submit_button("Cập nhật hồ sơ", use_container_width=True):
                st.session_state.profile = {
                    "companyName": c_name.strip() or "Đơn vị mặc định",
                    "businessType": b_type,
                    "revenueTier": r_tier,
                    "regime": regime,
                }
                storage.save_state("profile", st.session_state.profile)
                st.success("Đã lưu cấu hình đơn vị.")
                st.rerun()

    with st.expander("Thiết lập API mở rộng (Tùy chọn)", expanded=False):
        st.caption("Không bắt buộc. Nhập Gemini API Key nếu muốn bật phân tích sâu và bóc tách PDF tự động.")
        key_val = st.text_input(
            "API Key",
            value=st.session_state.get("gemini_api_key", ""),
            type="password",
            placeholder="AIza...",
        )
        st.session_state["gemini_api_key"] = key_val
        if get_api_key():
            st.caption("Chế độ: Đã nhập khóa API.")
        else:
            st.caption("Chế độ: Vận hành nội bộ (không cần API).")

    st.divider()
    st.download_button(
        label="Xuất danh mục kiểm soát (CSV)",
        data=build_csv_bytes(),
        file_name="KeToanGil_KiemSoatTuanThu.csv",
        mime="text/csv",
        use_container_width=True,
    )


# =========================================================================
# 5. VIEWS
# =========================================================================
regs = st.session_state.regulations
profile = st.session_state.profile
all_tasks = get_all_tasks()
done_tasks = sum(1 for t in all_tasks if st.session_state.checked_tasks.get(t["id"]))
matching_count = sum(1 for r in regs if is_matching_profile(r, profile))
distinct_cats = len({r.get("category") for r in regs if r.get("category")})
pct_done = round(done_tasks / len(all_tasks) * 100) if all_tasks else 0

if nav_page == "Văn bản pháp luật":
    render_page_header(
        "Cập nhật pháp chế",
        "Kho văn bản kế toán & thuế",
        f"Đang áp dụng bộ lọc cho <strong>{esc(profile['companyName'])}</strong> "
        f"({esc(BUSINESS_TYPE_LABELS[profile['businessType']])} · "
        f"{esc(REVENUE_LABELS[profile['revenueTier']])} · "
        f"{esc(REGIME_LABELS[profile['regime']])}).",
    )

    st.markdown(
        f"""
        <div class="gil-kpi-grid">
          <div class="gil-kpi">
            <div class="gil-kpi-label">Tổng văn bản</div>
            <div class="gil-kpi-val">{len(regs)}</div>
            <div class="gil-kpi-sub">{distinct_cats} nhóm sắc luật</div>
          </div>
          <div class="gil-kpi">
            <div class="gil-kpi-label">Khớp hồ sơ đơn vị</div>
            <div class="gil-kpi-val">{matching_count}/{len(regs)}</div>
            <div class="gil-kpi-sub">{esc(REGIME_LABELS[profile['regime']])}</div>
          </div>
          <div class="gil-kpi">
            <div class="gil-kpi-label">Tiến độ tuân thủ</div>
            <div class="gil-kpi-val">{pct_done}%</div>
            <div class="gil-kpi-sub">{done_tasks}/{len(all_tasks)} hạng mục</div>
          </div>
          <div class="gil-kpi">
            <div class="gil-kpi-label">Hồ sơ đã lưu</div>
            <div class="gil-kpi-val">{len(st.session_state.bookmarks)}</div>
            <div class="gil-kpi-sub">Đánh dấu theo dõi</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    f1, f2, f3, f4 = st.columns([2.1, 1.2, 1.1, 1.0])
    search_q = f1.text_input(
        "Tìm văn bản",
        placeholder="Tìm có dấu hoặc không dấu (VD: 99/2025, hoa don 5 trieu, lai vay, bhxh...)",
        label_visibility="collapsed",
    )
    cat_filter = f2.selectbox(
        "Lĩnh vực",
        options=list(CATEGORY_LABELS.keys()),
        format_func=lambda k: CATEGORY_LABELS[k],
        label_visibility="collapsed",
    )
    status_filter = f3.selectbox(
        "Hiệu lực",
        options=["all", "active", "upcoming"],
        format_func=lambda k: {
            "all": "Mọi trạng thái hiệu lực",
            "active": "Đang có hiệu lực",
            "upcoming": "Sắp có hiệu lực",
        }[k],
        label_visibility="collapsed",
    )
    ref_date = f4.date_input("Mốc thời gian", value=date.today(), label_visibility="collapsed")
    only_col, sync_col = st.columns([3.2, 1.3])
    only_match = only_col.checkbox("Chỉ hiện văn bản tác động trực tiếp đến hồ sơ đơn vị", value=False)
    if sync_col.button("Đồng bộ văn bản mới (RSS)", type="primary", use_container_width=True):
        with st.spinner("Đang quét các nguồn RSS Chính phủ và lọc trùng..."):
            updated_regs, added_n, sync_errs = sync_all_feeds_into_regulations(st.session_state.regulations)
            if added_n > 0:
                st.session_state.regulations = updated_regs
                persist_regulations()
                st.success(f"Đã tự động nạp thêm {added_n} văn bản/chính sách mới vào kho.")
                st.rerun()
            elif sync_errs:
                st.warning(f"Chưa đồng bộ được một số nguồn: {sync_errs[0]}")
            else:
                st.info("Kho văn bản đã ở trạng thái mới nhất, chưa có văn bản mới cần bổ sung.")

    filtered = []
    for reg in regs:
        if cat_filter != "all" and reg.get("category") != cat_filter:
            continue
        if only_match and not is_matching_profile(reg, profile):
            continue
        st_code, st_label = get_effective_status(reg.get("effectiveDate"), as_of=ref_date)
        if status_filter != "all" and st_code != status_filter:
            continue
        if not regulation_matches_query(reg, search_q):
            continue
        filtered.append((reg, st_code, st_label))

    st.caption(f"Hiển thị **{len(filtered)}/{len(regs)}** văn bản tại mốc thời gian **{ref_date.strftime('%d/%m/%Y')}**.")

    if not filtered:
        st.info("Không có văn bản nào phù hợp với điều kiện lọc hiện tại.")
    else:
        for reg, st_code, st_label in filtered:
            matched = is_matching_profile(reg, profile)
            is_saved = reg["id"] in st.session_state.bookmarks
            impact_cls = "gil-tag-high" if reg.get("impactLevel") == "Rất cao" else "gil-tag"
            status_cls = "gil-tag-upcoming" if st_code == "upcoming" else "gil-tag"
            match_html = '<span class="gil-tag-match">Tác động trực tiếp</span>' if matched else ""
            auto_html = '<span class="gil-tag">Tự động cập nhật</span>' if reg.get("isAutoSynced") else ""

            st.markdown(
                f"""
                <div class="gil-card">
                  <div class="gil-meta-row">
                    <span class="gil-code">{esc(reg['code'])}</span>
                    <span class="gil-tag">{esc(reg['categoryLabel'])}</span>
                    <span class="{impact_cls}">Mức độ: {esc(reg['impactLevel'])}</span>
                    <span class="{status_cls}">{esc(st_label)}</span>
                    {match_html}
                    {auto_html}
                  </div>
                  <div class="gil-doc-title">{esc(reg['title'])}</div>
                  <div class="gil-doc-dates">
                    Cơ quan ban hành: <strong>{esc(reg['issuer'])}</strong> &nbsp;·&nbsp;
                    Ngày ban hành: <strong>{esc(reg['issueDate'])}</strong> &nbsp;·&nbsp;
                    Hiệu lực: <strong>{esc(reg['effectiveDate'])}</strong>
                  </div>
                  <p class="gil-doc-summary">{esc(reg['summary'])}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

            col_exp, col_act = st.columns([5, 1])
            with col_exp:
                with st.expander(f"Chi tiết điểm mới & lưu ý hạch toán ({reg['code']})"):
                    if reg.get("replaces"):
                        st.caption(f"Thay thế / Sửa đổi: {reg['replaces']}")
                    src_url = sanitize_link(reg.get("sourceUrl"))
                    if src_url:
                        st.markdown(f"[Mở bài viết / văn bản nguồn]({src_url})")
                    for h in reg.get("highlights", []):
                        st.markdown(f"- {h}")
                    if reg.get("accountingTip"):
                        st.markdown(
                            f'<div class="gil-note-box"><strong>Lưu ý thực hành:</strong> {esc(reg["accountingTip"])}</div>',
                            unsafe_allow_html=True,
                        )
            with col_act:
                if st.button("Đã lưu" if is_saved else "Lưu hồ sơ", key=f"bm_{reg['id']}", use_container_width=True):
                    if is_saved:
                        st.session_state.bookmarks.remove(reg["id"])
                    else:
                        st.session_state.bookmarks.append(reg["id"])
                    storage.save_state("bookmarks", st.session_state.bookmarks)
                    st.rerun()

elif nav_page == "Đối chiếu Cũ – Mới":
    render_page_header(
        "Phân tích thay đổi",
        "Đối chiếu quy định Cũ – Mới & Ánh xạ TT 99/2025",
        "So sánh song song các điều khoản trọng yếu bị sửa đổi, bổ sung hoặc thay thế và tra nhanh bảng ánh xạ TT 200 → TT 99/2025.",
    )

    tab_diff, tab_map = st.tabs(["Đối chiếu điều khoản Cũ – Mới", "Bảng ánh xạ TT 200 → TT 99/2025"])

    with tab_diff:
        diff_regs = [r for r in regs if r.get("diffs")]
        if not diff_regs:
            st.info("Chưa có dữ liệu đối chiếu.")
        else:
            reg_map = {r["id"]: r for r in diff_regs}
            selected_id = st.selectbox(
                "Chọn văn bản cần đối chiếu",
                options=[r["id"] for r in diff_regs],
                format_func=lambda rid: f"{reg_map[rid]['code']} — {reg_map[rid]['categoryLabel']} ({reg_map[rid]['title']})",
            )
            selected = reg_map[selected_id]
            st.caption(
                f"Thay thế / Sửa đổi: {selected.get('replaces', 'Quy định cũ')} · "
                f"Hiệu lực từ {selected['effectiveDate']}"
            )

            for idx, d in enumerate(selected["diffs"], start=1):
                st.markdown(
                    f"""
                    <div class="gil-diff-wrap">
                      <div class="gil-diff-head">
                        <span class="gil-diff-topic">{idx}. {esc(d.get('topic', ''))}</span>
                        <span class="gil-diff-cite">{esc(d.get('citation', ''))}</span>
                      </div>
                      <div class="gil-diff-cols">
                        <div class="gil-diff-old">
                          <div class="gil-diff-lbl gil-diff-lbl-old">Quy định trước đây</div>
                          <p class="gil-diff-txt">{esc(d.get('oldRule', ''))}</p>
                        </div>
                        <div class="gil-diff-new">
                          <div class="gil-diff-lbl gil-diff-lbl-new">Quy định mới áp dụng</div>
                          <p class="gil-diff-txt">{esc(d.get('newRule', ''))}</p>
                        </div>
                      </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            if selected.get("accountingTip"):
                st.markdown(
                    f'<div class="gil-note-box"><strong>Khuyến nghị triển khai:</strong> {esc(selected["accountingTip"])}</div>',
                    unsafe_allow_html=True,
                )

    with tab_map:
        st.caption("Tra cứu nhanh các thay đổi trọng tâm khi chuyển đổi từ Thông tư 200/2014/TT-BTC sang Thông tư 99/2025/TT-BTC.")
        map_q = st.text_input(
            "Tìm trong bảng ánh xạ",
            placeholder="Nhập không dấu (VD: 215, 82112, 134, quy che, ngoai te...)",
            label_visibility="collapsed",
        )
        map_q_norm = strip_accents(map_q)
        rows = [
            m
            for m in TT200_TO_TT99_MAPPING
            if not map_q_norm
            or map_q_norm in strip_accents(f"{m['group']} {m['tt200']} {m['tt99']} {m['note']}")
        ]
        if not rows:
            st.info("Không tìm thấy mục ánh xạ phù hợp.")
        else:
            st.dataframe(
                pd.DataFrame(rows).rename(
                    columns={
                        "group": "Nhóm nội dung",
                        "tt200": "Thông tư 200/2014/TT-BTC",
                        "tt99": "Thông tư 99/2025/TT-BTC",
                        "note": "Lưu ý chuyển đổi",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )

elif nav_page == "Lịch thuế & Hiệu lực":
    render_page_header(
        "Kế hoạch tuân thủ",
        "Lịch nghĩa vụ thuế & Dòng thời gian hiệu lực",
        f"Tự động tổng hợp hạn nộp tờ khai, BHXH trong 120 ngày tới cho <strong>{esc(profile['companyName'])}</strong> "
        f"({esc(REVENUE_LABELS[profile['revenueTier']])}) và mốc hiệu lực văn bản.",
    )

    tab_cal, tab_timeline = st.tabs(["Lịch thuế & BHXH sắp tới", "Dòng thời gian hiệu lực văn bản"])

    with tab_cal:
        cal_events = generate_tax_calendar(ref_date=date.today(), revenue_tier=profile["revenueTier"])
        ics_bytes = build_tax_calendar_ics(cal_events, company_name=profile["companyName"])
        st.download_button(
            "Tải lịch thuế về máy (.ics — Google Calendar / Outlook)",
            data=ics_bytes,
            file_name="KeToanGil_LichThue.ics",
            mime="text/calendar",
            type="primary",
        )
        for ev in cal_events:
            d_left = ev["days_left"]
            badge_cls = "gil-tag-high" if d_left <= 7 else ("gil-tag-upcoming" if d_left <= 21 else "gil-tag")
            left_txt = "Hôm nay" if d_left == 0 else f"Còn {d_left} ngày"
            st.markdown(
                f"""
                <div class="gil-card">
                  <div class="gil-meta-row">
                    <span class="gil-code">{ev['date'].strftime('%d/%m/%Y')}</span>
                    <span class="gil-tag">{esc(ev['category'])}</span>
                    <span class="{badge_cls}">{left_txt}</span>
                  </div>
                  <div class="gil-doc-title">{esc(ev['title'])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with tab_timeline:
        dated_regs = []
        for r in regs:
            eff_d = parse_vn_date(r.get("effectiveDate"))
            st_code, st_label = get_effective_status(r.get("effectiveDate"))
            dated_regs.append((eff_d or date(1900, 1, 1), st_code, st_label, r))
        dated_regs.sort(key=lambda x: x[0], reverse=True)

        for eff_d, st_code, st_label, r in dated_regs:
            badge_cls = "gil-tag-upcoming" if st_code == "upcoming" else "gil-tag"
            st.markdown(
                f"""
                <div class="gil-card">
                  <div class="gil-meta-row">
                    <span class="gil-code">{esc(r['effectiveDate'])}</span>
                    <span class="gil-code">{esc(r['code'])}</span>
                    <span class="gil-tag">{esc(r['categoryLabel'])}</span>
                    <span class="{badge_cls}">{esc(st_label)}</span>
                  </div>
                  <div class="gil-doc-title">{esc(r['title'])}</div>
                  <p class="gil-doc-summary">{esc(r['summary'])}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

elif nav_page == "Kiểm soát & Công cụ":
    render_page_header(
        "Thực thi tuân thủ",
        "Danh mục kiểm soát & Bộ 6 công cụ rà soát",
        "Tính nhanh TNDN, GTGT, Thuế nhà thầu, Tiền chậm nộp, TNCN & BHXH, Trần lãi vay 30% EBITDA và theo dõi tiến độ chuyển đổi.",
    )

    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.subheader("1. Xác định thuế suất TNDN")
            st.caption("Căn cứ Luật Thuế TNDN số 67/2025/QH15")
            default_rev = REVENUE_DEFAULTS_BILLION.get(profile["revenueTier"], 12.0)
            rev = st.number_input("Tổng doanh thu năm (tỷ đồng)", min_value=0.0, value=default_rev, step=0.5)
            inc = st.number_input("Thu nhập tính thuế (triệu đồng)", min_value=0.0, value=800.0, step=10.0)
            has_related = st.checkbox(
                "Là công ty con / có quan hệ liên kết với DN không đáp ứng điều kiện SME",
                value=False,
            )
            cit_res = calc_cit(rev, inc, has_disqualifying_related_party=has_related)
            st.markdown(
                f'<div class="gil-res-ok"><strong>Thuế suất áp dụng: {cit_res["rate"]}%</strong> ({esc(cit_res["tier"])})<br/>'
                f'Số thuế TNDN tạm tính: <strong>{cit_res["tax_million"]:,.1f} triệu đồng</strong></div>',
                unsafe_allow_html=True,
            )

    with c2:
        with st.container(border=True):
            st.subheader("2. Kiểm tra điều kiện khấu trừ GTGT")
            st.caption("Căn cứ Điều 26 Nghị định 181/2025/NĐ-CP")
            vat_amt = st.number_input("Giá trị hóa đơn gồm VAT (triệu đồng)", min_value=0.0, value=6.5, step=0.5)
            same_day_amt = st.number_input(
                "Tổng mua cùng ngày cùng NCC (triệu đồng, để 0 nếu chỉ có 1 hóa đơn)",
                min_value=0.0,
                value=0.0,
                step=0.5,
            )
            method = st.selectbox(
                "Phương thức thanh toán",
                [
                    "Chuyển khoản ngân hàng",
                    "Thẻ ngân hàng / Ví điện tử",
                    "Bù trừ công nợ có biên bản đối chiếu",
                    "Thanh toán tiền mặt",
                    "Nộp tiền mặt vào tài khoản bên bán",
                ],
            )
            vat_res = check_vat_deduction(vat_amt, method, same_day_total_million=same_day_amt)
            box_cls = "gil-res-ok" if vat_res["eligible"] else "gil-res-err"
            st.markdown(
                f'<div class="{box_cls}"><strong>{esc(vat_res["title"])}</strong> {esc(vat_res["detail"])}</div>',
                unsafe_allow_html=True,
            )

    c3, c4 = st.columns(2)
    with c3:
        with st.container(border=True):
            st.subheader("3. Tính thuế Nhà thầu nước ngoài (FCT)")
            st.caption("Căn cứ Thông tư 103/2014/TT-BTC (phương pháp trực tiếp)")
            fct_val = st.number_input("Giá trị hợp đồng (triệu đồng)", min_value=0.0, value=100.0, step=5.0)
            fct_type = st.selectbox(
                "Loại giá hợp đồng",
                [
                    "Net (bên VN chịu cả GTGT & TNDN)",
                    "Gross (giá đã gồm thuế nhà thầu)",
                ],
            )
            fct_ind = st.selectbox("Nhóm ngành nghề / dịch vụ", list(FCT_INDUSTRY_RATES.keys()))
            fct_res = calc_fct(fct_val, fct_type, fct_ind)
            st.markdown(
                f'<div class="gil-res-ok">'
                f'Thuế TNDN ({fct_res["cit_rate"]:.0f}%): <strong>{fct_res["cit_tax"]:,.2f} trđ</strong> '
                f'(DT tính thuế: {fct_res["cit_revenue"]:,.2f} trđ)<br/>'
                f'Thuế GTGT ({fct_res["vat_rate"]:.0f}%): <strong>{fct_res["vat_tax"]:,.2f} trđ</strong> '
                f'(DT tính thuế: {fct_res["vat_revenue"]:,.2f} trđ)<br/>'
                f'<strong>Tổng thuế nhà thầu phải nộp: {fct_res["total_tax"]:,.2f} triệu đồng</strong></div>',
                unsafe_allow_html=True,
            )

    with c4:
        with st.container(border=True):
            st.subheader("4. Tiền chậm nộp & Khung phạt tờ khai")
            st.caption("Căn cứ Luật QLT & Điều 13 Nghị định 125/2020/NĐ-CP")
            tax_due = st.number_input("Số tiền thuế chậm nộp (triệu đồng)", min_value=0.0, value=50.0, step=5.0)
            days_late = st.number_input("Số ngày chậm nộp", min_value=0, value=15, step=1)
            has_tax = st.checkbox("Có phát sinh số thuế phải nộp", value=True)
            pen_res = calc_late_payment_and_penalty(tax_due, int(days_late), has_tax_payable=has_tax)
            pen_cls = "gil-res-ok" if days_late == 0 else "gil-res-err"
            st.markdown(
                f'<div class="{pen_cls}">'
                f'Tiền chậm nộp (0.03%/ngày): <strong>{pen_res["late_interest_million"]:,.3f} triệu đồng</strong><br/>'
                f'Khung phạt chậm nộp tờ khai: {esc(pen_res["penalty_range"])}</div>',
                unsafe_allow_html=True,
            )

    c5, c6 = st.columns(2)
    with c5:
        with st.container(border=True):
            st.subheader("5. Tính thuế TNCN & BHXH (Gross → Net)")
            st.caption("Căn cứ TT 111/2013/TT-BTC & Luật BHXH 41/2024/QH15")
            p_gross = st.number_input("Thu nhập Gross/tháng (triệu đồng)", min_value=0.0, value=25.0, step=1.0)
            p_dep = st.number_input("Số người phụ thuộc", min_value=0, value=1, step=1)
            p_exempt = st.number_input("Phụ cấp miễn thuế (ăn ca, điện thoại... — trđ)", min_value=0.0, value=1.0, step=0.2)
            pit_res = calc_pit_and_insurance(p_gross, dependents=int(p_dep), exempt_allowance_million=p_exempt)
            st.markdown(
                f'<div class="gil-res-ok">'
                f'BHXH/BHYT/BHTN (NLĐ 10.5%): <strong>{pit_res["emp_insurance"]:,.2f} trđ</strong> '
                f'(DN đóng: {pit_res["er_insurance"]:,.2f} trđ)<br/>'
                f'Thu nhập tính thuế: <strong>{pit_res["taxable_income"]:,.2f} trđ</strong> · '
                f'Thuế TNCN: <strong>{pit_res["pit_tax"]:,.2f} trđ</strong><br/>'
                f'<strong>Lương Net thực lĩnh: {pit_res["net_million"]:,.2f} triệu đồng</strong></div>',
                unsafe_allow_html=True,
            )

    with c6:
        with st.container(border=True):
            st.subheader("6. Trần chi phí lãi vay 30% EBITDA")
            st.caption("Căn cứ NĐ 132/2020 & điểm mới NĐ 20/2025/NĐ-CP")
            eb_profit = st.number_input("Lợi nhuận thuần trước thuế (triệu đồng)", value=1500.0, step=100.0)
            eb_int = st.number_input("Chi phí lãi vay thuần trong kỳ (triệu đồng)", min_value=0.0, value=900.0, step=50.0)
            eb_dep = st.number_input("Chi phí khấu hao trong kỳ (triệu đồng)", min_value=0.0, value=400.0, step=50.0)
            only_bank = st.checkbox(
                "Chỉ vay ngân hàng thương mại thông thường (không có quan hệ liên kết khác)",
                value=False,
            )
            eb_res = calc_ebitda_interest_cap(eb_profit, eb_int, eb_dep, only_commercial_bank_loan=only_bank)
            eb_cls = "gil-res-ok" if eb_res["non_deductible"] == 0 else "gil-res-err"
            st.markdown(
                f'<div class="{eb_cls}">'
                f'EBITDA: <strong>{eb_res["ebitda"]:,.1f} trđ</strong> · '
                f'Trần 30%: <strong>{eb_res["cap_30pct"]:,.1f} trđ</strong><br/>'
                f'Lãi vay được trừ: <strong>{eb_res["deductible"]:,.1f} trđ</strong> · '
                f'Không được trừ (kết chuyển): <strong>{eb_res["non_deductible"]:,.1f} trđ</strong><br/>'
                f'{esc(eb_res["note"])}</div>',
                unsafe_allow_html=True,
            )

    st.divider()
    st.subheader("Danh mục công việc tuân thủ")
    st.progress(pct_done / 100, text=f"Đã hoàn tất {done_tasks}/{len(all_tasks)} hạng mục ({pct_done}%)")

    with st.form("add_task_form", clear_on_submit=True):
        tc1, tc2 = st.columns([4.5, 1])
        new_task_txt = tc1.text_input(
            "Hạng mục nội bộ",
            placeholder="Thêm đầu việc riêng cho đơn vị (VD: Chuẩn hóa CCCD 12 số trên bảng lương)...",
            label_visibility="collapsed",
        )
        if tc2.form_submit_button("Thêm hạng mục", use_container_width=True) and new_task_txt.strip():
            st.session_state.custom_tasks.append(
                {"id": f"custom-{uuid.uuid4().hex[:10]}", "regCode": "Nội bộ", "text": new_task_txt.strip()}
            )
            storage.save_state("custom_tasks", st.session_state.custom_tasks)
            st.rerun()

    for t in all_tasks:
        c_chk, c_del = st.columns([10, 1])
        chk_key = f"chk_{t['id']}"
        c_chk.checkbox(
            f"[{t['regCode']}]  {t['text']}",
            value=bool(st.session_state.checked_tasks.get(t["id"])),
            key=chk_key,
            on_change=on_toggle_task,
            args=(t["id"], chk_key),
        )
        if t["isCustom"] and c_del.button("Xóa", key=f"del_{t['id']}"):
            st.session_state.custom_tasks = [x for x in st.session_state.custom_tasks if x["id"] != t["id"]]
            st.session_state.checked_tasks.pop(t["id"], None)
            storage.save_state("custom_tasks", st.session_state.custom_tasks)
            storage.save_state("checked_tasks", st.session_state.checked_tasks)
            st.rerun()

elif nav_page == "Tra cứu nghiệp vụ":
    mode_lbl = "Chế độ phân tích mở rộng (API)" if get_api_key() else "Chế độ tra cứu kho nội bộ (không dấu)"
    render_page_header(
        "Hỏi đáp pháp chế",
        "Tra cứu tình huống nghiệp vụ",
        f"Trạng thái hiện tại: <strong>{mode_lbl}</strong>. Câu trả lời luôn kèm dẫn chiếu số hiệu văn bản và lưu ý thực hành.",
    )

    quick_questions = [
        "Vay ngân hàng có còn bị coi là giao dịch liên kết theo NĐ 20/2025 không?",
        "Hóa đơn 6 triệu trả tiền mặt có được khấu trừ thuế GTGT không?",
        "Giám đốc không hưởng lương có phải đóng BHXH theo Luật 41/2024 không?",
        "Sàn TMĐT khấu trừ nộp thuế thay cho hộ kinh doanh từ khi nào?",
    ]
    q_cols = st.columns(2)
    for i, qq in enumerate(quick_questions):
        if q_cols[i % 2].button(qq, key=f"qq_{i}", use_container_width=True):
            st.session_state.chat_messages.append({"role": "user", "text": qq})
            with st.spinner("Đang đối chiếu văn bản..."):
                ans, cits, mode = answer_question_with_ai(qq, regs, get_api_key())
            st.session_state.chat_messages.append({"role": "assistant", "text": ans, "citations": cits, "mode": mode})
            st.rerun()

    for msg in st.session_state.chat_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["text"])
            if msg.get("citations"):
                codes = [r["code"] for r in regs if r["id"] in msg["citations"]]
                if codes:
                    st.caption(f"Căn cứ dẫn chiếu ({msg.get('mode', '')}): " + " · ".join(codes))

    user_q = st.chat_input("Nhập câu hỏi nghiệp vụ (có dấu hoặc không dấu)...")
    if user_q:
        st.session_state.chat_messages.append({"role": "user", "text": user_q})
        with st.spinner("Đang đối chiếu văn bản..."):
            ans, cits, mode = answer_question_with_ai(user_q, regs, get_api_key())
        st.session_state.chat_messages.append({"role": "assistant", "text": ans, "citations": cits, "mode": mode})
        st.rerun()

elif nav_page == "Nguồn tin tự động":
    render_page_header(
        "Đồng bộ chính sách",
        "Nguồn tin văn bản tự động (RSS)",
        "Cập nhật trực tiếp tin chính sách mới từ Cổng Thông tin Chính phủ hoặc nguồn RSS công khai hợp lệ.",
    )

    col_src, col_opt = st.columns([2.2, 1])
    feed_choice = col_src.selectbox(
        "Nguồn dữ liệu RSS",
        options=[f["url"] for f in DEFAULT_FEEDS] + ["custom"],
        format_func=lambda u: next((f["name"] for f in DEFAULT_FEEDS if f["url"] == u), "Đường dẫn RSS tùy chỉnh..."),
    )
    rss_url = feed_choice
    if feed_choice == "custom":
        rss_url = st.text_input("Đường dẫn RSS", placeholder="https://.../rss/...")
    only_acct = col_opt.checkbox("Lọc tin Kế toán / Thuế / BHXH", value=True)

    b_sync1, b_sync2 = st.columns([1.4, 1.8])
    if b_sync1.button("Tải danh sách tin để xem", use_container_width=True):
        if not rss_url or not rss_url.startswith(("http://", "https://")):
            st.warning("Vui lòng nhập đường dẫn RSS hợp lệ bắt đầu bằng https://")
        else:
            with st.spinner("Đang tải danh sách từ nguồn RSS..."):
                articles, err = fetch_rss_articles(rss_url, only_accounting=only_acct, limit=15)
            if err:
                st.error(err)
            else:
                st.session_state.rss_cache = articles
                st.success(f"Đã tải {len(articles)} bản tin phù hợp.")

    if b_sync2.button("Tự động đồng bộ TẤT CẢ nguồn vào kho", type="primary", use_container_width=True):
        with st.spinner("Đang quét tất cả nguồn RSS Chính phủ, tách số hiệu và lọc trùng..."):
            updated_regs, added_n, sync_errs = sync_all_feeds_into_regulations(st.session_state.regulations)
            if added_n > 0:
                st.session_state.regulations = updated_regs
                persist_regulations()
                st.success(f"Đã tự động nạp thêm {added_n} hồ sơ mới vào kho Kế toán Gil.")
            elif sync_errs:
                st.error(f"Lỗi khi đồng bộ: {sync_errs[0]}")
            else:
                st.info("Kho văn bản đã cập nhật đủ các tin mới nhất.")

    for idx, art in enumerate(st.session_state.rss_cache):
        st.markdown(
            f"""
            <div class="gil-card">
              <div class="gil-doc-title">{esc(art['title'])}</div>
              <div class="gil-doc-dates">Ngày đăng: <strong>{esc(art.get('published', 'Mới cập nhật'))}</strong></div>
              <p class="gil-doc-summary">{esc(art.get('summary', ''))}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        c_link, c_save = st.columns([3, 1.5])
        safe_link = sanitize_link(art.get("link"))
        if safe_link:
            c_link.markdown(f"[Xem văn bản nguồn]({safe_link})")
        if c_save.button("Lưu nhanh vào kho", key=f"rss_save_{idx}", use_container_width=True):
            api_key = get_api_key()
            if api_key:
                with st.spinner("Đang chuẩn hóa hồ sơ văn bản..."):
                    try:
                        raw_doc = summarize_text_to_regulation(
                            f"{art['title']}\n\n{art['summary']}",
                            api_key=api_key,
                            source_hint=safe_link or "RSS",
                        )
                        new_reg = normalize_regulation(raw_doc)
                    except Exception as exc:
                        st.error(f"Không thể chuẩn hóa bằng API: {exc}")
                        new_reg = None
            else:
                new_reg = article_to_regulation(art, feed_name="RSS Chính phủ")
            if new_reg:
                st.session_state.regulations.insert(0, new_reg)
                persist_regulations()
                st.success(f"Đã thêm {new_reg['code']} vào kho Kế toán Gil.")

elif nav_page == "Quản trị dữ liệu":
    render_page_header(
        "Mở rộng kho luật",
        "Quản trị & Nạp văn bản mới",
        "Bổ sung thông tư, nghị định bằng bảng tính Excel/CSV, nhập trực tiếp, file PDF hoặc chỉnh sửa/khôi phục kho dữ liệu.",
    )

    tab_manual, tab_excel, tab_pdf, tab_manage = st.tabs(
        ["Nhập trực tiếp", "Import từ Excel / CSV", "Nạp từ file PDF", "Sửa / Xóa & Khôi phục"]
    )

    with tab_manual:
        with st.form("manual_add_form", clear_on_submit=True):
            m1, m2 = st.columns(2)
            m_code = m1.text_input("Số hiệu văn bản *", placeholder="VD: 15/2026/TT-BTC")
            m_issuer = m2.text_input("Cơ quan ban hành", value="Bộ Tài chính")
            m_title = st.text_input("Trích yếu / Tiêu đề *", placeholder="VD: Thông tư hướng dẫn...")
            m3, m4, m5 = st.columns(3)
            m_cat = m3.selectbox(
                "Lĩnh vực",
                options=[k for k in CATEGORY_LABELS if k != "all"],
                format_func=lambda k: CATEGORY_LABELS[k],
            )
            m_eff = m4.text_input("Ngày hiệu lực", placeholder="DD/MM/YYYY")
            m_imp = m5.selectbox("Mức độ tác động", ["Rất cao", "Cao", "Trung bình"])
            m_sum = st.text_area("Tóm tắt nội dung *")
            m_hi = st.text_area("Các điểm mới trọng yếu (mỗi dòng 1 ý)")
            m_tip = st.text_input("Lưu ý hạch toán / tuân thủ")
            m_chk = st.text_area("Hạng mục kiểm soát (mỗi dòng 1 việc)")

            if st.form_submit_button("Lưu vào kho văn bản", type="primary"):
                if not m_code.strip() or not m_title.strip() or not m_sum.strip():
                    st.warning("Vui lòng nhập đầy đủ Số hiệu, Tiêu đề và Tóm tắt nội dung.")
                elif storage.code_exists(m_code):
                    st.warning(f"Số hiệu `{m_code.strip()}` đã tồn tại trong kho. Vui lòng dùng tab Sửa / Xóa để cập nhật.")
                else:
                    new_reg = normalize_regulation(
                        {
                            "code": m_code,
                            "title": m_title,
                            "issuer": m_issuer,
                            "category": m_cat,
                            "issueDate": date.today().strftime("%d/%m/%Y"),
                            "effectiveDate": m_eff or "Đang cập nhật",
                            "impactLevel": m_imp,
                            "summary": m_sum,
                            "highlights": [x.strip() for x in m_hi.splitlines() if x.strip()],
                            "accountingTip": m_tip,
                            "checklist": [{"text": x.strip()} for x in m_chk.splitlines() if x.strip()],
                            "keywords": [m_code.lower(), m_cat],
                        }
                    )
                    st.session_state.regulations.insert(0, new_reg)
                    persist_regulations()
                    st.success(f"Đã thêm {new_reg['code']} vào kho Kế toán Gil.")

    with tab_excel:
        st.caption("Nạp hàng loạt nhiều văn bản từ tệp Excel (.xlsx) hoặc CSV. Các mục danh sách ngăn cách bằng dấu `|`.")
        st.download_button(
            "Tải tệp mẫu nhập liệu (CSV)",
            data=build_import_template_csv(),
            file_name="KeToanGil_MauNhapLieu.csv",
            mime="text/csv",
        )
        uploaded_sheet = st.file_uploader("Chọn tệp Excel hoặc CSV", type=["xlsx", "csv"])
        if uploaded_sheet is not None:
            try:
                is_csv = uploaded_sheet.name.lower().endswith(".csv")
                df = pd.read_csv(uploaded_sheet) if is_csv else pd.read_excel(uploaded_sheet)
                st.dataframe(df.head(10), use_container_width=True)
                skip_dup = st.checkbox("Bỏ qua các văn bản đã trùng số hiệu trong kho", value=True)
                if st.button("Nạp dữ liệu vào kho", type="primary"):
                    parsed_regs, skipped_empty = parse_sheet_rows_to_regulations(df)
                    existing_codes = {r["code"].strip().lower() for r in st.session_state.regulations}
                    added = 0
                    skipped_dup = 0
                    for new_reg in parsed_regs:
                        code_key = new_reg["code"].strip().lower()
                        if skip_dup and code_key in existing_codes:
                            skipped_dup += 1
                            continue
                        st.session_state.regulations.insert(0, new_reg)
                        existing_codes.add(code_key)
                        added += 1
                    persist_regulations()
                    st.success(
                        f"Đã nạp {added} văn bản mới"
                        + (f" (bỏ qua {skipped_dup} bản trùng số hiệu" if skipped_dup else "")
                        + (f", {skipped_empty} dòng thiếu thông tin)." if skipped_empty else (")." if skipped_dup else "."))
                    )
            except Exception as exc:
                st.error(f"Lỗi xử lý bảng tính: {exc}")

    with tab_pdf:
        st.caption("Tải lên file PDF văn bản pháp luật (bản có lớp chữ) để trích xuất nội dung và nạp vào kho.")
        uploaded_pdf = st.file_uploader("Chọn tệp PDF", type=["pdf"])
        if uploaded_pdf is not None:
            try:
                reader = PdfReader(uploaded_pdf)
                extracted_pages = [page.extract_text() or "" for page in reader.pages[:25]]
                full_text = "\n".join(extracted_pages).strip()
                st.caption(f"Đã đọc {len(reader.pages)} trang ({len(full_text):,} ký tự trích xuất).")
                with st.expander("Xem trước nội dung văn bản"):
                    st.text(full_text[:2500])

                if st.button("Bóc tách & Lưu vào kho", type="primary"):
                    api_key = get_api_key()
                    if not full_text:
                        st.error("Tệp PDF dạng ảnh scan chưa có lớp văn bản để trích xuất.")
                    elif not api_key:
                        # Lưu bản nháp trực tiếp không cần API
                        first_line = next((ln.strip() for ln in full_text.splitlines() if ln.strip()), uploaded_pdf.name)
                        new_reg = normalize_regulation(
                            {
                                "code": Path(uploaded_pdf.name).stem[:32],
                                "title": first_line[:180],
                                "issuer": "Đang cập nhật",
                                "category": "quan-ly-thue",
                                "issueDate": date.today().strftime("%d/%m/%Y"),
                                "effectiveDate": "Đang cập nhật",
                                "impactLevel": "Cao",
                                "summary": full_text[:600],
                                "highlights": [first_line[:180]],
                            }
                        )
                        st.session_state.regulations.insert(0, new_reg)
                        persist_regulations()
                        st.success(f"Đã nạp bản trích xuất nội bộ `{new_reg['code']}`. Bạn có thể chỉnh sửa chi tiết ở tab Sửa / Xóa.")
                    else:
                        with st.spinner("Đang phân tích cấu trúc văn bản..."):
                            raw_doc = summarize_text_to_regulation(
                                full_text, api_key=api_key, source_hint=uploaded_pdf.name
                            )
                            new_reg = normalize_regulation(raw_doc)
                            st.session_state.regulations.insert(0, new_reg)
                            persist_regulations()
                            st.success(f"Đã nạp thành công {new_reg['code']} — {new_reg['title']}.")
            except Exception as exc:
                st.error(f"Lỗi đọc tệp PDF: {exc}")

    with tab_manage:
        if not regs:
            st.info("Kho văn bản đang trống.")
        else:
            reg_lookup = {r["id"]: r for r in regs}
            edit_id = st.selectbox(
                "Chọn văn bản cần chỉnh sửa hoặc xóa",
                options=[r["id"] for r in regs],
                format_func=lambda rid: f"{reg_lookup[rid]['code']} — {reg_lookup[rid]['title']}",
            )
            cur = reg_lookup[edit_id]
            with st.form("edit_reg_form"):
                e1, e2 = st.columns(2)
                e_code = e1.text_input("Số hiệu", value=cur["code"])
                e_issuer = e2.text_input("Cơ quan ban hành", value=cur["issuer"])
                e_title = st.text_input("Tiêu đề", value=cur["title"])
                e3, e4, e5 = st.columns(3)
                cat_keys = [k for k in CATEGORY_LABELS if k != "all"]
                e_cat = e3.selectbox(
                    "Lĩnh vực",
                    options=cat_keys,
                    format_func=lambda k: CATEGORY_LABELS[k],
                    index=cat_keys.index(cur["category"]) if cur["category"] in cat_keys else 0,
                )
                e_eff = e4.text_input("Ngày hiệu lực", value=cur["effectiveDate"])
                imp_opts = ["Rất cao", "Cao", "Trung bình"]
                e_imp = e5.selectbox(
                    "Mức độ",
                    options=imp_opts,
                    index=imp_opts.index(cur["impactLevel"]) if cur["impactLevel"] in imp_opts else 1,
                )
                e_sum = st.text_area("Tóm tắt", value=cur["summary"])
                e_tip = st.text_input("Lưu ý thực hành", value=cur.get("accountingTip", ""))
                col_s, col_d = st.columns([3, 1])
                save_clicked = col_s.form_submit_button("Lưu thay đổi", type="primary", use_container_width=True)
                del_clicked = col_d.form_submit_button("Xóa văn bản", use_container_width=True)

                if save_clicked:
                    updated = dict(cur)
                    updated.update(
                        {
                            "code": e_code.strip() or cur["code"],
                            "issuer": e_issuer.strip() or cur["issuer"],
                            "title": e_title.strip() or cur["title"],
                            "category": e_cat,
                            "effectiveDate": e_eff.strip() or "Đang cập nhật",
                            "impactLevel": e_imp,
                            "summary": e_sum.strip(),
                            "accountingTip": e_tip.strip(),
                        }
                    )
                    norm_upd = normalize_regulation(updated)
                    st.session_state.regulations = [
                        norm_upd if r["id"] == edit_id else r for r in st.session_state.regulations
                    ]
                    persist_regulations()
                    st.success(f"Đã cập nhật {norm_upd['code']}.")
                    st.rerun()

                if del_clicked:
                    st.session_state.regulations = [r for r in st.session_state.regulations if r["id"] != edit_id]
                    if edit_id in st.session_state.bookmarks:
                        st.session_state.bookmarks.remove(edit_id)
                        storage.save_state("bookmarks", st.session_state.bookmarks)
                    persist_regulations()
                    st.success(f"Đã xóa văn bản {cur['code']}.")
                    st.rerun()

        st.divider()
        st.subheader("Khôi phục kho văn bản từ file sao lưu (JSON)")
        restore_file = st.file_uploader("Chọn file KeToanGil_Backup_VanBan.json", type=["json"], key="restore_json")
        if restore_file is not None and st.button("Khôi phục từ JSON", type="primary"):
            try:
                loaded = json.load(restore_file)
                if not isinstance(loaded, list):
                    st.error("Tệp JSON không đúng định dạng danh sách văn bản.")
                else:
                    st.session_state.regulations = [normalize_regulation(item) for item in loaded if isinstance(item, dict)]
                    persist_regulations()
                    st.success(f"Đã khôi phục thành công {len(st.session_state.regulations)} văn bản.")
                    st.rerun()
            except Exception as exc:
                st.error(f"Không thể đọc tệp JSON: {exc}")

elif nav_page == "Hồ sơ đã lưu":
    render_page_header(
        "Theo dõi nội bộ",
        "Hồ sơ đã lưu & Ghi chú đơn vị",
        f"Tổng hợp các văn bản đánh dấu ưu tiên và ghi chú áp dụng cho <strong>{esc(profile['companyName'])}</strong>.",
    )

    saved_regs = [r for r in regs if r["id"] in st.session_state.bookmarks]
    if not saved_regs:
        st.info("Chưa có văn bản nào được lưu. Chọn 'Lưu hồ sơ' tại mục Văn bản pháp luật để theo dõi.")
    else:
        for reg in saved_regs:
            with st.container(border=True):
                st.markdown(f"**`{reg['code']}`** — {reg['title']}")
                st.caption(f"Hiệu lực: {reg['effectiveDate']} · {reg['issuer']}")
                note_key = f"note_{reg['id']}"
                st.text_area(
                    f"Ghi chú áp dụng ({profile['companyName']})",
                    value=st.session_state.notes.get(reg["id"], ""),
                    key=note_key,
                    on_change=on_change_note,
                    args=(reg["id"], note_key),
                )
                if st.button("Gỡ khỏi danh sách lưu", key=f"unbm_{reg['id']}"):
                    st.session_state.bookmarks.remove(reg["id"])
                    storage.save_state("bookmarks", st.session_state.bookmarks)
                    st.rerun()

    st.divider()
    st.download_button(
        "Sao lưu toàn bộ kho văn bản (JSON)",
        data=json.dumps(st.session_state.regulations, ensure_ascii=False, indent=2).encode("utf-8"),
        file_name="KeToanGil_Backup_VanBan.json",
        mime="application/json",
    )

render_disclaimer()
