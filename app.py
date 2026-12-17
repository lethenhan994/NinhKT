import csv
import html
import importlib
import io
import json
import os
import uuid
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st
from pypdf import PdfReader

from services import accounting_addons as _addons
from services import ai_helper as _ai_helper
from services import auto_sync as _auto_sync
from services import calculators as _calculators
from services import daily_playbooks as _playbooks
from services import decision_trees as _dt
from services import invoice_auditor as _inv_auditor
from services import notifier as _notifier
from services import rss_fetcher as _rss_fetcher
from services import search_utils as _search_utils
from services import storage as _storage
from services import templates_and_digest as _templates

# Tự động reload toàn bộ services.* khi Streamlit Cloud hot-reload app.py
for _mod_name, _mod in [
    ("search_utils", _search_utils),
    ("storage", _storage),
    ("rss_fetcher", _rss_fetcher),
    ("auto_sync", _auto_sync),
    ("ai_helper", _ai_helper),
    ("calculators", _calculators),
    ("accounting_addons", _addons),
    ("daily_playbooks", _playbooks),
    ("decision_trees", _dt),
    ("invoice_auditor", _inv_auditor),
    ("notifier", _notifier),
    ("templates_and_digest", _templates),
]:
    importlib.reload(_mod)

COMPLIANCE_QUESTIONS = _addons.COMPLIANCE_QUESTIONS
JOURNAL_ENTRIES = _addons.JOURNAL_ENTRIES
VAT_RATE_CHANGES_2025 = _addons.VAT_RATE_CHANGES_2025
check_vat_refund_eligibility = _addons.check_vat_refund_eligibility
compute_text_diff_html = _addons.compute_text_diff_html
evaluate_compliance_health = _addons.evaluate_compliance_health

answer_question_with_ai = _ai_helper.answer_question_with_ai
summarize_text_offline = _ai_helper.summarize_text_offline
summarize_text_to_regulation = _ai_helper.summarize_text_to_regulation

article_to_regulation = _auto_sync.article_to_regulation
sync_all_feeds_into_regulations = _auto_sync.sync_all_feeds_into_regulations

FCT_INDUSTRY_RATES = _calculators.FCT_INDUSTRY_RATES
TT200_TO_TT99_MAPPING = _calculators.TT200_TO_TT99_MAPPING
build_annual_reports_ics = _calculators.build_annual_reports_ics
build_tax_calendar_ics = _calculators.build_tax_calendar_ics
calc_cit = _calculators.calc_cit
calc_ebitda_interest_cap = _calculators.calc_ebitda_interest_cap
calc_fct = _calculators.calc_fct
calc_ip_land_rent_and_gpmb = _calculators.calc_ip_land_rent_and_gpmb
calc_late_payment_and_penalty = _calculators.calc_late_payment_and_penalty
calc_non_agri_land_tax = _calculators.calc_non_agri_land_tax
calc_pit_and_insurance = _calculators.calc_pit_and_insurance
check_vat_deduction = _calculators.check_vat_deduction
generate_annual_company_reports = _calculators.generate_annual_company_reports
generate_tax_calendar = _calculators.generate_tax_calendar

PLAYBOOK_DOMAINS = _playbooks.PLAYBOOK_DOMAINS
search_playbooks = _playbooks.search_playbooks

audit_invoice_dataframe = _inv_auditor.audit_invoice_dataframe
build_sample_invoice_df = _inv_auditor.build_sample_invoice_df

DEFAULT_FEEDS = _rss_fetcher.DEFAULT_FEEDS
fetch_rss_articles = _rss_fetcher.fetch_rss_articles
sanitize_link = _rss_fetcher.sanitize_link

decide_expense_approval = _dt.decide_expense_approval
decide_hr_payroll_tax = _dt.decide_hr_payroll_tax
decide_invoice_error_handling = _dt.decide_invoice_error_handling
highlight_keyword_html = _dt.highlight_keyword_html
parse_fulltext_articles = _dt.parse_fulltext_articles

build_official_fulltext_links = _search_utils.build_official_fulltext_links
get_effective_status = _search_utils.get_effective_status
parse_vn_date = _search_utils.parse_vn_date
regulation_matches_query = _search_utils.regulation_matches_query
strip_accents = _search_utils.strip_accents
truncate_clean = _search_utils.truncate_clean

CATEGORY_LABELS = _storage.CATEGORY_LABELS
AppStorage = _storage.AppStorage
normalize_regulation = _storage.normalize_regulation

DOCUMENT_LINEAGES = _templates.DOCUMENT_LINEAGES
build_docx_from_template = _templates.build_docx_from_template
build_executive_digest_html = _templates.build_executive_digest_html
generate_internal_template = _templates.generate_internal_template

st.set_page_config(
    page_title="Kế toán Gil — Cổng Pháp chế Kế toán & Thuế",
    page_icon="G",
    layout="wide",
    initial_sidebar_state="expanded",
)

# =========================================================================
# 1. MODERN EDITORIAL LEGAL-TECH DESIGN SYSTEM (ZERO AI CLICHES)
# =========================================================================
st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500;600&family=Newsreader:ital,opsz,wght@0,6..72,500;0,6..72,600;0,6..72,700;1,6..72,400&display=swap');

      :root {
        --bg-paper: #FBFBF9;
        --bg-sidebar: #F4F3EF;
        --surface: #FFFFFF;
        --surface-subtle: #F7F6F2;
        --ink: #111827;
        --ink-muted: #525B6B;
        --ink-faint: #7C8594;
        --border: #E8E6DF;
        --border-strong: #D5D2C8;
        --accent: #0F766E;
        --accent-soft: #ECFDF8;
        --crimson: #9F1239;
        --crimson-soft: #FFF1F2;
        --amber: #92400E;
        --amber-soft: #FFFBEB;
      }

      html, body, .stApp {
        background-color: var(--bg-paper);
        color: var(--ink);
        font-family: 'Be Vietnam Pro', -apple-system, BlinkMacSystemFont, sans-serif;
      }

      /* Strip Streamlit default chrome */
      [data-testid="stDecoration"] { display: none; }
      #MainMenu { visibility: hidden; }
      footer { visibility: hidden; }
      header[data-testid="stHeader"] {
        background: rgba(251, 251, 249, 0.88);
        backdrop-filter: blur(8px);
        border-bottom: 1px solid var(--border);
      }

      .block-container {
        padding-top: 1.75rem;
        padding-bottom: 3.5rem;
        max-width: 1240px;
      }

      /* Sidebar refined architectural surface */
      section[data-testid="stSidebar"] {
        background-color: var(--bg-sidebar);
        border-right: 1px solid var(--border);
      }
      section[data-testid="stSidebar"] .block-container {
        padding-top: 1.25rem;
      }

      /* Transform sidebar radio into clean flat web-app nav */
      section[data-testid="stSidebar"] div[role="radiogroup"] {
        gap: 2px;
      }
      section[data-testid="stSidebar"] div[role="radiogroup"] label {
        padding: 8px 12px;
        border-radius: 6px;
        border-left: 2.5px solid transparent;
        transition: background-color 0.12s ease, border-color 0.12s ease;
        margin-bottom: 0 !important;
      }
      section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {
        background-color: rgba(15, 23, 42, 0.045);
      }
      section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {
        background-color: #FFFFFF;
        border-left: 2.5px solid var(--accent);
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.05);
      }
      section[data-testid="stSidebar"] div[role="radiogroup"] label > div:first-child {
        display: none;
      }
      section[data-testid="stSidebar"] div[role="radiogroup"] label p {
        font-size: 13.5px;
        font-weight: 500;
        color: #334155;
      }
      section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) p {
        font-weight: 600;
        color: var(--ink);
      }

      /* Brand lockup */
      .gil-brand {
        display: flex;
        align-items: center;
        gap: 11px;
        padding: 2px 0 16px 0;
        border-bottom: 1px solid var(--border-strong);
        margin-bottom: 14px;
      }
      .gil-mark {
        width: 34px;
        height: 34px;
        background: #111827;
        color: #FBFBF9;
        font-family: 'Newsreader', Georgia, serif;
        font-weight: 700;
        font-size: 18px;
        display: flex;
        align-items: center;
        justify-content: center;
        border-radius: 5px;
        flex-shrink: 0;
      }
      .gil-title {
        font-family: 'Newsreader', Georgia, serif;
        font-size: 19px;
        font-weight: 700;
        color: var(--ink);
        letter-spacing: -0.015em;
        line-height: 1.1;
      }
      .gil-sub {
        font-size: 11px;
        color: var(--ink-faint);
        letter-spacing: 0.01em;
        margin-top: 2px;
      }
      .gil-nav-section {
        font-size: 10.5px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.09em;
        color: var(--ink-faint);
        margin: 10px 0 6px 2px;
      }

      /* Editorial Page Header */
      .gil-header {
        border-bottom: 1px solid var(--border);
        padding-bottom: 16px;
        margin-bottom: 20px;
      }
      .gil-kicker {
        font-family: 'IBM Plex Mono', monospace;
        font-size: 11px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.1em;
        color: var(--accent);
        margin-bottom: 5px;
      }
      .gil-h1 {
        font-family: 'Newsreader', Georgia, serif;
        font-size: 32px;
        font-weight: 600;
        color: var(--ink);
        letter-spacing: -0.02em;
        line-height: 1.18;
        margin: 0 0 6px 0;
      }
      .gil-lead {
        font-size: 13.5px;
        color: var(--ink-muted);
        margin: 0;
      }

      /* Flat Architectural KPI Strip */
      .gil-kpi-strip {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 8px;
        margin-bottom: 20px;
        overflow: hidden;
      }
      @media (max-width: 768px) {
        .gil-kpi-strip { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      }
      .gil-kpi-cell {
        padding: 15px 18px;
        border-right: 1px solid var(--border);
      }
      .gil-kpi-cell:last-child { border-right: none; }
      .gil-kpi-lbl {
        font-size: 11px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: var(--ink-faint);
      }
      .gil-kpi-num {
        font-family: 'IBM Plex Mono', monospace;
        font-size: 24px;
        font-weight: 600;
        color: var(--ink);
        margin-top: 5px;
        font-variant-numeric: tabular-nums;
      }
      .gil-kpi-meta {
        font-size: 11.5px;
        color: var(--ink-muted);
        margin-top: 3px;
      }

      /* Unified Reading Pane & Cards */
      .gil-pane {
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 8px;
        padding: 24px 26px;
        margin-bottom: 14px;
      }
      .gil-card-compact {
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 7px;
        padding: 14px 16px;
        margin-bottom: 10px;
      }
      .gil-meta-row {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 7px;
        margin-bottom: 10px;
      }
      .gil-code {
        font-family: 'IBM Plex Mono', monospace;
        font-size: 11.5px;
        font-weight: 600;
        color: var(--ink);
        background: #F3F4F6;
        border: 1px solid #D1D5DB;
        padding: 2px 8px;
        border-radius: 4px;
      }
      .gil-pill {
        font-size: 11px;
        font-weight: 500;
        color: #475569;
        background: var(--surface-subtle);
        border: 1px solid var(--border);
        padding: 2px 8px;
        border-radius: 4px;
      }
      .gil-pill-high {
        font-size: 11px;
        font-weight: 600;
        color: var(--crimson);
        background: var(--crimson-soft);
        border: 1px solid #FECDD3;
        padding: 2px 8px;
        border-radius: 4px;
      }
      .gil-pill-ok {
        font-size: 11px;
        font-weight: 600;
        color: var(--accent);
        background: var(--accent-soft);
        border: 1px solid #A7F3D0;
        padding: 2px 8px;
        border-radius: 4px;
      }
      .gil-pill-warn {
        font-size: 11px;
        font-weight: 600;
        color: var(--amber);
        background: var(--amber-soft);
        border: 1px solid #FDE68A;
        padding: 2px 8px;
        border-radius: 4px;
      }
      .gil-doc-h2 {
        font-family: 'Newsreader', Georgia, serif;
        font-size: 22px;
        font-weight: 600;
        color: var(--ink);
        line-height: 1.3;
        margin: 0 0 8px 0;
      }
      .gil-doc-title-sm {
        font-size: 15px;
        font-weight: 600;
        color: var(--ink);
        line-height: 1.35;
        margin: 0 0 5px 0;
      }
      .gil-doc-dates {
        font-size: 12px;
        color: var(--ink-faint);
        margin-bottom: 14px;
      }
      .gil-doc-dates strong { color: var(--ink); font-weight: 600; }
      .gil-doc-body {
        font-size: 14px;
        color: #334155;
        line-height: 1.68;
        margin: 0 0 14px 0;
      }
      .gil-section-lbl {
        font-family: 'IBM Plex Mono', monospace;
        font-size: 11px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: var(--ink-faint);
        margin: 16px 0 8px 0;
      }
      .gil-bullet-list {
        margin: 0 0 12px 0;
        padding-left: 18px;
        color: #1E293B;
        font-size: 13.5px;
        line-height: 1.65;
      }
      .gil-bullet-list li { margin-bottom: 6px; }
      .gil-note-box {
        background: var(--surface-subtle);
        border: 1px solid var(--border);
        border-left: 3px solid var(--ink);
        border-radius: 5px;
        padding: 13px 15px;
        font-size: 13.5px;
        color: #1E293B;
        line-height: 1.6;
        margin-top: 12px;
      }

      /* Diff Panels */
      .gil-diff-wrap {
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 8px;
        overflow: hidden;
        margin-bottom: 14px;
      }
      .gil-diff-head {
        background: var(--surface-subtle);
        border-bottom: 1px solid var(--border);
        padding: 11px 18px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 8px;
      }
      .gil-diff-topic { font-size: 14px; font-weight: 700; color: var(--ink); }
      .gil-diff-cite { font-family: 'IBM Plex Mono', monospace; font-size: 11.5px; color: var(--ink-muted); }
      .gil-diff-cols { display: grid; grid-template-columns: 1fr 1fr; }
      @media (max-width: 768px) { .gil-diff-cols { grid-template-columns: 1fr; } }
      .gil-diff-old {
        padding: 15px 18px;
        border-right: 1px solid var(--border);
        border-left: 3px solid #BE123C;
        background: #FFFDFD;
      }
      .gil-diff-new {
        padding: 15px 18px;
        border-left: 3px solid var(--accent);
        background: #FAFEFD;
      }
      .gil-diff-lbl {
        font-family: 'IBM Plex Mono', monospace;
        font-size: 10.5px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-bottom: 6px;
      }
      .gil-diff-lbl-old { color: var(--crimson); }
      .gil-diff-lbl-new { color: var(--accent); }
      .gil-diff-txt { font-size: 13.5px; line-height: 1.6; color: #1E293B; margin: 0; }

      /* Document Lineage Chain */
      .gil-lineage-box {
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 8px;
        padding: 18px 20px;
        margin-bottom: 14px;
      }
      .gil-lineage-title {
        font-family: 'Newsreader', Georgia, serif;
        font-size: 18px;
        font-weight: 600;
        color: var(--ink);
        margin-bottom: 12px;
      }
      .gil-chain {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
        gap: 12px;
      }
      .gil-chain-node {
        background: var(--surface-subtle);
        border: 1px solid var(--border);
        border-top: 2.5px solid var(--accent);
        border-radius: 6px;
        padding: 12px 14px;
      }
      .gil-chain-lvl {
        font-family: 'IBM Plex Mono', monospace;
        font-size: 10.5px;
        text-transform: uppercase;
        letter-spacing: 0.07em;
        color: var(--accent);
        font-weight: 600;
      }
      .gil-chain-code {
        font-family: 'IBM Plex Mono', monospace;
        font-size: 13.5px;
        font-weight: 600;
        color: var(--ink);
        margin: 4px 0;
      }
      .gil-chain-note { font-size: 12.5px; color: var(--ink-muted); line-height: 1.5; }

      /* Financial Terminal Result Box */
      .gil-term-ok {
        background: var(--surface);
        border: 1px solid #A7F3D0;
        border-top: 3px solid var(--accent);
        border-radius: 8px;
        padding: 18px 20px;
      }
      .gil-term-err {
        background: var(--surface);
        border: 1px solid #FECDD3;
        border-top: 3px solid var(--crimson);
        border-radius: 8px;
        padding: 18px 20px;
      }
      .gil-term-kicker {
        font-family: 'IBM Plex Mono', monospace;
        font-size: 11px;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: var(--ink-faint);
      }
      .gil-term-big {
        font-family: 'IBM Plex Mono', monospace;
        font-size: 28px;
        font-weight: 600;
        color: var(--ink);
        margin: 6px 0 10px 0;
        font-variant-numeric: tabular-nums;
      }
      .gil-term-row {
        display: flex;
        justify-content: space-between;
        padding: 7px 0;
        border-top: 1px solid var(--border);
        font-size: 13px;
        color: #334155;
      }
      .gil-term-row strong {
        font-family: 'IBM Plex Mono', monospace;
        color: var(--ink);
      }
      .gil-term-foot {
        margin-top: 10px;
        font-size: 12.5px;
        color: var(--ink-muted);
        line-height: 1.55;
      }

      /* Buttons & Tabs refinement */
      div.stButton > button {
        border-radius: 6px;
        font-weight: 500;
        font-size: 13px;
        border: 1px solid var(--border-strong);
        background-color: var(--surface);
        color: var(--ink);
      }
      div.stButton > button:hover {
        border-color: var(--ink);
      }
      div.stButton > button[kind="primary"] {
        background-color: #111827;
        border-color: #111827;
        color: #FFFFFF;
      }
      div.stButton > button[kind="primary"]:hover {
        background-color: #1F2937;
        border-color: #1F2937;
      }
      div.stDownloadButton > button {
        border-radius: 6px;
        font-weight: 500;
        font-size: 13px;
      }
      .gil-disclaimer {
        margin-top: 32px;
        padding-top: 12px;
        border-top: 1px solid var(--border);
        font-size: 11.5px;
        color: var(--ink-faint);
      }
    </style>
    """,
    unsafe_allow_html=True,
)

# =========================================================================
# 2. CONSTANTS, STORAGE & MULTI-COMPANY WORKSPACE
# =========================================================================
DATA_DIR = Path(__file__).parent / "data"
SEED_FILE = DATA_DIR / "regulations.json"
DB_FILE = DATA_DIR / "ketoan_gil.db"

@st.cache_resource
def get_storage() -> AppStorage:
    return AppStorage(db_path=DB_FILE, seed_json_path=SEED_FILE)


storage = get_storage()

BUSINESS_TYPE_LABELS = {
    "kcn-ha-tang": "Đầu tư & Kinh doanh Hạ tầng KCN",
    "thuong-mai": "Thương mại & Dịch vụ",
    "san-xuat": "Sản xuất & Chế biến",
    "xnk": "Xuất nhập khẩu",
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
    types = reg.get("affectedTypes") or []
    regimes = reg.get("affectedRegimes") or []
    return (profile["businessType"] in types) and (profile["regime"] in regimes)


def load_company_scoped_state(company_id: str) -> None:
    st.session_state.bookmarks = storage.load_company_state(company_id, "bookmarks", [])
    st.session_state.checked_tasks = storage.load_company_state(company_id, "checked_tasks", {})
    st.session_state.custom_tasks = storage.load_company_state(company_id, "custom_tasks", [])
    st.session_state.notes = storage.load_company_state(company_id, "notes", {})
    st.session_state.submitted_reports = storage.load_company_state(company_id, "submitted_reports", {})


# =========================================================================
# 3. INITIALIZE SESSION STATE
# =========================================================================
if "regulations" not in st.session_state:
    st.session_state.regulations = storage.load_regulations()

if "companies" not in st.session_state:
    st.session_state.companies = storage.load_companies()

if "active_company_id" not in st.session_state:
    saved_cid = storage.load_state("active_company_id", st.session_state.companies[0]["id"])
    valid_ids = [c["id"] for c in st.session_state.companies]
    st.session_state.active_company_id = saved_cid if saved_cid in valid_ids else valid_ids[0]
    load_company_scoped_state(st.session_state.active_company_id)

if "bookmarks" not in st.session_state:
    load_company_scoped_state(st.session_state.active_company_id)

if "rss_cache" not in st.session_state:
    st.session_state.rss_cache = []

if "invoice_audit_df" not in st.session_state:
    st.session_state.invoice_audit_df = None

if "visit_notified" not in st.session_state:
    st.session_state.visit_notified = True
    visit_count = int(storage.load_state("visit_counter", 0) or 0) + 1
    storage.save_state("visit_counter", visit_count)
    tg_token, tg_chat = _notifier.resolve_telegram_credentials(st.secrets)
    if tg_token and tg_chat:
        ua_str = ""
        ref_str = ""
        try:
            hdrs = st.context.headers
            ua_str = hdrs.get("User-Agent", "") or hdrs.get("user-agent", "")
            ref_str = hdrs.get("Referer", "") or hdrs.get("referer", "")
        except Exception:
            pass
        _notifier.send_telegram_visit_alert_async(
            bot_token=tg_token,
            chat_id=tg_chat,
            visit_number=visit_count,
            user_agent=ua_str,
            referer=ref_str,
        )

if "chat_messages" not in st.session_state:
    qppl_init = [r for r in st.session_state.regulations if not r.get("isAutoSynced")]
    total_docs = len(qppl_init)
    total_cats = len({r.get("category") for r in qppl_init if r.get("category")})
    st.session_state.chat_messages = [
        {
            "role": "assistant",
            "text": (
                f"Kho pháp chế **Kế toán Gil** hiện có **{total_docs} hồ sơ** thuộc **{total_cats} nhóm sắc luật**. "
                "Nhập tình huống nghiệp vụ (có dấu hoặc không dấu) để đối chiếu căn cứ pháp lý và lưu ý hạch toán."
            ),
            "citations": [],
            "mode": "Hệ thống",
        }
    ]


def get_active_profile() -> dict:
    for c in st.session_state.companies:
        if c["id"] == st.session_state.active_company_id:
            return c
    return st.session_state.companies[0]


def persist_regulations() -> None:
    storage.save_regulations(st.session_state.regulations)


def get_all_tasks() -> list[dict]:
    tasks = []
    for reg in st.session_state.regulations:
        if reg.get("isAutoSynced"):
            continue
        for item in reg.get("checklist", []):
            tasks.append({"id": item["id"], "regCode": reg["code"], "text": item["text"], "isCustom": False})
    for t in st.session_state.custom_tasks:
        tasks.append({**t, "isCustom": True})
    return tasks


def on_toggle_task(task_id: str, widget_key: str) -> None:
    st.session_state.checked_tasks[task_id] = bool(st.session_state.get(widget_key, False))
    storage.save_company_state(st.session_state.active_company_id, "checked_tasks", st.session_state.checked_tasks)


def on_change_note(reg_id: str, widget_key: str) -> None:
    st.session_state.notes[reg_id] = st.session_state.get(widget_key, "")
    storage.save_company_state(st.session_state.active_company_id, "notes", st.session_state.notes)


def on_toggle_report(report_id: str, widget_key: str) -> None:
    st.session_state.submitted_reports[report_id] = bool(st.session_state.get(widget_key, False))
    storage.save_company_state(
        st.session_state.active_company_id, "submitted_reports", st.session_state.submitted_reports
    )


def build_csv_bytes() -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["So hieu", "Linh vuc", "Hieu luc", "Hang muc kiem soat", "Trang thai", "Ghi chu"])
    for reg in st.session_state.regulations:
        if reg.get("isAutoSynced"):
            continue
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
    parsed_regs: list[dict] = []
    skipped = 0
    for _, row in df.iterrows():
        raw_dict: dict[str, object] = {}
        for k, v in row.to_dict().items():
            raw_dict[str(k).strip()] = "" if pd.isna(v) else v
        if not str(raw_dict.get("code", "")).strip() or not str(raw_dict.get("title", "")).strip():
            skipped += 1
            continue
        raw_dict["highlights"] = [x.strip() for x in str(raw_dict.get("highlights", "")).split("|") if x.strip()]
        raw_dict["checklist"] = [{"text": x.strip()} for x in str(raw_dict.get("checklist", "")).split("|") if x.strip()]
        raw_dict["keywords"] = [x.strip() for x in str(raw_dict.get("keywords", "")).split("|") if x.strip()]
        parsed_regs.append(normalize_regulation(raw_dict))
    return parsed_regs, skipped


def render_page_header(kicker: str, title: str, lead: str) -> None:
    st.markdown(
        f"""
        <div class="gil-header">
          <div class="gil-kicker">{esc(kicker)}</div>
          <h1 class="gil-h1">{esc(title)}</h1>
          <p class="gil-lead">{lead}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_disclaimer() -> None:
    st.markdown(
        '<div class="gil-disclaimer">'
        "Kế toán Gil · Nền tảng tra cứu pháp chế &amp; kiểm soát tuân thủ kế toán – thuế. "
        "Số liệu ước tính phục vụ tham khảo nghiệp vụ; vui lòng đối chiếu toàn văn bản gốc khi quyết toán thuế."
        "</div>",
        unsafe_allow_html=True,
    )


# =========================================================================
# 4. SIDEBAR (MULTI-COMPANY SWITCHER + CLEAN NAVIGATION)
# =========================================================================
with st.sidebar:
    st.markdown(
        """
        <div class="gil-brand">
          <div class="gil-mark">G</div>
          <div>
            <div class="gil-title">Kế toán Gil</div>
            <div class="gil-sub">Pháp chế Kế toán &amp; Thuế</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div class="gil-nav-section">Đơn vị đang làm việc</div>', unsafe_allow_html=True)
    company_map = {c["id"]: c for c in st.session_state.companies}
    chosen_cid = st.selectbox(
        "Chọn doanh nghiệp",
        options=[c["id"] for c in st.session_state.companies],
        format_func=lambda cid: company_map[cid]["companyName"],
        index=[c["id"] for c in st.session_state.companies].index(st.session_state.active_company_id),
        label_visibility="collapsed",
    )
    if chosen_cid != st.session_state.active_company_id:
        st.session_state.active_company_id = chosen_cid
        storage.save_state("active_company_id", chosen_cid)
        load_company_scoped_state(chosen_cid)
        st.rerun()

    active_profile = get_active_profile()
    st.caption(
        f"{BUSINESS_TYPE_LABELS[active_profile['businessType']]} · "
        f"{REVENUE_LABELS[active_profile['revenueTier']]} · "
        f"{REGIME_LABELS[active_profile['regime']]}"
    )

    st.markdown('<div class="gil-nav-section">Điều hướng</div>', unsafe_allow_html=True)
    nav_page = st.radio(
        "Danh mục",
        [
            "Tác nghiệp hàng ngày",
            "Văn bản pháp luật",
            "Đối chiếu & Liên kết",
            "Công cụ & Quét hóa đơn",
            "Lịch thuế & Biểu mẫu",
            "Tra cứu nghiệp vụ",
            "Nguồn tin & Quản trị",
        ],
        label_visibility="collapsed",
    )

    st.divider()
    with st.expander("Quản lý hồ sơ doanh nghiệp", expanded=False):
        with st.form("edit_active_company_form"):
            c_name = st.text_input("Tên đơn vị", value=active_profile["companyName"])
            b_type = st.selectbox(
                "Lĩnh vực",
                options=list(BUSINESS_TYPE_LABELS.keys()),
                format_func=lambda k: BUSINESS_TYPE_LABELS[k],
                index=list(BUSINESS_TYPE_LABELS.keys()).index(active_profile["businessType"]),
            )
            r_tier = st.selectbox(
                "Quy mô doanh thu",
                options=list(REVENUE_LABELS.keys()),
                format_func=lambda k: REVENUE_LABELS[k],
                index=list(REVENUE_LABELS.keys()).index(active_profile["revenueTier"]),
            )
            regime = st.selectbox(
                "Chế độ kế toán",
                options=list(REGIME_LABELS.keys()),
                format_func=lambda k: REGIME_LABELS[k],
                index=list(REGIME_LABELS.keys()).index(active_profile["regime"]),
            )
            c_btn1, c_btn2 = st.columns(2)
            upd_co = c_btn1.form_submit_button("Lưu sửa", use_container_width=True)
            add_co = c_btn2.form_submit_button("Thêm mới", use_container_width=True)
            if upd_co:
                for idx, co in enumerate(st.session_state.companies):
                    if co["id"] == active_profile["id"]:
                        st.session_state.companies[idx] = {
                            "id": co["id"],
                            "companyName": c_name.strip() or co["companyName"],
                            "businessType": b_type,
                            "revenueTier": r_tier,
                            "regime": regime,
                        }
                        break
                storage.save_companies(st.session_state.companies)
                st.rerun()
            if add_co:
                new_co = {
                    "id": f"co-{uuid.uuid4().hex[:8]}",
                    "companyName": c_name.strip() or "Đơn vị mới",
                    "businessType": b_type,
                    "revenueTier": r_tier,
                    "regime": regime,
                }
                st.session_state.companies.append(new_co)
                storage.save_companies(st.session_state.companies)
                st.session_state.active_company_id = new_co["id"]
                storage.save_state("active_company_id", new_co["id"])
                load_company_scoped_state(new_co["id"])
                st.rerun()

        if len(st.session_state.companies) > 1 and st.button("Xóa đơn vị đang chọn", use_container_width=True):
            st.session_state.companies = [c for c in st.session_state.companies if c["id"] != active_profile["id"]]
            storage.save_companies(st.session_state.companies)
            st.session_state.active_company_id = st.session_state.companies[0]["id"]
            storage.save_state("active_company_id", st.session_state.active_company_id)
            load_company_scoped_state(st.session_state.active_company_id)
            st.rerun()

    with st.expander("Tùy chọn API mở rộng", expanded=False):
        st.caption("Không bắt buộc. Ứng dụng vận hành đầy đủ ở chế độ nội bộ.")
        key_val = st.text_input(
            "Gemini API Key",
            value=st.session_state.get("gemini_api_key", ""),
            type="password",
            placeholder="AIza...",
        )
        st.session_state["gemini_api_key"] = key_val


# =========================================================================
# 5. MAIN VIEWS
# =========================================================================
regs = st.session_state.regulations
profile = get_active_profile()
all_tasks = get_all_tasks()
done_tasks = sum(1 for t in all_tasks if st.session_state.checked_tasks.get(t["id"]))
matching_count = sum(1 for r in regs if is_matching_profile(r, profile))
distinct_cats = len({r.get("category") for r in regs if r.get("category")})
pct_done = round(done_tasks / len(all_tasks) * 100) if all_tasks else 0

# -------------------------------------------------------------------------
# VIEW 0: TÁC NGHIỆP HÀNG NGÀY (3 CÂY QUYẾT ĐỊNH + SỔ TAY 16 TÌNH HUỐNG)
# -------------------------------------------------------------------------
if nav_page == "Tác nghiệp hàng ngày":
    render_page_header(
        "Trợ lý tác nghiệp",
        "Xử lý công việc kế toán trong 60 giây",
        f"Ra quyết định nhanh cho <strong>{esc(profile['companyName'])}</strong> ({esc(REGIME_LABELS[profile['regime']])}): "
        "chốt được trừ hay bị loại, chứng từ cần kẹp, bút toán Nợ/Có và tin nhắn copy gửi Zalo/Email.",
    )

    tab_tree, tab_book = st.tabs(
        ["Cây Quyết định Tức thì (60 giây)", f"Sổ tay {len(_playbooks.DAILY_PLAYBOOKS)} Tình huống mẫu"]
    )

    with tab_tree:
        dt1, dt2, dt3 = st.tabs(
            [
                "1. Duyệt Chi phí & Hóa đơn đầu vào",
                "2. Xử lý Hóa đơn sai sót (NĐ 70)",
                "3. Nhân sự, TNCN & BHXH (Luật 41)",
            ]
        )

        with dt1:
            dl, dr = st.columns([1.05, 1.35], gap="large")
            with dl:
                exp_type = st.selectbox(
                    "Loại khoản chi đang duyệt",
                    [
                        "Mua hàng hóa / dịch vụ thông thường",
                        "Tiếp khách / Phúc lợi / Trang phục nhân viên",
                        "Mua quảng cáo / Phần mềm nước ngoài (FB, Google, SaaS)",
                        "Thuê nhà / Văn phòng của cá nhân",
                        "Mua hàng hóa / nông sản của cá nhân không kinh doanh",
                    ],
                )
                exp_amt = st.number_input("Giá trị thanh toán gồm VAT (triệu đồng)", min_value=0.0, value=6.2, step=0.5)
                exp_pay = st.selectbox(
                    "Phương thức thanh toán",
                    [
                        "Chuyển khoản ngân hàng",
                        "Thẻ ngân hàng / Ví điện tử",
                        "Bù trừ công nợ có biên bản",
                        "Tiền mặt",
                        "Nộp tiền mặt vào TK bên bán",
                    ],
                )
                exp_same_day = st.checkbox("Có mua nhiều hóa đơn cùng ngày cùng NCC cộng gộp ≥ 5 triệu?", value=False)
                exp_has_inv = st.checkbox("Có hóa đơn GTGT điện tử hợp pháp?", value=True)

            dec = decide_expense_approval(exp_type, exp_amt, exp_pay, same_day_ge_5m=exp_same_day, has_invoice=exp_has_inv)
            box_c = "gil-term-ok" if dec["risk_level"] == "ok" else "gil-term-err"
            with dr:
                steps_html = "".join(f"<li>{esc(s)}</li>" for s in dec["action_steps"])
                st.markdown(
                    f"""
                    <div class="{box_c}">
                      <div class="gil-term-kicker">{esc(dec['law_ref'])}</div>
                      <div class="gil-term-row"><span>Thuế GTGT đầu vào</span><strong>{'Đạt' if dec['risk_level'] == 'ok' else 'Cần xử lý'}</strong></div>
                      <div class="gil-term-foot" style="margin-top:4px;"><strong>GTGT:</strong> {esc(dec['vat_status'])}</div>
                      <div class="gil-term-foot" style="margin-top:6px;"><strong>TNDN:</strong> {esc(dec['cit_status'])}</div>
                      <div class="gil-section-lbl" style="margin-top:12px;">Việc cần làm ngay</div>
                      <ul class="gil-bullet-list" style="margin-bottom:6px;">{steps_html}</ul>
                      <div class="gil-section-lbl">Định khoản Nợ / Có</div>
                      <div style="font-family:'IBM Plex Mono',monospace;font-size:12px;background:#F7F6F2;border:1px solid #E8E6DF;border-radius:5px;padding:9px 11px;white-space:pre-line;">{esc(dec['accounting_entry'])}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                st.markdown('<div class="gil-section-lbl">Chứng từ bắt buộc kẹp cùng phiếu chi</div>', unsafe_allow_html=True)
                for idx_c, rdoc in enumerate(dec["required_docs"]):
                    st.checkbox(rdoc, key=f"dt1_doc_{idx_c}_{exp_type[:8]}")
                st.markdown('<div class="gil-section-lbl">Tin nhắn gửi Sếp / Nhân viên (Copy 1 chạm)</div>', unsafe_allow_html=True)
                st.code(dec["zalo_message"], language="text")

        with dt2:
            il, ir = st.columns([1.05, 1.35], gap="large")
            with il:
                err_type = st.selectbox(
                    "Hóa đơn điện tử bị sai nội dung gì?",
                    [
                        "Sai Mã số thuế (MST) người mua",
                        "Sai Số tiền / Đơn giá / Thuế suất",
                        "Sai Tên hàng hóa / Số lượng / Đơn vị tính",
                        "Chỉ sai Tên hoặc Địa chỉ người mua (ĐÚNG MST và số tiền)",
                    ],
                )
                sent_buyer = st.checkbox("Đã gửi hóa đơn cho người mua?", value=True)
                decl_tax = st.checkbox("Đã kê khai hóa đơn này lên tờ khai thuế GTGT?", value=False)
            idec = decide_invoice_error_handling(err_type, sent_to_buyer=sent_buyer, declared_tax=decl_tax)
            ibox = "gil-term-ok" if idec["risk_level"] == "ok" else "gil-term-err"
            with ir:
                isteps = "".join(f"<li>{esc(s)}</li>" for s in idec["steps"])
                st.markdown(
                    f"""
                    <div class="{ibox}">
                      <div class="gil-term-kicker">{esc(idec['law_ref'])}</div>
                      <div style="font-size:16px;font-weight:700;color:#111827;margin:6px 0 10px 0;">{esc(idec['title'])}</div>
                      <ul class="gil-bullet-list">{isteps}</ul>
                      <div class="gil-note-box"><strong>Lưu ý kê khai thuế:</strong> {esc(idec['tax_note'])}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if idec["need_minutes"]:
                    bb_name, bb_bytes = build_docx_from_template("invoice_error_minutes", profile)
                    st.download_button(
                        f"Tải ngay Biên bản thỏa thuận (.docx) cho {profile['companyName']}",
                        data=bb_bytes,
                        file_name=bb_name,
                        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        type="primary",
                        use_container_width=True,
                    )
                st.markdown('<div class="gil-section-lbl">Tin nhắn gửi khách hàng / đối tác (Copy 1 chạm)</div>', unsafe_allow_html=True)
                st.code(idec["zalo_message"], language="text")

        with dt3:
            hl, hr = st.columns([1.05, 1.35], gap="large")
            with hl:
                w_type = st.selectbox(
                    "Đối tượng nhân sự",
                    [
                        "Hợp đồng lao động xác định / không xác định thời hạn (≥ 1 tháng)",
                        "Thử việc riêng lẻ (< 3 tháng) / Cộng tác viên / Thời vụ",
                        "Lao động không trọn thời gian (Part-time)",
                        "Giám đốc / Người quản lý KHÔNG hưởng lương",
                    ],
                )
                w_inc = st.number_input("Thu nhập chi trả / tháng hoặc lần (triệu đồng)", min_value=0.0, value=3.5, step=0.5)
                w_ck08 = st.checkbox("Cá nhân đủ điều kiện & đã ký Cam kết Mẫu 08/CK-TNCN?", value=False)
            hdec = decide_hr_payroll_tax(w_type, w_inc, has_commitment_08=w_ck08)
            hbox = "gil-term-ok" if hdec["risk_level"] == "ok" else "gil-term-err"
            with hr:
                hdocs = "".join(f"<li>{esc(d)}</li>" for d in hdec["required_docs"])
                st.markdown(
                    f"""
                    <div class="{hbox}">
                      <div class="gil-term-kicker">{esc(hdec['law_ref'])}</div>
                      <div class="gil-term-foot" style="margin-top:6px;"><strong>Nghĩa vụ BHXH:</strong> {esc(hdec['bhxh_status'])}</div>
                      <div class="gil-term-foot" style="margin-top:6px;"><strong>Nghĩa vụ Thuế TNCN:</strong> {esc(hdec['pit_status'])}</div>
                      <div class="gil-section-lbl" style="margin-top:12px;">Hồ sơ cần thu đủ</div>
                      <ul class="gil-bullet-list">{hdocs}</ul>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                st.markdown('<div class="gil-section-lbl">Tin nhắn gửi HCNS / Nhân sự (Copy 1 chạm)</div>', unsafe_allow_html=True)
                st.code(hdec["zalo_message"], language="text")

    with tab_book:
        pf1, pf2 = st.columns([2.2, 1.2])
        pb_query = pf1.text_input(
            "Tìm tình huống công việc",
            placeholder="Nhập tình huống (VD: thue nha, sai ma so thue, tiep khach, quang cao facebook, 5 trieu, giam doc...)",
            label_visibility="collapsed",
        )
        pb_domain = pf2.selectbox(
            "Phần hành kế toán",
            options=PLAYBOOK_DOMAINS,
            label_visibility="collapsed",
        )

        matched_pbs = search_playbooks(pb_query, pb_domain)
        st.caption(f"Tìm thấy **{len(matched_pbs)}** tình huống nghiệp vụ thực tế.")

        if not matched_pbs:
            st.info("Không tìm thấy tình huống khớp trực tiếp. Bạn thử từ khóa ngắn hơn (VD: `5 trieu`, `thue nha`, `hoa don sai`, `bhxh`, `nha thau`).")
        else:
            pb_col_l, pb_col_r = st.columns([1.15, 2.35], gap="large")
            pb_map = {p["id"]: p for p in matched_pbs}

            with pb_col_l:
                st.markdown('<div class="gil-section-lbl">Chọn tình huống đang xử lý</div>', unsafe_allow_html=True)
                with st.container(height=540, border=True):
                    sel_pb_id = st.radio(
                        "Chọn tình huống",
                        options=list(pb_map.keys()),
                        format_func=lambda pid: f"[{pb_map[pid]['domain']}] {truncate_clean(pb_map[pid]['title'], 62)}",
                        label_visibility="collapsed",
                    )

            with pb_col_r:
                pb = pb_map[sel_pb_id]
                verdict_cls = "gil-term-err" if any(k in pb["verdict"].upper() for k in ("KHÔNG ĐƯỢC", "RỦI RO CAO", "BẮT BUỘC")) else "gil-term-ok"
                st.markdown(
                    f"""
                    <div class="gil-pane">
                      <div class="gil-meta-row">
                        <span class="gil-code">{esc(pb['doc_code'])}</span>
                        <span class="gil-pill">{esc(pb['domain'])}</span>
                      </div>
                      <h2 class="gil-doc-h2">{esc(pb['title'])}</h2>
                      <div class="{verdict_cls}" style="margin:12px 0 16px 0;padding:13px 16px;">
                        <div class="gil-term-kicker">Kết luận xử lý nhanh</div>
                        <div style="font-size:14px;font-weight:600;color:#111827;margin-top:4px;line-height:1.5;">{esc(pb['verdict'])}</div>
                      </div>
                      <div class="gil-section-lbl">Trích dẫn điều khoản căn cứ</div>
                      <div class="gil-note-box" style="margin-top:0;">{esc(pb['legal_excerpt'])}</div>
                      <div class="gil-section-lbl">Định khoản Nợ / Có mẫu ({esc(REGIME_LABELS[profile['regime']])})</div>
                      <div style="font-family:'IBM Plex Mono',monospace;font-size:12.5px;background:#F7F6F2;border:1px solid #E8E6DF;border-radius:6px;padding:12px 14px;line-height:1.65;color:#0F172A;white-space:pre-line;">{esc(pb['accounting_entry'])}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                st.markdown('<div class="gil-section-lbl">Bộ chứng từ bắt buộc kẹp hồ sơ (tick rà soát trước khi lưu)</div>', unsafe_allow_html=True)
                for idx_d, doc_item in enumerate(pb.get("required_docs") or []):
                    st.checkbox(doc_item, key=f"pb_doc_{pb['id']}_{idx_d}")

                st.markdown('<div class="gil-section-lbl">Mẫu câu giải trình chuẩn (bấm biểu tượng góc phải để Copy)</div>', unsafe_allow_html=True)
                st.code(pb["explanation_template"], language="text")

                st.markdown('<div class="gil-section-lbl">Mở toàn văn bản gốc để đối chiếu</div>', unsafe_allow_html=True)
                ft_links = build_official_fulltext_links(pb["doc_code"], pb["title"])
                lk_cols = st.columns(len(ft_links))
                for col_btn, (lbl, url) in zip(lk_cols, ft_links):
                    col_btn.link_button(f"{lbl} ↗", url, use_container_width=True)

# -------------------------------------------------------------------------
# VIEW 1: VĂN BẢN PHÁP LUẬT (TÁCH SẠCH KHO LUẬT QPPL & ĐIỂM TIN RSS + 3 LỚP)
# -------------------------------------------------------------------------
elif nav_page == "Văn bản pháp luật":
    qppl_regs = [r for r in regs if not r.get("isAutoSynced")]
    rss_regs = [r for r in regs if r.get("isAutoSynced")]

    render_page_header(
        "Hậu phương kiểm chứng pháp lý",
        "Kho Văn bản Quy phạm Pháp luật & Điểm tin Chính sách",
        f"Đã tách sạch <strong>{len(qppl_regs)} văn bản Luật / Nghị định / Thông tư</strong> khỏi <strong>{len(rss_regs)} điểm tin RSS</strong> · "
        f"Đang áp dụng hồ sơ <strong>{esc(profile['companyName'])}</strong>.",
    )

    tab_qppl, tab_news = st.tabs(
        [f"Kho Văn bản QPPL ({len(qppl_regs)})", f"Điểm tin Chính sách mới — RSS ({len(rss_regs)})"]
    )

    with tab_qppl:
        f1, f2, f3, f4 = st.columns([2.2, 1.2, 1.1, 1.0])
        search_q = f1.text_input(
            "Tìm văn bản",
            placeholder="Tìm có dấu hoặc không dấu (VD: 99/2025, hoa don 5 trieu, khau hao, du phong...)",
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
                "all": "Mọi hiệu lực",
                "active": "Đang hiệu lực",
                "upcoming": "Sắp hiệu lực",
            }[k],
            label_visibility="collapsed",
        )
        ref_date = f4.date_input("Mốc thời gian", value=date.today(), label_visibility="collapsed")

        bar1, bar2 = st.columns([2.2, 1.8])
        only_match = bar1.checkbox("Chỉ hiện văn bản trọng yếu (Rất cao) tác động trực tiếp đến đơn vị", value=False)
        view_mode = bar2.radio(
            "Chế độ xem",
            ["Đọc 3 lớp (2 cột)", "Bảng rút gọn"],
            horizontal=True,
            label_visibility="collapsed",
        )

        filtered = []
        for reg in qppl_regs:
            if cat_filter != "all" and reg.get("category") != cat_filter:
                continue
            if only_match and (not is_matching_profile(reg, profile) or reg.get("impactLevel") != "Rất cao"):
                continue
            st_code, st_label = get_effective_status(reg.get("effectiveDate"), as_of=ref_date)
            if status_filter != "all" and st_code != status_filter:
                continue
            if not regulation_matches_query(reg, search_q):
                continue
            filtered.append((reg, st_code, st_label))

        st.caption(f"Hiển thị **{len(filtered)}/{len(qppl_regs)}** văn bản QPPL tại mốc **{ref_date.strftime('%d/%m/%Y')}**.")

        if not filtered:
            st.info("Không có văn bản QPPL nào phù hợp với điều kiện lọc hiện tại.")
        elif view_mode == "Bảng rút gọn":
            table_rows = [
                {
                    "Số hiệu": r["code"],
                    "Trích yếu": r["title"],
                    "Lĩnh vực": r["categoryLabel"],
                    "Hiệu lực": r["effectiveDate"],
                    "Trạng thái": st_lbl,
                    "Mức độ": r["impactLevel"],
                    "Tác động": "Trực tiếp" if is_matching_profile(r, profile) else "Tham khảo",
                }
                for r, _, st_lbl in filtered
            ]
            st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)
        else:
            col_list, col_detail = st.columns([1.18, 2.32], gap="large")
            reg_items = {r["id"]: (r, sc, sl) for r, sc, sl in filtered}
            reg_ids = list(reg_items.keys())

            with col_list:
                st.markdown('<div class="gil-section-lbl">Danh sách văn bản (cuộn để chọn)</div>', unsafe_allow_html=True)
                with st.container(height=580, border=True):
                    selected_rid = st.radio(
                        "Chọn văn bản đọc chi tiết",
                        options=reg_ids,
                        format_func=lambda rid: f"{reg_items[rid][0]['code']} — {truncate_clean(reg_items[rid][0]['title'], 48)}",
                        label_visibility="collapsed",
                    )

            with col_detail:
                reg, st_code, st_label = reg_items[selected_rid]
                matched = is_matching_profile(reg, profile)
                is_saved = reg["id"] in st.session_state.bookmarks
                impact_cls = "gil-pill-high" if reg.get("impactLevel") == "Rất cao" else "gil-pill"
                status_cls = "gil-pill-warn" if st_code == "upcoming" else "gil-pill"
                match_html = '<span class="gil-pill-ok">Tác động trực tiếp</span>' if matched else ""

                st.markdown(
                    f"""
                    <div class="gil-pane" style="padding:18px 22px;margin-bottom:10px;">
                      <div class="gil-meta-row">
                        <span class="gil-code">{esc(reg['code'])}</span>
                        <span class="gil-pill">{esc(reg['categoryLabel'])}</span>
                        <span class="{impact_cls}">Mức độ: {esc(reg['impactLevel'])}</span>
                        <span class="{status_cls}">{esc(st_label)}</span>
                        {match_html}
                      </div>
                      <h2 class="gil-doc-h2" style="margin-bottom:4px;">{esc(reg['title'])}</h2>
                      <div class="gil-doc-dates" style="margin-bottom:0;">
                        Cơ quan ban hành: <strong>{esc(reg['issuer'])}</strong> &nbsp;·&nbsp;
                        Ban hành: <strong>{esc(reg['issueDate'])}</strong> &nbsp;·&nbsp;
                        Hiệu lực: <strong>{esc(reg['effectiveDate'])}</strong>
                      </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                l1, l2, l3 = st.tabs(
                    ["Lớp 1: Tác động & Hành động", "Lớp 2: Điều khoản & Đối chiếu", "Lớp 3: Toàn văn gốc"]
                )

                with l1:
                    bullets_html = "".join(f"<li>{esc(h)}</li>" for h in (reg.get("highlights") or []))
                    tip_html = (
                        f'<div class="gil-note-box"><strong>Lưu ý thực hành cho kế toán:</strong> {esc(reg["accountingTip"])}</div>'
                        if reg.get("accountingTip")
                        else ""
                    )
                    st.markdown(
                        f'<p class="gil-doc-body">{esc(reg["summary"])}</p>'
                        f'<div class="gil-section-lbl">Điểm mới trọng yếu</div>'
                        f'<ul class="gil-bullet-list">{bullets_html}</ul>{tip_html}',
                        unsafe_allow_html=True,
                    )
                    b_a1, b_a2 = st.columns(2)
                    if b_a1.button(
                        "Đã đánh dấu theo dõi" if is_saved else "Đánh dấu theo dõi",
                        key=f"bm_{reg['id']}",
                        type="secondary" if is_saved else "primary",
                        use_container_width=True,
                    ):
                        if is_saved:
                            st.session_state.bookmarks.remove(reg["id"])
                        else:
                            st.session_state.bookmarks.append(reg["id"])
                        storage.save_company_state(profile["id"], "bookmarks", st.session_state.bookmarks)
                        st.rerun()
                    if b_a2.button("Đẩy việc từ văn bản vào Checklist", key=f"push_chk_{reg['id']}", use_container_width=True):
                        existing_t = {t["text"] for t in st.session_state.custom_tasks}
                        pushed_n = 0
                        for chk_item in reg.get("checklist") or []:
                            txt = chk_item.get("text", "").strip()
                            if txt and txt not in existing_t:
                                st.session_state.custom_tasks.append(
                                    {"id": f"law-{uuid.uuid4().hex[:8]}", "regCode": reg["code"], "text": txt}
                                )
                                existing_t.add(txt)
                                pushed_n += 1
                        storage.save_company_state(profile["id"], "custom_tasks", st.session_state.custom_tasks)
                        st.success(f"Đã chuyển {pushed_n} đầu việc sang Danh mục kiểm soát của {profile['companyName']}.")

                    note_key = f"quick_note_{profile['id']}_{reg['id']}"
                    st.text_area(
                        f"Ghi chú áp dụng nội bộ ({profile['companyName']})",
                        value=st.session_state.notes.get(reg["id"], ""),
                        key=note_key,
                        height=75,
                        placeholder="Ghi nhận hướng áp dụng riêng của công ty cho văn bản này...",
                        on_change=on_change_note,
                        args=(reg["id"], note_key),
                    )

                with l2:
                    if reg.get("diffs"):
                        for idx_d, d in enumerate(reg["diffs"], start=1):
                            st.markdown(
                                f"""
                                <div class="gil-diff-wrap">
                                  <div class="gil-diff-head">
                                    <span class="gil-diff-topic">{idx_d}. {esc(d.get('topic', ''))}</span>
                                    <span class="gil-diff-cite">{esc(d.get('citation', ''))}</span>
                                  </div>
                                  <div class="gil-diff-cols">
                                    <div class="gil-diff-old">
                                      <div class="gil-diff-lbl gil-diff-lbl-old">Trước đây</div>
                                      <p class="gil-diff-txt">{esc(d.get('oldRule', ''))}</p>
                                    </div>
                                    <div class="gil-diff-new">
                                      <div class="gil-diff-lbl gil-diff-lbl-new">Mới áp dụng</div>
                                      <p class="gil-diff-txt">{esc(d.get('newRule', ''))}</p>
                                    </div>
                                  </div>
                                </div>
                                """,
                                unsafe_allow_html=True,
                            )
                    else:
                        st.info("Văn bản này chưa có bảng đối chiếu chi tiết.")
                    cite_txt = f"Căn cứ {reg['code']} ({reg['title']}, hiệu lực từ {reg['effectiveDate']}): {reg['summary']}"
                    st.markdown('<div class="gil-section-lbl">Mẫu trích dẫn pháp lý (Copy 1 chạm)</div>', unsafe_allow_html=True)
                    st.code(cite_txt, language="text")

                with l3:
                    st.markdown('<div class="gil-section-lbl">Mở toàn văn trên cổng chính thống</div>', unsafe_allow_html=True)
                    ft_links = build_official_fulltext_links(reg["code"], reg["title"])
                    lk_c = st.columns(len(ft_links))
                    for col_btn, (lbl, url) in zip(lk_c, ft_links):
                        col_btn.link_button(f"{lbl} ↗", url, use_container_width=True)

                    st.divider()
                    stored_ft = storage.load_fulltext(reg["id"])
                    st.markdown('<div class="gil-section-lbl">Tủ Toàn văn lưu trực tiếp trong app (PDF / TXT)</div>', unsafe_allow_html=True)
                    up_ft = st.file_uploader(
                        f"Đính kèm file toàn văn PDF/TXT cho {reg['code']} (tự tách theo từng Điều & tô vàng khi tìm)",
                        type=["pdf", "txt"],
                        key=f"up_ft_{reg['id']}",
                    )
                    if up_ft is not None and st.button("Lưu toàn văn vào kho", key=f"save_ft_{reg['id']}", type="primary"):
                        try:
                            if up_ft.name.lower().endswith(".pdf"):
                                extracted = "\n".join(p.extract_text() or "" for p in PdfReader(up_ft).pages[:80]).strip()
                            else:
                                extracted = up_ft.read().decode("utf-8", errors="ignore").strip()
                            if extracted:
                                storage.save_fulltext(reg["id"], extracted)
                                st.success(f"Đã lưu toàn văn ({len(extracted):,} ký tự) cho {reg['code']}.")
                                st.rerun()
                            else:
                                st.error("Không trích xuất được chữ từ tệp tải lên.")
                        except Exception as exc:
                            st.error(f"Lỗi đọc tệp toàn văn: {exc}")

                    if stored_ft:
                        ft_kw = st.text_input(
                            "Tìm & tô vàng từ khóa trong toàn văn",
                            placeholder="Nhập từ khóa muốn tìm ngay trong toàn văn (VD: 5 triệu, khấu trừ, thời điểm...)",
                            key=f"ft_kw_{reg['id']}",
                        )
                        articles = parse_fulltext_articles(stored_ft)
                        if ft_kw.strip():
                            kw_norm = strip_accents(ft_kw)
                            articles = [a for a in articles if kw_norm in strip_accents(f"{a['header']} {a['body']}")]
                        if not articles:
                            st.info("Không tìm thấy từ khóa trong toàn văn đã lưu.")
                        else:
                            art_idx = st.selectbox(
                                f"Nhảy tới Điều / Mục ({len(articles)} mục khớp)",
                                options=list(range(len(articles))),
                                format_func=lambda i: truncate_clean(articles[i]["header"], 85),
                                key=f"ft_art_{reg['id']}",
                            )
                            chosen_art = articles[art_idx]
                            body_hl = highlight_keyword_html(chosen_art["body"], ft_kw)
                            st.markdown(
                                f'<div class="gil-pane" style="max-height:360px;overflow-y:auto;font-size:13.5px;line-height:1.7;">'
                                f'<strong>{esc(chosen_art["header"])}</strong><br/><br/>{body_hl}</div>',
                                unsafe_allow_html=True,
                            )
                    else:
                        st.caption("Chưa đính kèm file toàn văn cục bộ cho văn bản này. Bạn có thể bấm 1 trong 3 nút cổng chính thống ở trên hoặc tải file PDF/TXT vào để đọc và tìm kiếm theo từng Điều ngay tại đây.")

    with tab_news:
        nc1, nc2 = st.columns([2.6, 1.4])
        nc1.caption("Tập hợp riêng các tin chính sách mới tự động đồng bộ từ Công báo Chính phủ và báo chí kinh tế (tách biệt khỏi Kho Văn bản QPPL).")
        if nc2.button("Đồng bộ tin mới (RSS)", type="primary", use_container_width=True):
            with st.spinner("Đang quét Công báo Chính phủ & nguồn tin chính thống..."):
                updated_regs, added_n, sync_errs = sync_all_feeds_into_regulations(st.session_state.regulations)
                if added_n > 0:
                    st.session_state.regulations = updated_regs
                    persist_regulations()
                    st.success(f"Đã tự động bổ sung {added_n} điểm tin mới.")
                    st.rerun()
                elif sync_errs:
                    st.warning(f"Một số nguồn chưa phản hồi: {sync_errs[0]}")
                else:
                    st.info("Điểm tin đã ở trạng thái mới nhất.")

        if not rss_regs:
            st.info("Chưa có điểm tin RSS nào. Bấm Đồng bộ tin mới (RSS) để cập nhật.")
        else:
            for r in rss_regs:
                src = sanitize_link(r.get("sourceUrl"))
                link_html = f'<a href="{src}" target="_blank" style="color:#0F766E;font-weight:600;text-decoration:none;">Đọc bài gốc ↗</a>' if src else ""
                st.markdown(
                    f"""
                    <div class="gil-card-compact">
                      <div class="gil-meta-row">
                        <span class="gil-code">{esc(r['code'])}</span>
                        <span class="gil-pill">{esc(r['categoryLabel'])}</span>
                        <span class="gil-pill">Ngày đăng: {esc(r['issueDate'])}</span>
                        {link_html}
                      </div>
                      <div class="gil-doc-title-sm">{esc(r['title'])}</div>
                      <p class="gil-doc-body" style="margin-bottom:0;">{esc(r['summary'])}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

# -------------------------------------------------------------------------
# VIEW 2: ĐỐI CHIẾU & SƠ ĐỒ LIÊN KẾT
# -------------------------------------------------------------------------
elif nav_page == "Đối chiếu & Liên kết":
    render_page_header(
        "Phân tích thay đổi",
        "Đối chiếu Cũ – Mới, Sơ đồ văn bản & Ánh xạ TT 99",
        "So sánh trực tiếp điều khoản sửa đổi, xem chuỗi văn bản Luật → Nghị định → Thông tư và bảng chuyển đổi TT 200 → TT 99/2025.",
    )

    tab_diff, tab_lineage, tab_map, tab_cmp, tab_journal = st.tabs(
        [
            "Đối chiếu điều khoản",
            "Sơ đồ liên kết văn bản",
            "Ánh xạ TT 200 → TT 99",
            "So sánh 2 văn bản / PDF",
            "Sổ tay bút toán mẫu",
        ]
    )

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
                f"Thay thế / Sửa đổi: {selected.get('replaces', 'Quy định cũ')} · Hiệu lực từ {selected['effectiveDate']}"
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

    with tab_lineage:
        st.caption("Chuỗi văn bản pháp quy theo từng sắc thuế giúp rà soát đầy đủ từ Luật gốc tới Nghị định và Thông tư hướng dẫn.")
        for item in DOCUMENT_LINEAGES:
            nodes_html = "".join(
                f"""
                <div class="gil-chain-node">
                  <div class="gil-chain-lvl">{esc(n['level'])}</div>
                  <div class="gil-chain-code">{esc(n['code'])}</div>
                  <div class="gil-chain-note">{esc(n['note'])}</div>
                </div>
                """
                for n in item["chain"]
            )
            st.markdown(
                f"""
                <div class="gil-lineage-box">
                  <div class="gil-lineage-title">{esc(item['domain'])}</div>
                  <div class="gil-chain">{nodes_html}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with tab_map:
        st.caption("Tra cứu nhanh các điểm thay đổi trọng tâm khi chuyển đổi từ Thông tư 200/2014/TT-BTC sang Thông tư 99/2025/TT-BTC.")
        map_q = st.text_input(
            "Tìm ánh xạ",
            placeholder="Nhập không dấu (VD: 215, 82112, 134, quy che, ngoai te...)",
            label_visibility="collapsed",
        )
        q_norm = strip_accents(map_q)
        rows = [
            m
            for m in TT200_TO_TT99_MAPPING
            if not q_norm or q_norm in strip_accents(f"{m['group']} {m['tt200']} {m['tt99']} {m['note']}")
        ]
        if not rows:
            st.info("Không tìm thấy mục ánh xạ TT 200 → TT 99 phù hợp.")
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

    with tab_cmp:
        st.caption("Dán 2 đoạn điều khoản hoặc tải lên 2 file PDF (văn bản cũ & mới) để so sánh tự động từng dòng thay đổi.")
        if st.button("Nạp đoạn mẫu so sánh (NĐ cũ vs NĐ 181/2025)", key="load_diff_sample"):
            st.session_state["diff_old_txt"] = (
                "Điều kiện khấu trừ thuế GTGT đầu vào:\n"
                "1. Có hóa đơn giá trị gia tăng hợp pháp của hàng hóa, dịch vụ mua vào.\n"
                "2. Có chứng từ thanh toán không dùng tiền mặt đối với hàng hóa, dịch vụ mua vào từ 20 triệu đồng trở lên.\n"
                "3. Trường hợp mua nhiều lần trong ngày có tổng giá trị từ 20 triệu đồng trở lên phải thanh toán qua ngân hàng."
            )
            st.session_state["diff_new_txt"] = (
                "Điều kiện khấu trừ thuế GTGT đầu vào:\n"
                "1. Có hóa đơn giá trị gia tăng hợp pháp của hàng hóa, dịch vụ mua vào.\n"
                "2. Có chứng từ thanh toán không dùng tiền mặt đối với hàng hóa, dịch vụ mua vào từ 5 triệu đồng trở lên (đã bao gồm thuế GTGT).\n"
                "3. Trường hợp mua nhiều lần trong cùng một ngày của cùng một người bán có tổng giá trị từ 5 triệu đồng trở lên phải thanh toán không dùng tiền mặt.\n"
                "4. Chứng từ bên mua nộp tiền mặt vào tài khoản của bên bán không được coi là thanh toán không dùng tiền mặt."
            )

        up_c1, up_c2 = st.columns(2)
        pdf_old = up_c1.file_uploader("Tải PDF văn bản Cũ (tùy chọn)", type=["pdf"], key="pdf_cmp_old")
        pdf_new = up_c2.file_uploader("Tải PDF văn bản Mới (tùy chọn)", type=["pdf"], key="pdf_cmp_new")
        if pdf_old is not None:
            try:
                st.session_state["diff_old_txt"] = "\n".join(p.extract_text() or "" for p in PdfReader(pdf_old).pages[:15])
            except Exception as exc:
                st.error(f"Lỗi đọc PDF cũ: {exc}")
        if pdf_new is not None:
            try:
                st.session_state["diff_new_txt"] = "\n".join(p.extract_text() or "" for p in PdfReader(pdf_new).pages[:15])
            except Exception as exc:
                st.error(f"Lỗi đọc PDF mới: {exc}")

        tx1, tx2 = st.columns(2)
        old_t = tx1.text_area("Nội dung Văn bản Cũ / Dự thảo 1", value=st.session_state.get("diff_old_txt", ""), height=180)
        new_t = tx2.text_area("Nội dung Văn bản Mới / Bản ban hành", value=st.session_state.get("diff_new_txt", ""), height=180)
        if old_t.strip() or new_t.strip():
            diff_html, d_stats = compute_text_diff_html(old_t, new_t)
            st.caption(
                f"Thống kê thay đổi: **{d_stats['changed']}** đoạn sửa đổi · "
                f"**{d_stats['added']}** dòng thêm mới · **{d_stats['removed']}** dòng bãi bỏ · "
                f"**{d_stats['equal']}** dòng giữ nguyên."
            )
            st.markdown(diff_html, unsafe_allow_html=True)

    with tab_journal:
        st.caption("Tra nhanh bút toán hạch toán mẫu (Nợ / Có) theo Thông tư 99/2025/TT-BTC và Thông tư 133/2016/TT-BTC.")
        j_q = st.text_input(
            "Tìm bút toán",
            placeholder="Tìm không dấu (VD: nha thau, 5 trieu, 215, 82112, bhxh, dieu chinh giam...)",
            label_visibility="collapsed",
        )
        jq_norm = strip_accents(j_q)
        matched_entries = [
            je
            for je in JOURNAL_ENTRIES
            if not jq_norm
            or jq_norm in strip_accents(f"{je['title']} {je['law']} {' '.join(je['entries'])} {je['note']}")
        ]
        if not matched_entries:
            st.info("Không tìm thấy bút toán phù hợp.")
        else:
            for je in matched_entries:
                entries_html = "<br/>".join(esc(line) for line in je["entries"])
                st.markdown(
                    f"""
                    <div class="gil-pane" style="padding:18px 20px;">
                      <div class="gil-meta-row">
                        <span class="gil-code">{esc(je['regime'])}</span>
                        <span class="gil-pill">{esc(je['law'])}</span>
                      </div>
                      <div class="gil-doc-title-sm" style="font-size:16px;margin-bottom:10px;">{esc(je['title'])}</div>
                      <div style="font-family:'IBM Plex Mono',monospace;font-size:12.5px;background:#F7F6F2;border:1px solid #E8E6DF;border-radius:6px;padding:12px 14px;line-height:1.7;color:#0F172A;">
                        {entries_html}
                      </div>
                      <div class="gil-note-box"><strong>Lưu ý:</strong> {esc(je['note'])}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

# -------------------------------------------------------------------------
# VIEW 3: CÔNG CỤ RÀ SOÁT & QUÉT HÓA ĐƠN (FINANCIAL TERMINAL LAYOUT)
# -------------------------------------------------------------------------
elif nav_page == "Công cụ & Quét hóa đơn":
    render_page_header(
        "Công cụ nghiệp vụ",
        "Quét rủi ro hóa đơn & Bộ công cụ tính thuế – đất đai KCN",
        "Kiểm tra tự động bảng kê hóa đơn mua vào theo NĐ 181/2025 và ước tính nhanh Thuế đất KCN, TNDN, GTGT (8%/10%), Nhà thầu, TNCN/BHXH, EBITDA và Tiền chậm nộp.",
    )

    t_audit, t_land, t_cit, t_vat, t_fct, t_pit, t_ebitda, t_pen, t_vatrate = st.tabs(
        [
            "Quét hóa đơn",
            "Thuế đất & Thuê đất KCN",
            "TNDN",
            "Khấu trừ GTGT",
            "Nhà thầu",
            "TNCN & BHXH",
            "EBITDA",
            "Chậm nộp",
            "Thuế suất & Hoàn GTGT",
        ]
    )

    with t_audit:
        st.caption(
            "Tự động phát hiện hóa đơn ≥ 5 triệu trả tiền mặt, nộp tiền mặt vào TK bên bán, "
            "nhiều hóa đơn cùng ngày cùng NCC cộng gộp ≥ 5 triệu, trùng số hóa đơn và sai định dạng MST."
        )
        ac1, ac2, ac3 = st.columns([2.2, 1.3, 1.3])
        up_inv = ac1.file_uploader("Tải bảng kê Excel/CSV", type=["xlsx", "csv"], label_visibility="collapsed")
        if ac2.button("Nạp bảng kê mẫu (12 HĐ)", type="primary", use_container_width=True):
            st.session_state.invoice_audit_df = build_sample_invoice_df()
        ac3.download_button(
            "Tải tệp mẫu bảng kê (CSV)",
            data=("\ufeff" + build_sample_invoice_df().to_csv(index=False)).encode("utf-8"),
            file_name="KeToanGil_MauBangKeHoaDon.csv",
            mime="text/csv",
            use_container_width=True,
        )

        if up_inv is not None:
            try:
                is_csv = up_inv.name.lower().endswith(".csv")
                st.session_state.invoice_audit_df = pd.read_csv(up_inv) if is_csv else pd.read_excel(up_inv)
            except Exception as exc:
                st.error(f"Không thể đọc tệp bảng kê: {exc}")

        if st.session_state.invoice_audit_df is not None:
            try:
                res_df, stat = audit_invoice_dataframe(st.session_state.invoice_audit_df)
                st.markdown(
                    f"""
                    <div class="gil-kpi-strip">
                      <div class="gil-kpi-cell">
                        <div class="gil-kpi-lbl">Tổng hóa đơn quét</div>
                        <div class="gil-kpi-num">{stat['total']}</div>
                        <div class="gil-kpi-meta">Hóa đơn đầu vào</div>
                      </div>
                      <div class="gil-kpi-cell">
                        <div class="gil-kpi-lbl">Rủi ro cao</div>
                        <div class="gil-kpi-num" style="color:#9F1239;">{stat['high_risk']}</div>
                        <div class="gil-kpi-meta">{stat['risk_value_million']:,.1f} trđ giá trị rủi ro</div>
                      </div>
                      <div class="gil-kpi-cell">
                        <div class="gil-kpi-lbl">Cảnh báo MST</div>
                        <div class="gil-kpi-num" style="color:#92400E;">{stat['warning']}</div>
                        <div class="gil-kpi-meta">Cần đối chiếu lại</div>
                      </div>
                      <div class="gil-kpi-cell">
                        <div class="gil-kpi-lbl">Hợp lệ cơ bản</div>
                        <div class="gil-kpi-num" style="color:#0F766E;">{stat['valid']}</div>
                        <div class="gil-kpi-meta">Đủ điều kiện sơ bộ</div>
                      </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                only_risk = st.checkbox("Chỉ hiển thị hóa đơn có rủi ro / cảnh báo", value=False)
                disp_df = res_df[res_df["Đánh giá"] != "Hợp lệ"] if only_risk else res_df
                st.dataframe(disp_df, use_container_width=True, hide_index=True)
                st.download_button(
                    "Xuất báo cáo rà soát rủi ro (CSV)",
                    data=("\ufeff" + res_df.to_csv(index=False)).encode("utf-8"),
                    file_name="KeToanGil_BaoCaoRuiRoHoaDon.csv",
                    mime="text/csv",
                )
            except Exception as exc:
                st.error(f"Lỗi phân tích bảng kê: {exc}")
        else:
            st.info("Bấm **Nạp bảng kê mẫu (12 HĐ)** để chạy thử ngay hoặc tải lên file bảng kê Excel/CSV của đơn vị.")

    with t_land:
        st.markdown('<div class="gil-section-lbl">1. Tính Thuế Sử dụng đất phi nông nghiệp (Luật 48/2010 & TT 153/2011 · Thuế suất 0,03%)</div>', unsafe_allow_html=True)
        ld1, ld2 = st.columns([1.1, 1.1], gap="large")
        with ld1:
            l_area_ha = st.number_input("Tổng diện tích đất KCN (ha)", min_value=0.0, value=196.0, step=5.0)
            l_exempt_pub = st.number_input("Tỷ lệ đất công cộng / giao thông / cây xanh miễn thuế (%)", min_value=0.0, max_value=100.0, value=30.0, step=1.0)
            l_price = st.number_input("Giá đất SXKD theo Bảng giá đất địa phương (đồng/m²)", min_value=0.0, value=1_500_000.0, step=100_000.0)
            l_disc = st.number_input("Tỷ lệ miễn giảm theo ưu đãi đầu tư (%, để 0 nếu không miễn)", min_value=0.0, max_value=100.0, value=0.0, step=10.0)
        with ld2:
            l_res = calc_non_agri_land_tax(l_area_ha, l_exempt_pub, l_price, exemption_pct=l_disc)
            st.markdown(
                f"""
                <div class="gil-term-ok">
                  <div class="gil-term-kicker">Mẫu 02/TK-SDDPNN · Hạn nộp 31/10 hàng năm</div>
                  <div class="gil-term-big">{l_res['net_tax_million']:,.1f} triệu đồng/năm</div>
                  <div class="gil-term-row"><span>Tổng diện tích dự án</span><strong>{l_res['total_m2']:,.0f} m²</strong></div>
                  <div class="gil-term-row"><span>Diện tích chịu thuế (sau trừ đất công cộng)</span><strong>{l_res['taxable_m2']:,.0f} m²</strong></div>
                  <div class="gil-term-row"><span>Thuế phát sinh (0,03%) trước miễn giảm</span><strong>{l_res['gross_tax_million']:,.1f} trđ</strong></div>
                  <div class="gil-term-foot">Khai bổ sung Mẫu 02/TK-SDDPNN trong 30 ngày khi có biến động diện tích đất được giao/cho thuê lại.</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.divider()
        st.markdown('<div class="gil-section-lbl">2. Tính Tiền thuê đất KCN hàng năm & Khấu trừ bồi thường GPMB (Luật Đất đai 31/2024 & NĐ 103/2024)</div>', unsafe_allow_html=True)
        lr1, lr2 = st.columns([1.1, 1.1], gap="large")
        with lr1:
            r_area_ha = st.number_input("Diện tích thuê đất trả tiền hàng năm (ha)", min_value=0.0, value=137.0, step=5.0)
            r_unit = st.number_input("Đơn giá thuê đất hàng năm (đồng/m²/năm)", min_value=0.0, value=18_000.0, step=1_000.0)
            r_gpmb = st.number_input("Tiền bồi thường GPMB được duyệt khấu trừ còn lại (tỷ đồng)", min_value=0.0, value=120.0, step=10.0)
            r_xdcb = st.checkbox("Đang trong thời gian miễn tiền thuê đất XDCB cơ bản (tối đa 3 năm)", value=False)
        with lr2:
            r_res = calc_ip_land_rent_and_gpmb(r_area_ha, r_unit, gpmb_deductible_billion=r_gpmb, in_construction_exemption=r_xdcb)
            st.markdown(
                f"""
                <div class="gil-term-ok">
                  <div class="gil-term-kicker">NĐ 103/2024/NĐ-CP · Tiền thuê đất phải nộp năm nay</div>
                  <div class="gil-term-big">{r_res['payable_this_year_billion']:,.2f} tỷ đồng</div>
                  <div class="gil-term-row"><span>Tiền thuê đất phát sinh/năm</span><strong>{r_res['annual_rent_billion']:,.2f} tỷ đồng</strong></div>
                  <div class="gil-term-row"><span>Số năm quy đổi khấu trừ GPMB</span><strong>{r_res['gpmb_equivalent_years']:,.1f} năm</strong></div>
                  <div class="gil-term-row"><span>Mỗi kỳ nộp (31/05 &amp; 31/10 — 50%/kỳ)</span><strong>{r_res['installment_50pct_billion']:,.2f} tỷ đồng</strong></div>
                  <div class="gil-term-foot">{esc(r_res['note'])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with t_cit:
        l_col, r_col = st.columns([1.1, 1.1], gap="large")
        with l_col:
            default_rev = REVENUE_DEFAULTS_BILLION.get(profile["revenueTier"], 12.0)
            rev = st.number_input("Tổng doanh thu năm (tỷ đồng)", min_value=0.0, value=default_rev, step=0.5)
            inc = st.number_input("Thu nhập tính thuế (triệu đồng)", min_value=0.0, value=800.0, step=10.0)
            has_rel = st.checkbox("Có quan hệ liên kết / công ty con với DN không đạt điều kiện SME", value=False)
        with r_col:
            cit = calc_cit(rev, inc, has_disqualifying_related_party=has_rel)
            st.markdown(
                f"""
                <div class="gil-term-ok">
                  <div class="gil-term-kicker">Luật Thuế TNDN 67/2025/QH15</div>
                  <div class="gil-term-big">{cit['tax_million']:,.1f} triệu đồng</div>
                  <div class="gil-term-row"><span>Thuế suất áp dụng</span><strong>{cit['rate']}%</strong></div>
                  <div class="gil-term-row"><span>Thu nhập tính thuế</span><strong>{inc:,.1f} trđ</strong></div>
                  <div class="gil-term-foot">{esc(cit['tier'])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with t_vat:
        l_col, r_col = st.columns([1.1, 1.1], gap="large")
        with l_col:
            vat_amt = st.number_input("Giá trị hóa đơn gồm VAT (triệu đồng)", min_value=0.0, value=6.5, step=0.5)
            same_day = st.number_input("Tổng mua cùng ngày cùng NCC (trđ, để 0 nếu chỉ 1 HĐ)", min_value=0.0, value=0.0, step=0.5)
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
        with r_col:
            vr = check_vat_deduction(vat_amt, method, same_day_total_million=same_day)
            t_cls = "gil-term-ok" if vr["eligible"] else "gil-term-err"
            st.markdown(
                f"""
                <div class="{t_cls}">
                  <div class="gil-term-kicker">Điều 26 Nghị định 181/2025/NĐ-CP</div>
                  <div class="gil-term-big">{esc(vr['title'])}</div>
                  <div class="gil-term-row"><span>Giá trị kiểm tra</span><strong>{max(vat_amt, same_day):,.1f} trđ</strong></div>
                  <div class="gil-term-row"><span>Phương thức</span><strong>{esc(method)}</strong></div>
                  <div class="gil-term-foot">{esc(vr['detail'])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with t_fct:
        l_col, r_col = st.columns([1.1, 1.1], gap="large")
        with l_col:
            fct_val = st.number_input("Giá trị hợp đồng (triệu đồng)", min_value=0.0, value=100.0, step=5.0)
            fct_type = st.selectbox("Loại giá hợp đồng", ["Net (bên VN chịu cả GTGT & TNDN)", "Gross (giá đã gồm thuế nhà thầu)"])
            fct_ind = st.selectbox("Nhóm ngành nghề / dịch vụ", list(FCT_INDUSTRY_RATES.keys()))
        with r_col:
            fr = calc_fct(fct_val, fct_type, fct_ind)
            st.markdown(
                f"""
                <div class="gil-term-ok">
                  <div class="gil-term-kicker">Thông tư 103/2014/TT-BTC · Tổng thuế nhà thầu</div>
                  <div class="gil-term-big">{fr['total_tax']:,.2f} triệu đồng</div>
                  <div class="gil-term-row"><span>Thuế TNDN ({fr['cit_rate']:.0f}%)</span><strong>{fr['cit_tax']:,.2f} trđ</strong></div>
                  <div class="gil-term-row"><span>Doanh thu tính TNDN</span><strong>{fr['cit_revenue']:,.2f} trđ</strong></div>
                  <div class="gil-term-row"><span>Thuế GTGT ({fr['vat_rate']:.0f}%)</span><strong>{fr['vat_tax']:,.2f} trđ</strong></div>
                  <div class="gil-term-row"><span>Doanh thu tính GTGT</span><strong>{fr['vat_revenue']:,.2f} trđ</strong></div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with t_pit:
        l_col, r_col = st.columns([1.1, 1.1], gap="large")
        region_bhtn_caps = {
            "Vùng II — Thuận Thành, Bắc Ninh (LTT 4,41 trđ · Trần BHTN 88,2 trđ)": 88.2,
            "Vùng I — Hà Nội, TP.HCM, Hải Phòng... (LTT 4,96 trđ · Trần BHTN 99,2 trđ)": 99.2,
            "Vùng III (LTT 3,86 trđ · Trần BHTN 77,2 trđ)": 77.2,
            "Vùng IV (LTT 3,45 trđ · Trần BHTN 69,0 trđ)": 69.0,
        }
        reg_keys = list(region_bhtn_caps.keys())
        default_reg_idx = 0 if profile.get("businessType") == "kcn-ha-tang" else 1
        with l_col:
            p_gross = st.number_input("Lương Gross/tháng (triệu đồng)", min_value=0.0, value=25.0, step=1.0)
            p_dep = st.number_input("Số người phụ thuộc", min_value=0, value=1, step=1)
            p_ex = st.number_input("Phụ cấp miễn thuế (ăn ca, điện thoại... — trđ)", min_value=0.0, value=1.0, step=0.2)
            p_region = st.selectbox("Vùng lương tối thiểu (trần BHTN theo NĐ 74/2024)", options=reg_keys, index=default_reg_idx)
        with r_col:
            pr = calc_pit_and_insurance(
                p_gross,
                dependents=int(p_dep),
                exempt_allowance_million=p_ex,
                bhtn_cap_million=region_bhtn_caps[p_region],
            )
            st.markdown(
                f"""
                <div class="gil-term-ok">
                  <div class="gil-term-kicker">TT 111/2013, NĐ 74/2024 &amp; Luật BHXH 41/2024 · Lương Net thực lĩnh</div>
                  <div class="gil-term-big">{pr['net_million']:,.2f} triệu đồng</div>
                  <div class="gil-term-row"><span>BHXH/BHYT/BHTN (NLĐ 10.5%)</span><strong>{pr['emp_insurance']:,.2f} trđ</strong></div>
                  <div class="gil-term-row"><span>BHXH/BHYT/BHTN (DN đóng 21.5%)</span><strong>{pr['er_insurance']:,.2f} trđ</strong></div>
                  <div class="gil-term-row"><span>Thu nhập tính thuế TNCN</span><strong>{pr['taxable_income']:,.2f} trđ</strong></div>
                  <div class="gil-term-row"><span>Thuế TNCN phải nộp</span><strong>{pr['pit_tax']:,.2f} trđ</strong></div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with t_ebitda:
        l_col, r_col = st.columns([1.1, 1.1], gap="large")
        with l_col:
            eb_p = st.number_input("Lợi nhuận thuần trước thuế (triệu đồng)", value=1500.0, step=100.0)
            eb_i = st.number_input("Chi phí lãi vay thuần trong kỳ (triệu đồng)", min_value=0.0, value=900.0, step=50.0)
            eb_d = st.number_input("Chi phí khấu hao trong kỳ (triệu đồng)", min_value=0.0, value=400.0, step=50.0)
            only_bk = st.checkbox("Chỉ vay ngân hàng thương mại thông thường (không có quan hệ liên kết khác)", value=False)
        with r_col:
            er = calc_ebitda_interest_cap(eb_p, eb_i, eb_d, only_commercial_bank_loan=only_bk)
            e_cls = "gil-term-ok" if er["non_deductible"] == 0 else "gil-term-err"
            st.markdown(
                f"""
                <div class="{e_cls}">
                  <div class="gil-term-kicker">NĐ 132/2020 &amp; NĐ 20/2025/NĐ-CP · Lãi vay được trừ</div>
                  <div class="gil-term-big">{er['deductible']:,.1f} triệu đồng</div>
                  <div class="gil-term-row"><span>EBITDA</span><strong>{er['ebitda']:,.1f} trđ</strong></div>
                  <div class="gil-term-row"><span>Trần 30% EBITDA</span><strong>{er['cap_30pct']:,.1f} trđ</strong></div>
                  <div class="gil-term-row"><span>Phần vượt kết chuyển (5 năm)</span><strong>{er['non_deductible']:,.1f} trđ</strong></div>
                  <div class="gil-term-foot">{esc(er['note'])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with t_pen:
        l_col, r_col = st.columns([1.1, 1.1], gap="large")
        with l_col:
            t_due = st.number_input("Số thuế chậm nộp (triệu đồng)", min_value=0.0, value=50.0, step=5.0)
            d_late = st.number_input("Số ngày chậm nộp", min_value=0, value=15, step=1)
            has_t = st.checkbox("Có phát sinh số thuế phải nộp", value=True)
        with r_col:
            pn = calc_late_payment_and_penalty(t_due, int(d_late), has_tax_payable=has_t)
            p_cls = "gil-term-ok" if d_late == 0 else "gil-term-err"
            st.markdown(
                f"""
                <div class="{p_cls}">
                  <div class="gil-term-kicker">Luật QLT &amp; Điều 13 NĐ 125/2020 · Tiền chậm nộp (0.03%/ngày)</div>
                  <div class="gil-term-big">{pn['late_interest_million']:,.3f} triệu đồng</div>
                  <div class="gil-term-row"><span>Số ngày chậm nộp</span><strong>{int(d_late)} ngày</strong></div>
                  <div class="gil-term-foot"><strong>Khung phạt chậm nộp tờ khai:</strong> {esc(pn['penalty_range'])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with t_vatrate:
        st.markdown('<div class="gil-section-lbl">1. Danh mục hàng hóa, dịch vụ thay đổi thuế suất GTGT (Luật 48/2024/QH15)</div>', unsafe_allow_html=True)
        vr_q = st.text_input("Tìm nhóm hàng hóa/dịch vụ", placeholder="VD: phan bon, lam san, duong, xuat khau, 200 trieu...", label_visibility="collapsed")
        vr_norm = strip_accents(vr_q)
        vr_rows = [
            v for v in VAT_RATE_CHANGES_2025
            if not vr_norm or vr_norm in strip_accents(f"{v['item']} {v['old_rate']} {v['new_rate']} {v['impact']}")
        ]
        if not vr_rows:
            st.info("Không tìm thấy nhóm hàng hóa / dịch vụ phù hợp.")
        else:
            st.dataframe(
                pd.DataFrame(vr_rows).rename(
                    columns={
                        "item": "Nhóm hàng hóa / dịch vụ",
                        "old_rate": "Trước 01/07/2025",
                        "new_rate": "Từ 01/07/2025",
                        "citation": "Căn cứ",
                        "impact": "Tác động thực tế",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )
        st.divider()
        st.markdown('<div class="gil-section-lbl">2. Kiểm tra điều kiện hoàn thuế GTGT (Điều 15 Luật 48/2024 & TT 69/2025)</div>', unsafe_allow_html=True)
        rl, rr = st.columns([1.1, 1.1], gap="large")
        with rl:
            ref_case = st.selectbox(
                "Trường hợp đề nghị hoàn thuế",
                [
                    "Chỉ sản xuất/cung cấp HHDV chịu thuế suất 5%",
                    "Xuất khẩu hàng hóa, dịch vụ (thuế suất 0%)",
                    "Dự án đầu tư mới đang trong giai đoạn đầu tư",
                ],
            )
            uncred = st.number_input("Số thuế GTGT đầu vào chưa khấu trừ hết (triệu đồng)", min_value=0.0, value=380.0, step=20.0)
            months_c = st.number_input("Số tháng lũy kế liên tục chưa khấu trừ hết", min_value=1, value=12, step=1)
            seller_ok = st.checkbox("Người bán đã kê khai, nộp thuế GTGT đối với các hóa đơn đầu vào", value=True)
        with rr:
            rf = check_vat_refund_eligibility(ref_case, uncred, months_consecutive=int(months_c), seller_declared_paid=seller_ok)
            rf_cls = "gil-term-ok" if rf["eligible"] else "gil-term-err"
            st.markdown(
                f"""
                <div class="{rf_cls}">
                  <div class="gil-term-kicker">Điều 15 Luật 48/2024 &amp; Phụ lục III TT 69/2025</div>
                  <div class="gil-term-big">{esc(rf['title'])}</div>
                  <div class="gil-term-row"><span>Số thuế chưa khấu trừ</span><strong>{uncred:,.1f} trđ</strong></div>
                  <div class="gil-term-foot">{esc(rf['detail'])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

# -------------------------------------------------------------------------
# VIEW 4: LỊCH THUẾ, TUÂN THỦ & BIỂU MẪU
# -------------------------------------------------------------------------
elif nav_page == "Lịch thuế & Biểu mẫu":
    cal_events = generate_tax_calendar(
        ref_date=date.today(),
        revenue_tier=profile["revenueTier"],
        business_type=profile.get("businessType"),
    )
    render_page_header(
        "Kế hoạch & Tuân thủ",
        "Lịch thuế, Danh mục kiểm soát & Biểu mẫu nội bộ",
        f"Đang quản lý riêng cho <strong>{esc(profile['companyName'])}</strong> · "
        f"Tiến độ kiểm soát: <strong>{pct_done}%</strong> ({done_tasks}/{len(all_tasks)}).",
    )

    top_a, top_b, top_c = st.columns(3)
    top_a.download_button(
        "Xuất Bản tin gửi Giám đốc (HTML / In PDF)",
        data=build_executive_digest_html(profile, regs, cal_events, done_tasks, len(all_tasks)),
        file_name=f"BanTinPhapChe_{date.today().strftime('%Y%m%d')}.html",
        mime="text/html",
        type="primary",
        use_container_width=True,
    )
    top_b.download_button(
        "Tải lịch thuế (.ics — Calendar)",
        data=build_tax_calendar_ics(cal_events, company_name=profile["companyName"]),
        file_name="KeToanGil_LichThue.ics",
        mime="text/calendar",
        use_container_width=True,
    )
    top_c.download_button(
        "Xuất danh mục kiểm soát (CSV)",
        data=build_csv_bytes(),
        file_name="KeToanGil_KiemSoatTuanThu.csv",
        mime="text/csv",
        use_container_width=True,
    )

    tab_annual, tab_cal, tab_health, tab_chk, tab_tpl, tab_tl = st.tabs(
        [
            "Lịch báo cáo cả năm (12 tháng)",
            "Sắp đến hạn (120 ngày)",
            "Chẩn đoán rủi ro thuế",
            "Danh mục kiểm soát",
            "Biểu mẫu nội bộ",
            "Dòng thời gian hiệu lực",
        ]
    )

    with tab_annual:
        if "submitted_reports" not in st.session_state:
            st.session_state.submitted_reports = storage.load_company_state(profile["id"], "submitted_reports", {})

        y_col, m_col, g_col, d_col = st.columns([0.8, 1.0, 1.2, 1.4])
        cur_year = date.today().year
        year_opts = sorted({2025, 2026, 2027, cur_year})
        sel_year = y_col.selectbox(
            "Năm báo cáo",
            options=year_opts,
            index=year_opts.index(cur_year),
        )
        annual_reports = generate_annual_company_reports(sel_year, profile)
        rep_cats = ["Tất cả nhóm"] + sorted({r["category"] for r in annual_reports})
        rep_depts = ["Tất cả bộ phận"] + sorted({r["department"] for r in annual_reports})

        sel_month = m_col.selectbox(
            "Lọc theo tháng",
            options=[0] + list(range(1, 13)),
            format_func=lambda m: "Cả 12 tháng" if m == 0 else f"Tháng {m:02d}",
        )
        sel_cat = g_col.selectbox("Nhóm báo cáo", options=rep_cats)
        sel_dept = d_col.selectbox("Bộ phận phụ trách", options=rep_depts)
        rep_view = st.radio(
            "Hiển thị",
            ["Bảng tổng hợp", "Tick theo dõi đã nộp"],
            horizontal=True,
        )

        filtered_reps = [
            r
            for r in annual_reports
            if (sel_month == 0 or r["month"] == sel_month)
            and (sel_cat == "Tất cả nhóm" or r["category"] == sel_cat)
            and (sel_dept == "Tất cả bộ phận" or r["department"] == sel_dept)
        ]

        total_yr = len(annual_reports)
        done_yr = sum(1 for r in annual_reports if st.session_state.submitted_reports.get(r["id"]))
        due_30 = sum(
            1
            for r in annual_reports
            if 0 <= ((r.get("effective_deadline") or r["deadline"]) - date.today()).days <= 30
            and not st.session_state.submitted_reports.get(r["id"])
        )
        pct_yr = round(done_yr / total_yr * 100) if total_yr else 0

        st.markdown(
            f"""
            <div class="gil-kpi-strip">
              <div class="gil-kpi-cell">
                <div class="gil-kpi-lbl">Tổng báo cáo năm {sel_year}</div>
                <div class="gil-kpi-num">{total_yr}</div>
                <div class="gil-kpi-meta">{esc(REGIME_LABELS[profile['regime']])}</div>
              </div>
              <div class="gil-kpi-cell">
                <div class="gil-kpi-lbl">Đã đánh dấu nộp</div>
                <div class="gil-kpi-num" style="color:#0F766E;">{done_yr}/{total_yr}</div>
                <div class="gil-kpi-meta">Hoàn thành {pct_yr}%</div>
              </div>
              <div class="gil-kpi-cell">
                <div class="gil-kpi-lbl">Sắp hạn (30 ngày)</div>
                <div class="gil-kpi-num" style="color:#9F1239;">{due_30}</div>
                <div class="gil-kpi-meta">Chưa đánh dấu nộp</div>
              </div>
              <div class="gil-kpi-cell">
                <div class="gil-kpi-lbl">Kỳ kê khai GTGT</div>
                <div class="gil-kpi-num">{'Tháng' if profile['revenueTier'] == 'tren-50ty' else 'Quý'}</div>
                <div class="gil-kpi-meta">{esc(REVENUE_LABELS[profile['revenueTier']])}</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        ex1, ex2 = st.columns(2)
        ex1.download_button(
            f"Tải trọn lịch báo cáo năm {sel_year} (.ics)",
            data=build_annual_reports_ics(annual_reports, company_name=profile["companyName"]),
            file_name=f"KeToanGil_LichBaoCao_{sel_year}.ics",
            mime="text/calendar",
            type="primary",
            use_container_width=True,
        )
        annual_df = pd.DataFrame(
            [
                {
                    "Tháng": f"Tháng {r['month']:02d}",
                    "Hạn thực tế": (r.get("effective_deadline") or r["deadline"]).strftime("%d/%m/%Y"),
                    "Tên báo cáo / Nghĩa vụ": r["name"],
                    "Bộ phận phụ trách": r["department"],
                    "Mã mẫu biểu": r["form_code"],
                    "Cơ quan nhận": r["authority"],
                    "Căn cứ pháp lý": r["law"],
                    "Trạng thái": "Đã nộp" if st.session_state.submitted_reports.get(r["id"]) else "Chưa nộp",
                    "Lưu ý": r["note"],
                }
                for r in filtered_reps
            ]
        )
        ex2.download_button(
            f"Xuất bảng lịch báo cáo năm {sel_year} (CSV)",
            data=("\ufeff" + annual_df.to_csv(index=False)).encode("utf-8"),
            file_name=f"KeToanGil_LichBaoCao_{sel_year}.csv",
            mime="text/csv",
            use_container_width=True,
        )

        if not filtered_reps:
            st.info("Không có báo cáo nào trong khoảng lọc này.")
        elif rep_view == "Bảng tổng hợp":
            st.dataframe(annual_df, use_container_width=True, hide_index=True)
        else:
            for r in filtered_reps:
                rk = f"repchk_{profile['id']}_{r['id']}"
                eff_d = r.get("effective_deadline") or r["deadline"]
                st.checkbox(
                    f"[{eff_d.strftime('%d/%m/%Y')}]  {r['name']} — Phụ trách: {r['department']} · Mẫu: {r['form_code']}",
                    value=bool(st.session_state.submitted_reports.get(r["id"])),
                    key=rk,
                    on_change=on_toggle_report,
                    args=(r["id"], rk),
                )

        st.markdown(
            '<div class="gil-note-box"><strong>Báo cáo theo từng lần phát sinh (không cố định theo tháng):</strong> '
            'Thuế Nhà thầu nước ngoài (<code>01/NTNN</code> — nộp trong 10 ngày kể từ ngày phát sinh thanh toán hoặc ngày 20 tháng sau nếu khai tháng); '
            'Thay đổi thông tin đăng ký thuế/đăng ký kinh doanh (trong 10 ngày làm việc kể từ ngày thay đổi).</div>',
            unsafe_allow_html=True,
        )

    with tab_cal:
        st.caption("Tự động điều chỉnh hạn nộp thực tế sang ngày làm việc kế tiếp nếu trùng thứ Bảy, Chủ nhật hoặc ngày lễ cố định (Điều 86 TT 80/2021/TT-BTC).")
        for ev in cal_events:
            d_left = ev["days_left"]
            eff_d = ev.get("effective_date") or ev["date"]
            pill_cls = "gil-pill-high" if d_left <= 7 else ("gil-pill-warn" if d_left <= 21 else "gil-pill")
            left_txt = "Hôm nay" if d_left == 0 else f"Còn {d_left} ngày"
            shift_html = (
                f'<div class="gil-doc-dates" style="margin-top:4px;margin-bottom:0;color:#0F766E;">{esc(ev["deadline_note"])}</div>'
                if ev.get("deadline_note")
                else ""
            )
            st.markdown(
                f"""
                <div class="gil-card-compact">
                  <div class="gil-meta-row">
                    <span class="gil-code">{eff_d.strftime('%d/%m/%Y')}</span>
                    <span class="gil-pill">{esc(ev['category'])}</span>
                    <span class="{pill_cls}">{left_txt}</span>
                  </div>
                  <div class="gil-doc-title-sm">{esc(ev['title'])}</div>
                  {shift_html}
                </div>
                """,
                unsafe_allow_html=True,
            )

    with tab_health:
        st.caption(f"Đánh nhanh các tình huống đang phát sinh tại **{profile['companyName']}** để chấm điểm sức khỏe tuân thủ (0–100) và phát hiện rủi ro thanh tra thuế.")
        hl, hr_col = st.columns([1.45, 1.0], gap="large")
        selected_yes: list[str] = []
        with hl:
            for q in COMPLIANCE_QUESTIONS:
                if st.checkbox(f"{q['question']} ({q['law']})", key=f"hc_{profile['id']}_{q['id']}"):
                    selected_yes.append(q["id"])
        health = evaluate_compliance_health(selected_yes)
        with hr_col:
            h_box = "gil-term-ok" if health["score"] >= 80 else "gil-term-err"
            st.markdown(
                f"""
                <div class="{h_box}">
                  <div class="gil-term-kicker">Điểm an toàn tuân thủ</div>
                  <div class="gil-term-big">{health['score']}/100</div>
                  <div class="gil-term-row"><span>Xếp hạng rủi ro</span><strong>{esc(health['level'])}</strong></div>
                  <div class="gil-term-row"><span>Điểm rủi ro phát hiện</span><strong>{len(health['findings'])} mục</strong></div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if health["findings"]:
                st.markdown('<div class="gil-section-lbl">Rủi ro trọng yếu cần xử lý</div>', unsafe_allow_html=True)
                for f_item in health["findings"]:
                    st.markdown(f"- **{f_item['law']}:** {f_item['risk']}")
                if st.button("Đẩy các việc khắc phục vào Danh mục kiểm soát", type="primary", use_container_width=True):
                    existing_texts = {t["text"] for t in st.session_state.custom_tasks}
                    pushed = 0
                    for act in health["actions"]:
                        if act not in existing_texts:
                            st.session_state.custom_tasks.append(
                                {"id": f"risk-{uuid.uuid4().hex[:8]}", "regCode": "Khắc phục rủi ro", "text": act}
                            )
                            existing_texts.add(act)
                            pushed += 1
                    storage.save_company_state(profile["id"], "custom_tasks", st.session_state.custom_tasks)
                    st.success(f"Đã thêm {pushed} đầu việc khắc phục vào Danh mục kiểm soát của {profile['companyName']}.")
            else:
                st.success("Chưa phát hiện lỗ hổng tuân thủ lớn nào theo 9 tiêu chí trọng yếu.")

    with tab_chk:
        st.progress(pct_done / 100, text=f"Hoàn tất {done_tasks}/{len(all_tasks)} hạng mục ({pct_done}%) — {profile['companyName']}")
        with st.form("add_task_form", clear_on_submit=True):
            tc1, tc2 = st.columns([4.5, 1])
            new_task_txt = tc1.text_input(
                "Hạng mục nội bộ",
                placeholder="Thêm đầu việc riêng cho đơn vị...",
                label_visibility="collapsed",
            )
            if tc2.form_submit_button("Thêm việc", use_container_width=True) and new_task_txt.strip():
                st.session_state.custom_tasks.append(
                    {"id": f"custom-{uuid.uuid4().hex[:10]}", "regCode": "Nội bộ", "text": new_task_txt.strip()}
                )
                storage.save_company_state(profile["id"], "custom_tasks", st.session_state.custom_tasks)
                st.rerun()

        for t in all_tasks:
            c_chk, c_del = st.columns([10, 1])
            chk_key = f"chk_{profile['id']}_{t['id']}"
            c_chk.checkbox(
                f"[{t['regCode']}]  {t['text']}",
                value=bool(st.session_state.checked_tasks.get(t["id"])),
                key=chk_key,
                on_change=on_toggle_task,
                args=(t["id"], chk_key),
            )
            if t["isCustom"] and c_del.button("Xóa", key=f"del_{profile['id']}_{t['id']}"):
                st.session_state.custom_tasks = [x for x in st.session_state.custom_tasks if x["id"] != t["id"]]
                st.session_state.checked_tasks.pop(t["id"], None)
                storage.save_company_state(profile["id"], "custom_tasks", st.session_state.custom_tasks)
                storage.save_company_state(profile["id"], "checked_tasks", st.session_state.checked_tasks)
                st.rerun()

    with tab_tpl:
        st.caption(f"Tự động điền sẵn tên đơn vị **{profile['companyName']}** vào các biểu mẫu tuân thủ chuẩn.")
        tpl_choice = st.selectbox(
            "Chọn biểu mẫu",
            options=["kcn_3387_memo", "vat_5m_notice", "tt99_policy", "invoice_error_minutes"],
            format_func=lambda k: {
                "kcn_3387_memo": "Thuyết minh nguyên tắc phân bổ doanh thu cho thuê lại đất KCN TK 3387 (TT 99/2025)",
                "vat_5m_notice": "Thông báo nội bộ ngưỡng chuyển khoản 5 triệu (NĐ 181/2025)",
                "tt99_policy": "Khung Quy chế quản trị nội bộ & Hạch toán kế toán (TT 99/2025)",
                "invoice_error_minutes": "Biên bản thỏa thuận xử lý hóa đơn điện tử sai sót (NĐ 70/2025)",
            }[k],
        )
        fname, tpl_text = generate_internal_template(tpl_choice, profile)
        docx_name, docx_bytes = build_docx_from_template(tpl_choice, profile)
        dl1, dl2 = st.columns(2)
        dl1.download_button(
            f"Tải file Word chuẩn hành chính ({docx_name})",
            data=docx_bytes,
            file_name=docx_name,
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            type="primary",
            use_container_width=True,
        )
        dl2.download_button(
            f"Tải bản Markdown ({fname})",
            data=tpl_text.encode("utf-8"),
            file_name=fname,
            mime="text/markdown",
            use_container_width=True,
        )
        with st.container(border=True):
            st.markdown(tpl_text)

    with tab_tl:
        dated_regs = []
        for r in regs:
            if r.get("isAutoSynced"):
                continue
            eff_d = parse_vn_date(r.get("effectiveDate"))
            st_code, st_label = get_effective_status(r.get("effectiveDate"))
            dated_regs.append((eff_d or date(1900, 1, 1), st_code, st_label, r))
        dated_regs.sort(key=lambda x: x[0], reverse=True)
        for _, st_code, st_label, r in dated_regs:
            p_cls = "gil-pill-warn" if st_code == "upcoming" else "gil-pill"
            st.markdown(
                f"""
                <div class="gil-card-compact">
                  <div class="gil-meta-row">
                    <span class="gil-code">{esc(r['effectiveDate'])}</span>
                    <span class="gil-code">{esc(r['code'])}</span>
                    <span class="gil-pill">{esc(r['categoryLabel'])}</span>
                    <span class="{p_cls}">{esc(st_label)}</span>
                  </div>
                  <div class="gil-doc-title-sm">{esc(r['title'])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

# -------------------------------------------------------------------------
# VIEW 5: TRA CỨU NGHIỆP VỤ
# -------------------------------------------------------------------------
elif nav_page == "Tra cứu nghiệp vụ":
    qppl_for_qa = [r for r in regs if not r.get("isAutoSynced")] or regs
    mode_lbl = (
        "Phân tích mở rộng (API)"
        if get_api_key()
        else "Tra cứu & Đối chiếu nội bộ (100% miễn phí, không cần API key)"
    )
    render_page_header(
        "Hỏi đáp pháp chế",
        "Tra cứu & Đối chiếu tình huống nghiệp vụ",
        f"Chế độ hiện tại: <strong>{mode_lbl}</strong>. Câu trả lời tự động dẫn chiếu văn bản QPPL, bảng đối chiếu Cũ ↔ Mới, định khoản Nợ/Có và liên kết toàn văn gốc.",
    )

    quick_questions = [
        "Tiền cho thuê lại đất KCN nhận trước nhiều năm hạch toán TK 3387 theo TT 99/2025 thế nào?",
        "Cho thuê lại đất KCN có được giảm thuế GTGT xuống 8% theo NQ 204/2025 & NĐ 174/2025 không?",
        "Hóa đơn 6 triệu trả tiền mặt có được khấu trừ thuế GTGT không?",
        "Vay ngân hàng có còn bị coi là giao dịch liên kết theo NĐ 20/2025 không?",
    ]
    q_cols = st.columns(2)
    for i, qq in enumerate(quick_questions):
        if q_cols[i % 2].button(qq, key=f"qq_{i}", use_container_width=True):
            st.session_state.chat_messages.append({"role": "user", "text": qq})
            with st.spinner("Đang đối chiếu văn bản..."):
                ans, cits, mode = answer_question_with_ai(qq, qppl_for_qa, get_api_key())
            st.session_state.chat_messages.append({"role": "assistant", "text": ans, "citations": cits, "mode": mode})
            st.rerun()

    if len(st.session_state.chat_messages) > 1:
        if st.button("Xóa lịch sử tra cứu", key="clear_chat_btn"):
            st.session_state.chat_messages = st.session_state.chat_messages[:1]
            st.rerun()

    for msg in st.session_state.chat_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["text"])
            if msg.get("citations"):
                codes = [r["code"] for r in qppl_for_qa if r["id"] in msg["citations"]]
                if codes:
                    st.caption(f"Căn cứ dẫn chiếu ({msg.get('mode', '')}): " + " · ".join(codes))

    user_q = st.chat_input("Nhập câu hỏi nghiệp vụ (có dấu hoặc không dấu)...")
    if user_q:
        st.session_state.chat_messages.append({"role": "user", "text": user_q})
        with st.spinner("Đang đối chiếu văn bản..."):
            ans, cits, mode = answer_question_with_ai(user_q, qppl_for_qa, get_api_key())
        st.session_state.chat_messages.append({"role": "assistant", "text": ans, "citations": cits, "mode": mode})
        st.rerun()

# -------------------------------------------------------------------------
# VIEW 6: NGUỒN TIN & QUẢN TRỊ DỮ LIỆU
# -------------------------------------------------------------------------
elif nav_page == "Nguồn tin & Quản trị":
    render_page_header(
        "Đồng bộ & Quản trị",
        "Nguồn tin RSS, Nạp văn bản & Hồ sơ đã lưu",
        "Cập nhật tự động từ Công báo Chính phủ, nhập văn bản từ Excel/CSV/PDF, chỉnh sửa kho dữ liệu và xem hồ sơ đánh dấu.",
    )

    tab_rss, tab_add, tab_manage, tab_saved = st.tabs(
        ["Đồng bộ nguồn RSS", "Thêm mới / Excel / PDF", "Sửa / Xóa & Sao lưu", f"Hồ sơ đã lưu ({len(st.session_state.bookmarks)})"]
    )

    with tab_rss:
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

        b1, b2 = st.columns([1.4, 1.8])
        if b1.button("Tải danh sách tin để xem", use_container_width=True):
            if not rss_url or not rss_url.startswith(("http://", "https://")):
                st.warning("Vui lòng nhập đường dẫn RSS hợp lệ bắt đầu bằng https://")
            else:
                with st.spinner("Đang tải từ nguồn RSS..."):
                    articles, err = fetch_rss_articles(rss_url, only_accounting=only_acct, limit=15)
                if err:
                    st.error(err)
                else:
                    st.session_state.rss_cache = articles
                    st.success(f"Đã tải {len(articles)} bản tin phù hợp.")

        if b2.button("Tự động đồng bộ TẤT CẢ nguồn vào kho", type="primary", use_container_width=True):
            with st.spinner("Đang quét Công báo Chính phủ và các nguồn tin chính thống..."):
                updated_regs, added_n, sync_errs = sync_all_feeds_into_regulations(st.session_state.regulations)
                if added_n > 0:
                    st.session_state.regulations = updated_regs
                    persist_regulations()
                    st.success(f"Đã tự động nạp thêm {added_n} hồ sơ mới.")
                elif sync_errs:
                    st.error(f"Lỗi khi đồng bộ: {sync_errs[0]}")
                else:
                    st.info("Kho văn bản đã ở trạng thái mới nhất.")

        for idx, art in enumerate(st.session_state.rss_cache):
            st.markdown(
                f"""
                <div class="gil-card-compact">
                  <div class="gil-doc-title-sm">{esc(art['title'])}</div>
                  <div class="gil-doc-dates">Ngày đăng: <strong>{esc(art.get('published', 'Mới cập nhật'))}</strong></div>
                  <p class="gil-doc-body" style="margin-bottom:0;">{esc(art.get('summary', ''))}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            cl, cs = st.columns([3, 1.4])
            s_link = sanitize_link(art.get("link"))
            if s_link:
                cl.markdown(f"[Xem văn bản nguồn ↗]({s_link})")
            if cs.button("Lưu vào kho", key=f"rss_save_{idx}", use_container_width=True):
                new_reg = article_to_regulation(art, feed_name="RSS Chính phủ")
                st.session_state.regulations.insert(0, new_reg)
                persist_regulations()
                st.success(f"Đã lưu {new_reg['code']} vào kho.")

    with tab_add:
        sub_m, sub_x, sub_p = st.tabs(["Nhập tay", "Import Excel / CSV", "Nạp từ PDF"])
        with sub_m:
            with st.form("manual_add_form", clear_on_submit=True):
                m1, m2 = st.columns(2)
                m_code = m1.text_input("Số hiệu văn bản *", placeholder="VD: 15/2026/TT-BTC")
                m_issuer = m2.text_input("Cơ quan ban hành", value="Bộ Tài chính")
                m_title = st.text_input("Trích yếu / Tiêu đề *")
                m3, m4, m5 = st.columns(3)
                m_cat = m3.selectbox("Lĩnh vực", options=[k for k in CATEGORY_LABELS if k != "all"], format_func=lambda k: CATEGORY_LABELS[k])
                m_eff = m4.text_input("Ngày hiệu lực", placeholder="DD/MM/YYYY")
                m_imp = m5.selectbox("Mức độ tác động", ["Rất cao", "Cao", "Trung bình"])
                m_sum = st.text_area("Tóm tắt nội dung *")
                m_hi = st.text_area("Điểm mới trọng yếu (mỗi dòng 1 ý)")
                m_tip = st.text_input("Lưu ý hạch toán / tuân thủ")
                m_chk = st.text_area("Hạng mục kiểm soát (mỗi dòng 1 việc)")
                if st.form_submit_button("Lưu vào kho văn bản", type="primary"):
                    if not m_code.strip() or not m_title.strip() or not m_sum.strip():
                        st.warning("Vui lòng nhập đầy đủ Số hiệu, Tiêu đề và Tóm tắt.")
                    elif storage.code_exists(m_code):
                        st.warning(f"Số hiệu `{m_code.strip()}` đã tồn tại.")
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
                            }
                        )
                        st.session_state.regulations.insert(0, new_reg)
                        persist_regulations()
                        st.success(f"Đã thêm {new_reg['code']} vào kho.")

        with sub_x:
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
                    skip_dup = st.checkbox("Bỏ qua văn bản trùng số hiệu", value=True)
                    if st.button("Nạp dữ liệu vào kho", type="primary"):
                        parsed_regs, skipped_empty = parse_sheet_rows_to_regulations(df)
                        existing_codes = {r["code"].strip().lower() for r in st.session_state.regulations}
                        added = 0
                        for nr in parsed_regs:
                            if skip_dup and nr["code"].strip().lower() in existing_codes:
                                continue
                            st.session_state.regulations.insert(0, nr)
                            existing_codes.add(nr["code"].strip().lower())
                            added += 1
                        persist_regulations()
                        st.success(f"Đã nạp {added} văn bản mới (bỏ qua {skipped_empty} dòng thiếu thông tin).")
                except Exception as exc:
                    st.error(f"Lỗi xử lý bảng tính: {exc}")

        with sub_p:
            uploaded_pdf = st.file_uploader("Chọn tệp PDF văn bản pháp luật", type=["pdf"])
            if uploaded_pdf is not None:
                try:
                    reader = PdfReader(uploaded_pdf)
                    full_text = "\n".join(page.extract_text() or "" for page in reader.pages[:25]).strip()
                    st.caption(f"Đã đọc {len(reader.pages)} trang ({len(full_text):,} ký tự).")
                    if st.button("Trích xuất & Lưu vào kho", type="primary"):
                        if not full_text:
                            st.error("Tệp PDF dạng ảnh scan chưa có lớp văn bản.")
                        else:
                            api_key = get_api_key()
                            if api_key:
                                try:
                                    with st.spinner("Đang phân tích văn bản..."):
                                        raw_doc = summarize_text_to_regulation(
                                            full_text, api_key=api_key, source_hint=uploaded_pdf.name
                                        )
                                except Exception as api_exc:
                                    st.warning(
                                        f"Không kết nối được API phân tích ({api_exc}); tự động chuyển sang trích xuất nội bộ."
                                    )
                                    raw_doc = summarize_text_offline(full_text, source_hint=uploaded_pdf.name)
                            else:
                                raw_doc = summarize_text_offline(full_text, source_hint=uploaded_pdf.name)
                            new_reg = normalize_regulation(raw_doc)
                            st.session_state.regulations.insert(0, new_reg)
                            persist_regulations()
                            storage.save_fulltext(new_reg["id"], full_text)
                            st.success(
                                f"Đã nạp `{new_reg['code']}` và lưu kèm toàn văn PDF ({len(full_text):,} ký tự) vào kho."
                            )
                except Exception as exc:
                    st.error(f"Lỗi đọc tệp PDF: {exc}")

    with tab_manage:
        if regs:
            reg_lookup = {r["id"]: r for r in regs}
            edit_id = st.selectbox(
                "Chọn văn bản cần sửa hoặc xóa",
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
                e_cat = e3.selectbox("Lĩnh vực", options=cat_keys, format_func=lambda k: CATEGORY_LABELS[k], index=cat_keys.index(cur["category"]) if cur["category"] in cat_keys else 0)
                e_eff = e4.text_input("Ngày hiệu lực", value=cur["effectiveDate"])
                imp_opts = ["Rất cao", "Cao", "Trung bình"]
                e_imp = e5.selectbox("Mức độ", options=imp_opts, index=imp_opts.index(cur["impactLevel"]) if cur["impactLevel"] in imp_opts else 1)
                e_sum = st.text_area("Tóm tắt", value=cur["summary"])
                e_tip = st.text_input("Lưu ý thực hành", value=cur.get("accountingTip", ""))
                cs1, cs2 = st.columns([3, 1])
                if cs1.form_submit_button("Lưu thay đổi", type="primary", use_container_width=True):
                    upd = dict(cur)
                    upd.update(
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
                    norm_u = normalize_regulation(upd)
                    st.session_state.regulations = [norm_u if r["id"] == edit_id else r for r in st.session_state.regulations]
                    persist_regulations()
                    st.success(f"Đã cập nhật {norm_u['code']}.")
                    st.rerun()
                if cs2.form_submit_button("Xóa văn bản", use_container_width=True):
                    st.session_state.regulations = [r for r in st.session_state.regulations if r["id"] != edit_id]
                    persist_regulations()
                    st.success(f"Đã xóa {cur['code']}.")
                    st.rerun()

        st.divider()
        bk1, bk2 = st.columns(2)
        bk1.download_button(
            "Sao lưu toàn bộ kho văn bản (JSON)",
            data=json.dumps(st.session_state.regulations, ensure_ascii=False, indent=2).encode("utf-8"),
            file_name="KeToanGil_Backup_VanBan.json",
            mime="application/json",
            use_container_width=True,
        )
        restore_file = bk2.file_uploader("Khôi phục từ file JSON", type=["json"], key="restore_json")
        if restore_file is not None and st.button("Khôi phục ngay", type="primary"):
            try:
                loaded = json.load(restore_file)
                if isinstance(loaded, list):
                    st.session_state.regulations = [normalize_regulation(x) for x in loaded if isinstance(x, dict)]
                    persist_regulations()
                    st.success(f"Đã khôi phục {len(st.session_state.regulations)} văn bản.")
                    st.rerun()
                else:
                    st.error("Tệp JSON không đúng định dạng danh sách.")
            except Exception as exc:
                st.error(f"Lỗi đọc JSON: {exc}")

    with tab_saved:
        saved_regs = [r for r in regs if r["id"] in st.session_state.bookmarks]
        if not saved_regs:
            st.info("Chưa có văn bản nào được đánh dấu cho đơn vị này.")
        else:
            for reg in saved_regs:
                with st.container(border=True):
                    st.markdown(f"**`{reg['code']}`** — {reg['title']}")
                    st.caption(f"Hiệu lực: {reg['effectiveDate']} · {reg['issuer']}")
                    nk = f"saved_note_{profile['id']}_{reg['id']}"
                    st.text_area(
                        f"Ghi chú áp dụng ({profile['companyName']})",
                        value=st.session_state.notes.get(reg["id"], ""),
                        key=nk,
                        on_change=on_change_note,
                        args=(reg["id"], nk),
                    )
                    if st.button("Bỏ đánh dấu", key=f"unbm_{profile['id']}_{reg['id']}"):
                        st.session_state.bookmarks.remove(reg["id"])
                        storage.save_company_state(profile["id"], "bookmarks", st.session_state.bookmarks)
                        st.rerun()

render_disclaimer()
