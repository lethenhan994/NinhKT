import csv
import html
import io
import json
import os
import time
from pathlib import Path
import pandas as pd
import streamlit as st
from pypdf import PdfReader

from services.ai_helper import answer_question_with_ai, summarize_text_to_regulation
from services.rss_fetcher import DEFAULT_FEEDS, fetch_rss_articles

st.set_page_config(
    page_title="Kế toán Gil — Hệ thống Văn bản Pháp luật Kế toán & Thuế",
    page_icon="G",
    layout="wide",
    initial_sidebar_state="expanded",
)

# =========================================================================
# 1. BESPOKE EDITORIAL CSS (NO EMOJI, NO DEFAULT AI/SAAS CLICHES)
# =========================================================================
st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500;600&display=swap');

      html, body, [class*="css"] {
        font-family: 'Be Vietnam Pro', -apple-system, BlinkMacSystemFont, sans-serif;
        color: #111827;
      }

      /* Hide Streamlit chrome */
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

      /* Sidebar refined stone surface */
      section[data-testid="stSidebar"] {
        background-color: #F3F2EE;
        border-right: 1px solid #E2E0D8;
      }
      section[data-testid="stSidebar"] .block-container {
        padding-top: 1.5rem;
      }

      /* Brand lockup */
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

      /* Page header */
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

      /* KPI strip */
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

      /* Legal document cards */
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

      /* Diff panels */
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

      /* Advisory note box */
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
      .gil-note-box strong {
        color: #0F172A;
      }

      /* Result status panels for calculators */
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

      /* Refine Streamlit buttons */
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
# 2. CONSTANTS & STORAGE
# =========================================================================
DATA_FILE = Path(__file__).parent / "data" / "regulations.json"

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

REGIME_LABELS = {
    "tt99": "Thông tư 99/2025/TT-BTC",
    "tt133": "Thông tư 133/2016/TT-BTC",
    "hkd": "Hộ kinh doanh (TT 88)",
}

CATEGORY_LABELS = {
    "all": "Tất cả lĩnh vực",
    "ke-toan": "Chế độ kế toán",
    "hoa-don": "Hóa đơn điện tử",
    "thue-gtgt": "Thuế GTGT",
    "thue-tndn": "Thuế TNDN",
    "thue-tncn": "Thuế TNCN",
    "quan-ly-thue": "Quản lý thuế",
    "xu-phat": "Xử phạt thuế & HĐ",
    "tmdt-nha-thau": "TMĐT & Nhà thầu",
    "lao-dong-bhxh": "Lao động & BHXH",
}


def esc(val: str) -> str:
    return html.escape(str(val or ""))


def load_regulations() -> list[dict]:
    if DATA_FILE.exists():
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_regulations(regs: list[dict]) -> None:
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(regs, f, ensure_ascii=False, indent=2)


def normalize_new_regulation(raw: dict) -> dict:
    reg_id = raw.get("id") or f"doc-{int(time.time() * 1000)}"
    cat = raw.get("category", "quan-ly-thue")
    if cat not in CATEGORY_LABELS or cat == "all":
        cat = "quan-ly-thue"
    checklist_items = []
    for idx, c in enumerate(raw.get("checklist") or [], start=1):
        txt = c.get("text") if isinstance(c, dict) else str(c)
        if txt and txt.strip():
            checklist_items.append({"id": f"{reg_id}-{idx}", "text": txt.strip()})
    return {
        "id": reg_id,
        "code": str(raw.get("code", "Văn bản mới")).strip(),
        "title": str(raw.get("title", "Chưa có tiêu đề")).strip(),
        "issuer": str(raw.get("issuer", "Bộ Tài chính")).strip(),
        "category": cat,
        "categoryLabel": CATEGORY_LABELS[cat],
        "issueDate": str(raw.get("issueDate", "Đang cập nhật")).strip(),
        "effectiveDate": str(raw.get("effectiveDate", "Đang cập nhật")).strip(),
        "impactLevel": str(raw.get("impactLevel", "Cao")).strip(),
        "replaces": str(raw.get("replaces", "Quy định trước đây")).strip(),
        "affectedTypes": raw.get("affectedTypes") or ["thuong-mai", "san-xuat", "xnk", "tmdt-hkd"],
        "affectedRegimes": raw.get("affectedRegimes") or ["tt99", "tt133", "hkd"],
        "summary": str(raw.get("summary", "")).strip(),
        "highlights": [str(h).strip() for h in (raw.get("highlights") or []) if str(h).strip()],
        "accountingTip": str(raw.get("accountingTip", "")).strip(),
        "diffs": raw.get("diffs") or [],
        "checklist": checklist_items,
        "keywords": [str(k).strip().lower() for k in (raw.get("keywords") or []) if str(k).strip()],
    }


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


# =========================================================================
# 3. SESSION STATE
# =========================================================================
if "regulations" not in st.session_state:
    st.session_state.regulations = load_regulations()

if "profile" not in st.session_state:
    st.session_state.profile = {
        "companyName": "Công ty TNHH Thương mại Minh Anh",
        "businessType": "thuong-mai",
        "revenueTier": "3-50ty",
        "regime": "tt99",
    }

if "bookmarks" not in st.session_state:
    st.session_state.bookmarks = []

if "checked_tasks" not in st.session_state:
    st.session_state.checked_tasks = {}

if "custom_tasks" not in st.session_state:
    st.session_state.custom_tasks = []

if "notes" not in st.session_state:
    st.session_state.notes = {}

if "rss_cache" not in st.session_state:
    st.session_state.rss_cache = []

if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = [
        {
            "role": "assistant",
            "text": (
                "Hệ thống tra cứu **Kế toán Gil** đã nạp sẵn **16 văn bản cốt lõi** thuộc 9 nhóm luật "
                "(Kế toán, Hóa đơn, Thuế GTGT, TNDN, Giao dịch liên kết, Quản lý thuế, Xử phạt, TMĐT/Nhà thầu, TNCN và BHXH). "
                "Nhập tình huống nghiệp vụ bên dưới để đối chiếu căn cứ pháp lý."
            ),
            "citations": [],
            "mode": "Hệ thống",
        }
    ]


def is_matching_profile(reg: dict) -> bool:
    p = st.session_state.profile
    return (p["businessType"] in reg.get("affectedTypes", [])) or (p["regime"] in reg.get("affectedRegimes", []))


def get_all_tasks() -> list[dict]:
    tasks = []
    for reg in st.session_state.regulations:
        for item in reg.get("checklist", []):
            tasks.append({"id": item["id"], "regCode": reg["code"], "text": item["text"], "isCustom": False})
    for t in st.session_state.custom_tasks:
        tasks.append({**t, "isCustom": True})
    return tasks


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
            }
        ]
    )
    return ("\ufeff" + df.to_csv(index=False)).encode("utf-8")


def render_page_header(kicker: str, title: str, lead: str) -> None:
    st.markdown(
        f"""
        <div class="gil-page-kicker">{esc(kicker)}</div>
        <h1 class="gil-page-h1">{esc(title)}</h1>
        <p class="gil-page-lead">{lead}</p>
        """,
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
            "Kiểm soát & Công cụ",
            "Tra cứu nghiệp vụ",
            "Nguồn tin tự động",
            "Quản trị dữ liệu",
            "Hồ sơ đã lưu",
        ],
        label_visibility="collapsed",
    )

    st.divider()
    with st.expander("Hồ sơ doanh nghiệp", expanded=False):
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
                st.success("Đã lưu cấu hình đơn vị.")

    with st.expander("Thiết lập API phân tích", expanded=False):
        st.caption("Tùy chọn nhập Gemini API Key để kích hoạt phân tích sâu, đọc PDF và tóm tắt tin RSS.")
        key_val = st.text_input(
            "API Key",
            value=st.session_state.get("gemini_api_key", ""),
            type="password",
            placeholder="AIza...",
        )
        st.session_state["gemini_api_key"] = key_val
        if get_api_key():
            st.caption("Trạng thái: Đã kết nối.")
        else:
            st.caption("Trạng thái: Chế độ tra cứu nội bộ.")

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
all_tasks = get_all_tasks()
done_tasks = sum(1 for t in all_tasks if st.session_state.checked_tasks.get(t["id"]))
matching_count = sum(1 for r in regs if is_matching_profile(r))
pct_done = round(done_tasks / len(all_tasks) * 100) if all_tasks else 0

if nav_page == "Văn bản pháp luật":
    render_page_header(
        "Cập nhật pháp chế",
        "Kho văn bản kế toán & thuế",
        f"Đang áp dụng bộ lọc cho <strong>{esc(st.session_state.profile['companyName'])}</strong> "
        f"({esc(BUSINESS_TYPE_LABELS[st.session_state.profile['businessType']])} · "
        f"{esc(REVENUE_LABELS[st.session_state.profile['revenueTier']])}).",
    )

    st.markdown(
        f"""
        <div class="gil-kpi-grid">
          <div class="gil-kpi">
            <div class="gil-kpi-label">Tổng văn bản</div>
            <div class="gil-kpi-val">{len(regs)}</div>
            <div class="gil-kpi-sub">9 nhóm sắc luật</div>
          </div>
          <div class="gil-kpi">
            <div class="gil-kpi-label">Khớp hồ sơ đơn vị</div>
            <div class="gil-kpi-val">{matching_count}/{len(regs)}</div>
            <div class="gil-kpi-sub">{esc(REGIME_LABELS[st.session_state.profile['regime']])}</div>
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

    f1, f2, f3 = st.columns([2.2, 1.3, 1.1])
    search_q = f1.text_input(
        "Tìm văn bản",
        placeholder="Số hiệu (99/2025, 181/2025, 20/2025...) hoặc từ khóa (5 triệu, lãi vay, BHXH...)",
        label_visibility="collapsed",
    )
    cat_filter = f2.selectbox(
        "Lĩnh vực",
        options=list(CATEGORY_LABELS.keys()),
        format_func=lambda k: CATEGORY_LABELS[k],
        label_visibility="collapsed",
    )
    only_match = f3.checkbox("Chỉ hiện văn bản tác động đến đơn vị", value=False)

    q_low = search_q.strip().lower()
    filtered = []
    for reg in regs:
        if cat_filter != "all" and reg.get("category") != cat_filter:
            continue
        if only_match and not is_matching_profile(reg):
            continue
        if q_low:
            hay = " ".join(
                [
                    reg.get("code", ""),
                    reg.get("title", ""),
                    reg.get("summary", ""),
                    reg.get("issuer", ""),
                    *reg.get("highlights", []),
                    *reg.get("keywords", []),
                ]
            ).lower()
            if q_low not in hay:
                continue
        filtered.append(reg)

    if not filtered:
        st.info("Không có văn bản nào phù hợp với điều kiện lọc hiện tại.")
    else:
        for reg in filtered:
            matched = is_matching_profile(reg)
            is_saved = reg["id"] in st.session_state.bookmarks
            impact_cls = "gil-tag-high" if reg.get("impactLevel") == "Rất cao" else "gil-tag"
            match_html = '<span class="gil-tag-match">Tác động trực tiếp</span>' if matched else ""

            st.markdown(
                f"""
                <div class="gil-card">
                  <div class="gil-meta-row">
                    <span class="gil-code">{esc(reg['code'])}</span>
                    <span class="gil-tag">{esc(reg['categoryLabel'])}</span>
                    <span class="{impact_cls}">Mức độ: {esc(reg['impactLevel'])}</span>
                    {match_html}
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
                    st.rerun()

elif nav_page == "Đối chiếu Cũ – Mới":
    render_page_header(
        "Phân tích thay đổi",
        "Đối chiếu quy định Cũ – Mới",
        "So sánh song song các điều khoản trọng yếu bị sửa đổi, bổ sung hoặc thay thế kèm dẫn chiếu cụ thể.",
    )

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

elif nav_page == "Kiểm soát & Công cụ":
    render_page_header(
        "Thực thi tuân thủ",
        "Danh mục kiểm soát & Công cụ rà soát",
        "Tính nhanh bậc thuế suất TNDN, kiểm tra điều kiện khấu trừ thuế GTGT đầu vào và theo dõi tiến độ chuyển đổi.",
    )

    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.subheader("Xác định thuế suất TNDN")
            st.caption("Căn cứ Luật Thuế TNDN số 67/2025/QH15")
            rev = st.number_input("Tổng doanh thu năm (tỷ đồng)", min_value=0.0, value=12.0, step=0.5)
            inc = st.number_input("Thu nhập tính thuế (triệu đồng)", min_value=0.0, value=800.0, step=10.0)
            if rev <= 3:
                rate, tier_txt = 15, "Nhóm doanh thu không quá 3 tỷ đồng/năm"
            elif rev <= 50:
                rate, tier_txt = 17, "Nhóm doanh thu trên 3 tỷ đến 50 tỷ đồng/năm"
            else:
                rate, tier_txt = 20, "Doanh nghiệp thông thường trên 50 tỷ đồng/năm"
            est = inc * rate / 100
            st.markdown(
                f'<div class="gil-res-ok"><strong>Thuế suất áp dụng: {rate}%</strong> ({tier_txt})<br/>'
                f'Số thuế TNDN tạm tính: <strong>{est:,.1f} triệu đồng</strong></div>',
                unsafe_allow_html=True,
            )

    with c2:
        with st.container(border=True):
            st.subheader("Kiểm tra điều kiện khấu trừ GTGT")
            st.caption("Căn cứ Điều 26 Nghị định 181/2025/NĐ-CP")
            vat_amt = st.number_input("Giá trị hóa đơn gồm VAT (triệu đồng)", min_value=0.0, value=6.5, step=0.5)
            method = st.selectbox(
                "Phương thức thanh toán",
                [
                    "Chuyển khoản ngân hàng",
                    "Thẻ ngân hàng / Ví điện tử",
                    "Thanh toán tiền mặt",
                    "Nộp tiền mặt vào tài khoản bên bán",
                ],
            )
            if vat_amt < 5:
                st.markdown(
                    '<div class="gil-res-ok"><strong>Đủ điều kiện khấu trừ.</strong> Hóa đơn dưới 5 triệu đồng (đã gồm GTGT) không bắt buộc chứng từ thanh toán không dùng tiền mặt.</div>',
                    unsafe_allow_html=True,
                )
            elif method in ["Chuyển khoản ngân hàng", "Thẻ ngân hàng / Ví điện tử"]:
                st.markdown(
                    '<div class="gil-res-ok"><strong>Đủ điều kiện khấu trừ.</strong> Đáp ứng quy định chứng từ thanh toán không dùng tiền mặt tại Điều 26 NĐ 181/2025/NĐ-CP.</div>',
                    unsafe_allow_html=True,
                )
            elif method == "Nộp tiền mặt vào tài khoản bên bán":
                st.markdown(
                    '<div class="gil-res-err"><strong>Không đủ điều kiện khấu trừ.</strong> Chứng từ bên mua nộp tiền mặt vào tài khoản bên bán bị loại trừ tại Khoản 1 Điều 26 NĐ 181/2025/NĐ-CP.</div>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    '<div class="gil-res-err"><strong>Không đủ điều kiện khấu trừ.</strong> Từ 01/07/2025, hóa đơn từ 5 triệu đồng trở lên bắt buộc thanh toán không dùng tiền mặt.</div>',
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
                {"id": f"custom-{int(time.time() * 1000)}", "regCode": "Nội bộ", "text": new_task_txt.strip()}
            )
            st.rerun()

    for t in all_tasks:
        c_chk, c_del = st.columns([10, 1])
        checked = c_chk.checkbox(
            f"[{t['regCode']}]  {t['text']}",
            value=bool(st.session_state.checked_tasks.get(t["id"])),
            key=f"chk_{t['id']}",
        )
        st.session_state.checked_tasks[t["id"]] = checked
        if t["isCustom"] and c_del.button("Xóa", key=f"del_{t['id']}"):
            st.session_state.custom_tasks = [x for x in st.session_state.custom_tasks if x["id"] != t["id"]]
            st.session_state.checked_tasks.pop(t["id"], None)
            st.rerun()

elif nav_page == "Tra cứu nghiệp vụ":
    mode_lbl = "Chế độ phân tích chuyên sâu (API)" if get_api_key() else "Chế độ tra cứu kho nội bộ"
    render_page_header(
        "Hỏi đáp pháp chế",
        "Tra cứu tình huống nghiệp vụ",
        f"Trạng thái hiện tại: <strong>{mode_lbl}</strong>. Câu trả lời luôn kèm dẫn chiếu số hiệu văn bản.",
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

    user_q = st.chat_input("Nhập câu hỏi nghiệp vụ kế toán, thuế, hóa đơn, BHXH...")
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
        "Cập nhật trực tiếp tin chính sách mới từ Cổng Thông tin Chính phủ hoặc nguồn RSS tùy chọn và chuẩn hóa vào kho Kế toán Gil.",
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

    if st.button("Cập nhật bản tin mới", type="primary"):
        if not rss_url or not rss_url.startswith("http"):
            st.warning("Vui lòng nhập đường dẫn RSS hợp lệ bắt đầu bằng https://")
        else:
            with st.spinner("Đang đồng bộ từ nguồn RSS..."):
                articles, err = fetch_rss_articles(rss_url, only_accounting=only_acct, limit=15)
            if err:
                st.error(err)
            else:
                st.session_state.rss_cache = articles
                st.success(f"Đã đồng bộ {len(articles)} bản tin phù hợp.")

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
        c_link.markdown(f"[Xem văn bản nguồn]({art.get('link', '#')})")
        if c_save.button("Chuẩn hóa & Lưu vào kho", key=f"rss_ai_{idx}", use_container_width=True):
            api_key = get_api_key()
            if not api_key:
                st.warning("Vui lòng cấu hình API Key trong mục Thiết lập ở thanh bên trái.")
            else:
                with st.spinner("Đang chuẩn hóa hồ sơ văn bản..."):
                    try:
                        raw_doc = summarize_text_to_regulation(
                            f"{art['title']}\n\n{art['summary']}",
                            api_key=api_key,
                            source_hint=art.get("link", "RSS"),
                        )
                        new_reg = normalize_new_regulation(raw_doc)
                        st.session_state.regulations.insert(0, new_reg)
                        save_regulations(st.session_state.regulations)
                        st.success(f"Đã thêm {new_reg['code']} vào kho Kế toán Gil.")
                    except Exception as exc:
                        st.error(f"Không thể chuẩn hóa văn bản: {exc}")

elif nav_page == "Quản trị dữ liệu":
    render_page_header(
        "Mở rộng kho luật",
        "Quản trị & Nạp văn bản mới",
        "Bổ sung thông tư, nghị định hoặc công văn thuế địa phương bằng file PDF, bảng tính Excel/CSV hoặc nhập trực tiếp.",
    )

    tab_pdf, tab_excel, tab_manual = st.tabs(
        ["Nạp từ file PDF", "Import từ Excel / CSV", "Nhập trực tiếp"]
    )

    with tab_pdf:
        st.caption("Tải lên file PDF văn bản pháp luật (bản có lớp chữ) để tự động bóc tách tóm tắt, điểm mới và danh mục kiểm soát.")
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
                    if not api_key:
                        st.warning("Vui lòng cấu hình API Key trong mục Thiết lập ở thanh bên trái.")
                    elif not full_text:
                        st.error("Tệp PDF dạng ảnh scan chưa có lớp văn bản để trích xuất.")
                    else:
                        with st.spinner("Đang phân tích cấu trúc văn bản..."):
                            raw_doc = summarize_text_to_regulation(
                                full_text, api_key=api_key, source_hint=uploaded_pdf.name
                            )
                            new_reg = normalize_new_regulation(raw_doc)
                            st.session_state.regulations.insert(0, new_reg)
                            save_regulations(st.session_state.regulations)
                            st.success(f"Đã nạp thành công {new_reg['code']} — {new_reg['title']}.")
            except Exception as exc:
                st.error(f"Lỗi đọc tệp PDF: {exc}")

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
                df = pd.read_csv(uploaded_sheet) if uploaded_sheet.name.endswith(".csv") else pd.read_excel(uploaded_sheet)
                st.dataframe(df.head(10), use_container_width=True)
                if st.button("Nạp dữ liệu vào kho", type="primary"):
                    added = 0
                    for _, row in df.iterrows():
                        rdict = row.to_dict()
                        if pd.isna(rdict.get("code")) or pd.isna(rdict.get("title")):
                            continue
                        rdict["highlights"] = [x.strip() for x in str(rdict.get("highlights", "")).split("|") if x.strip() and x.strip().lower() != "nan"]
                        rdict["checklist"] = [{"text": x.strip()} for x in str(rdict.get("checklist", "")).split("|") if x.strip() and x.strip().lower() != "nan"]
                        new_reg = normalize_new_regulation({k: ("" if pd.isna(v) else v) for k, v in rdict.items()})
                        st.session_state.regulations.insert(0, new_reg)
                        added += 1
                    save_regulations(st.session_state.regulations)
                    st.success(f"Đã nạp thành công {added} văn bản mới.")
            except Exception as exc:
                st.error(f"Lỗi xử lý bảng tính: {exc}")

    with tab_manual:
        with st.form("manual_add_form", clear_on_submit=True):
            m1, m2 = st.columns(2)
            m_code = m1.text_input("Số hiệu văn bản *", placeholder="VD: 15/2026/TT-BTC")
            m_issuer = m2.text_input("Cơ quan ban hành", value="Bộ Tài chính")
            m_title = st.text_input("Trích yếu / Tiêu đề *", placeholder="VD: Thông tư hướng dẫn...")
            m3, m4, m5 = st.columns(3)
            m_cat = m3.selectbox("Lĩnh vực", options=[k for k in CATEGORY_LABELS if k != "all"], format_func=lambda k: CATEGORY_LABELS[k])
            m_eff = m4.text_input("Ngày hiệu lực", placeholder="DD/MM/YYYY")
            m_imp = m5.selectbox("Mức độ tác động", ["Rất cao", "Cao", "Trung bình"])
            m_sum = st.text_area("Tóm tắt nội dung *")
            m_hi = st.text_area("Các điểm mới trọng yếu (mỗi dòng 1 ý)")
            m_tip = st.text_input("Lưu ý hạch toán / tuân thủ")
            m_chk = st.text_area("Hạng mục kiểm soát (mỗi dòng 1 việc)")

            if st.form_submit_button("Lưu vào kho văn bản", type="primary"):
                if not m_code.strip() or not m_title.strip() or not m_sum.strip():
                    st.warning("Vui lòng nhập đầy đủ Số hiệu, Tiêu đề và Tóm tắt nội dung.")
                else:
                    new_reg = normalize_new_regulation(
                        {
                            "code": m_code,
                            "title": m_title,
                            "issuer": m_issuer,
                            "category": m_cat,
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
                    save_regulations(st.session_state.regulations)
                    st.success(f"Đã thêm {new_reg['code']} vào kho Kế toán Gil.")

elif nav_page == "Hồ sơ đã lưu":
    render_page_header(
        "Theo dõi nội bộ",
        "Hồ sơ đã lưu & Ghi chú đơn vị",
        f"Tổng hợp các văn bản đánh dấu ưu tiên và ghi chú áp dụng cho <strong>{esc(st.session_state.profile['companyName'])}</strong>.",
    )

    saved_regs = [r for r in regs if r["id"] in st.session_state.bookmarks]
    if not saved_regs:
        st.info("Chưa có văn bản nào được lưu. Chọn 'Lưu hồ sơ' tại mục Văn bản pháp luật để theo dõi.")
    else:
        for reg in saved_regs:
            with st.container(border=True):
                st.markdown(f"**`{reg['code']}`** — {reg['title']}")
                st.caption(f"Hiệu lực: {reg['effectiveDate']} · {reg['issuer']}")
                note_val = st.text_area(
                    f"Ghi chú áp dụng ({st.session_state.profile['companyName']})",
                    value=st.session_state.notes.get(reg["id"], ""),
                    key=f"note_{reg['id']}",
                )
                st.session_state.notes[reg["id"]] = note_val
                if st.button("Gỡ khỏi danh sách lưu", key=f"unbm_{reg['id']}"):
                    st.session_state.bookmarks.remove(reg["id"])
                    st.rerun()

    st.divider()
    st.download_button(
        "Sao lưu toàn bộ kho văn bản (JSON)",
        data=json.dumps(st.session_state.regulations, ensure_ascii=False, indent=2).encode("utf-8"),
        file_name="KeToanGil_Backup_VanBan.json",
        mime="application/json",
    )
