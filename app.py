import html
from datetime import timedelta
from typing import Any

import streamlit as st

from services.calculators import (
    INVOICE_STATUSES,
    PAYMENT_METHODS,
    calc_cit_v3,
    calc_late_payment_v3,
    calc_pit_v3,
    check_vat_deduction_v3,
    search_accounts_mapping,
)
from services.data_loader import (
    FEATURED_REG_IDS,
    LAW_GROUPS,
    format_vnd,
    get_effective_status,
    get_vn_now,
    get_vn_today,
    load_accounts_mapping,
    load_regulations,
    search_and_rank_regulations,
)
from services.notifier import resolve_telegram_credentials, send_telegram_visit_alert_async
from services.search_rag import (
    SAMPLE_QUESTIONS,
    answer_offline,
    answer_question_ai_strict,
    normalize_question_key,
    resolve_gemini_api_key,
)
from services.tax_calendar import (
    REPORT_CATEGORIES,
    WEEKDAY_VN,
    get_kcn_periodic_report_catalog,
    get_next_key_milestones,
    get_upcoming_deadlines,
)

st.set_page_config(
    page_title="Kế toán Gil",
    layout="wide",
    initial_sidebar_state="collapsed",
)

TABS = [
    "Lịch hạn & Điểm mới",
    "Tra cứu Thông tư",
    "Công cụ nghiệp vụ",
    "Hỏi đáp pháp chế",
]


@st.cache_data(ttl=3600)
def _cached_regulations() -> list[dict[str, Any]]:
    return load_regulations()


@st.cache_data(ttl=3600)
def _cached_accounts() -> list[dict[str, Any]]:
    return load_accounts_mapping()


@st.cache_data(ttl=3600, show_spinner=False)
def _cached_qa_ai(normalized_key: str, _raw_question: str) -> dict[str, Any]:
    _ = normalized_key
    regs = _cached_regulations()
    accs = _cached_accounts()
    api_key = resolve_gemini_api_key(st.secrets)
    return answer_question_ai_strict(_raw_question, regs, accs, api_key=api_key)


@st.cache_data(ttl=3600, show_spinner=False)
def _cached_qa_local(normalized_key: str, _raw_question: str) -> dict[str, Any]:
    _ = normalized_key
    regs = _cached_regulations()
    accs = _cached_accounts()
    return answer_offline(_raw_question, regs, accs)


def _track_visit_silently() -> None:
    """Gửi thông báo truy cập Telegram ở luồng nền nếu đã cấu hình bí mật trong st.secrets."""
    if st.session_state.get("_visit_tracked"):
        return
    st.session_state["_visit_tracked"] = True
    st.session_state["_visit_counter"] = st.session_state.get("_visit_counter", 0) + 1
    token, chat_id = resolve_telegram_credentials(st.secrets)
    if not token or not chat_id:
        return
    user_agent = ""
    referer = ""
    try:
        headers = st.context.headers
        user_agent = str(headers.get("User-Agent", "") or "")
        referer = str(headers.get("Referer", "") or "")
    except Exception:
        pass
    send_telegram_visit_alert_async(
        bot_token=token,
        chat_id=chat_id,
        visit_number=st.session_state["_visit_counter"],
        user_agent=user_agent,
        referer=referer,
    )


def _inject_styles() -> None:
    st.markdown(
        """
<style>
@import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500;600&display=swap');

:root {
    --bg-main: #FAF9F6;
    --bg-card: #F3F2EE;
    --bg-white: #FFFFFF;
    --accent: #0F766E;
    --accent-soft: #E6F4F1;
    --text-main: #0F172A;
    --text-muted: #475569;
    --border: #E2E0D8;
    --urgent: #B91C1C;
    --urgent-soft: #FEF2F2;
    --soon: #B45309;
    --soon-soft: #FFFBEB;
}

/* Ẩn thành phần mặc định thừa của Streamlit */
#MainMenu,
footer,
header[data-testid="stHeader"],
[data-testid="stDecoration"],
[data-testid="stToolbar"],
[data-testid="stStatusWidget"],
[data-testid="stSidebar"],
[data-testid="collapsedControl"] {
    display: none !important;
}

html, body, [class*="css"], .stApp {
    font-family: 'Be Vietnam Pro', -apple-system, BlinkMacSystemFont, sans-serif !important;
    background-color: var(--bg-main) !important;
    color: var(--text-main) !important;
}

.block-container {
    max-width: 1140px;
    padding-top: 1.25rem !important;
    padding-bottom: 2.5rem !important;
}

/* Header tối giản */
.gil-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    padding-bottom: 0.9rem;
    margin-bottom: 0.9rem;
    border-bottom: 1px solid var(--border);
    flex-wrap: wrap;
}

.gil-brand {
    display: flex;
    align-items: center;
    gap: 0.75rem;
}

.gil-monogram {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 40px;
    height: 40px;
    background-color: var(--accent);
    color: #FFFFFF;
    font-family: 'IBM Plex Mono', monospace;
    font-weight: 600;
    font-size: 0.92rem;
    letter-spacing: 0.06em;
    border-radius: 6px;
}

.gil-title {
    font-size: 1.25rem;
    font-weight: 700;
    color: var(--text-main);
    line-height: 1.2;
    margin: 0;
}

.gil-subtitle {
    font-size: 0.82rem;
    color: var(--text-muted);
    margin: 0.1rem 0 0 0;
}

.gil-date-box {
    text-align: right;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.84rem;
    color: var(--text-main);
    background: var(--bg-card);
    border: 1px solid var(--border);
    padding: 0.42rem 0.75rem;
    border-radius: 6px;
}

/* Thanh điều hướng ngang sạch (st.radio horizontal) */
div[data-testid="stRadio"] > div[role="radiogroup"] {
    display: flex;
    flex-wrap: wrap;
    gap: 0.4rem;
    background: var(--bg-card);
    padding: 0.32rem;
    border-radius: 8px;
    border: 1px solid var(--border);
    margin-bottom: 0.6rem;
}

div[data-testid="stRadio"] > div[role="radiogroup"] > label {
    background: transparent;
    padding: 0.45rem 0.95rem;
    border-radius: 6px;
    margin: 0 !important;
    cursor: pointer;
    border: 1px solid transparent;
    transition: background-color 0.15s ease, color 0.15s ease;
}

div[data-testid="stRadio"] > div[role="radiogroup"] > label > div:first-child {
    display: none !important;
}

div[data-testid="stRadio"] > div[role="radiogroup"] > label p {
    font-size: 0.9rem !important;
    font-weight: 500 !important;
    color: var(--text-muted) !important;
    margin: 0 !important;
}

div[data-testid="stRadio"] > div[role="radiogroup"] > label:has(input:checked) {
    background: var(--bg-white) !important;
    border: 1px solid var(--border) !important;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.05);
}

div[data-testid="stRadio"] > div[role="radiogroup"] > label:has(input:checked) p {
    color: var(--accent) !important;
    font-weight: 600 !important;
}

/* Kiểu thẻ, bảng và chữ monospace */
.mono {
    font-family: 'IBM Plex Mono', monospace !important;
}

.section-heading {
    font-size: 1.05rem;
    font-weight: 700;
    color: var(--text-main);
    margin: 1.1rem 0 0.6rem 0;
    padding-bottom: 0.35rem;
    border-bottom: 1px solid var(--border);
}

.kpi-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
    gap: 0.75rem;
    margin-bottom: 1rem;
}

.deadline-card {
    background: var(--bg-white);
    border: 1px solid var(--border);
    border-left-width: 4px;
    border-radius: 6px;
    padding: 0.85rem 0.95rem;
}

.deadline-card-title {
    font-size: 0.86rem;
    font-weight: 600;
    color: var(--text-main);
    margin-bottom: 0.35rem;
    line-height: 1.35;
}

.deadline-card-meta {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 0.5rem;
    margin-top: 0.35rem;
}

.deadline-date {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.95rem;
    font-weight: 600;
    color: var(--text-main);
}

.deadline-period {
    font-size: 0.78rem;
    color: var(--text-muted);
}

.deadline-shift {
    font-size: 0.74rem;
    color: var(--text-muted);
    margin-top: 0.35rem;
    line-height: 1.35;
}

.badge {
    display: inline-block;
    font-size: 0.74rem;
    font-weight: 600;
    padding: 0.14rem 0.5rem;
    border-radius: 4px;
    white-space: nowrap;
}

.badge-urgent {
    background: var(--urgent-soft);
    color: var(--urgent);
    border: 1px solid #FECACA;
}

.badge-soon {
    background: var(--soon-soft);
    color: var(--soon);
    border: 1px solid #FDE68A;
}

.badge-normal {
    background: var(--accent-soft);
    color: var(--accent);
    border: 1px solid #99F6E4;
}

.badge-neutral {
    background: var(--bg-card);
    color: var(--text-muted);
    border: 1px solid var(--border);
}

/* Bảng dữ liệu chuẩn tài chính */
.gil-table-wrap {
    width: 100%;
    overflow-x: auto;
    border: 1px solid var(--border);
    border-radius: 6px;
    background: var(--bg-white);
    margin-bottom: 1rem;
}

.gil-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.86rem;
}

.gil-table th {
    background: var(--bg-card);
    color: var(--text-main);
    font-weight: 600;
    text-align: left;
    padding: 0.6rem 0.75rem;
    border-bottom: 1px solid var(--border);
    white-space: nowrap;
}

.gil-table td {
    padding: 0.6rem 0.75rem;
    border-bottom: 1px solid #ECEAE3;
    vertical-align: top;
    line-height: 1.45;
}

.gil-table tr:last-child td {
    border-bottom: none;
}

.reg-card {
    background: var(--bg-white);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 0.9rem 1rem;
    margin-bottom: 0.5rem;
}

.reg-code {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.88rem;
    font-weight: 600;
    color: var(--accent);
}

.reg-title {
    font-size: 0.96rem;
    font-weight: 600;
    color: var(--text-main);
    margin: 0.2rem 0 0.35rem 0;
}

.reg-summary {
    font-size: 0.86rem;
    color: var(--text-muted);
    margin: 0;
    line-height: 1.5;
}

.info-block {
    background: var(--bg-white);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 1rem 1.1rem;
    margin-bottom: 0.85rem;
}

.info-block-title {
    font-size: 0.92rem;
    font-weight: 700;
    color: var(--text-main);
    margin-bottom: 0.55rem;
}

.risk-box {
    background: var(--soon-soft);
    border: 1px solid #FDE68A;
    border-left: 4px solid var(--soon);
    border-radius: 6px;
    padding: 0.9rem 1rem;
    font-size: 0.88rem;
    line-height: 1.55;
    color: var(--text-main);
}

.verdict-ok {
    background: var(--accent-soft);
    border: 1px solid #99F6E4;
    border-left: 4px solid var(--accent);
    border-radius: 6px;
    padding: 0.9rem 1rem;
    margin: 0.75rem 0;
}

.verdict-warn {
    background: var(--soon-soft);
    border: 1px solid #FDE68A;
    border-left: 4px solid var(--soon);
    border-radius: 6px;
    padding: 0.9rem 1rem;
    margin: 0.75rem 0;
}

.verdict-fail {
    background: var(--urgent-soft);
    border: 1px solid #FECACA;
    border-left: 4px solid var(--urgent);
    border-radius: 6px;
    padding: 0.9rem 1rem;
    margin: 0.75rem 0;
}

.acc-card {
    background: var(--bg-white);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 0.9rem 1rem;
    margin-bottom: 0.65rem;
}

.journal-box {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 5px;
    padding: 0.55rem 0.75rem;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.81rem;
    line-height: 1.5;
    white-space: pre-wrap;
    margin-top: 0.45rem;
}

.metric-strip {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
    gap: 0.65rem;
    margin: 0.75rem 0;
}

.metric-box {
    background: var(--bg-white);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 0.75rem 0.85rem;
}

.metric-label {
    font-size: 0.76rem;
    color: var(--text-muted);
    margin-bottom: 0.25rem;
}

.metric-value {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 1.05rem;
    font-weight: 600;
    color: var(--text-main);
}

.notice-bar {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 0.5rem 0.75rem;
    font-size: 0.82rem;
    color: var(--text-muted);
    margin-bottom: 0.75rem;
}

.stButton > button {
    border-radius: 6px !important;
    font-weight: 500 !important;
    font-size: 0.85rem !important;
    border: 1px solid var(--border) !important;
}

.stButton > button[kind="primary"] {
    background-color: var(--accent) !important;
    border-color: var(--accent) !important;
    color: #FFFFFF !important;
}

@media (max-width: 640px) {
    .block-container {
        padding-left: 0.75rem !important;
        padding-right: 0.75rem !important;
    }
    .gil-date-box {
        text-align: left;
    }
}
</style>
        """,
        unsafe_allow_html=True,
    )


def _render_header() -> None:
    now_vn = get_vn_now()
    weekday_label = WEEKDAY_VN.get(now_vn.weekday(), "")
    date_str = f"{weekday_label}, {now_vn.strftime('%d/%m/%Y')}"
    st.markdown(
        f"""
<div class="gil-header">
    <div class="gil-brand">
        <div class="gil-monogram">GIL</div>
        <div>
            <p class="gil-title">Kế toán Gil</p>
            <p class="gil-subtitle">Sổ tay nghiệp vụ kế toán, thuế và báo cáo định kỳ · Công ty TNHH KCN Gilimex Bắc Ninh</p>
        </div>
    </div>
    <div class="gil-date-box">{html.escape(date_str)} · Asia/Ho_Chi_Minh</div>
</div>
        """,
        unsafe_allow_html=True,
    )


def _render_diff_table_html(diffs: list[dict[str, Any]], fallback_action: str = "") -> str:
    if not diffs:
        return '<div class="notice-bar">Chưa có bảng đối chiếu chi tiết cho văn bản này.</div>'
    rows_html: list[str] = []
    for d in diffs:
        topic = html.escape(str(d.get("topic", "")))
        citation = str(d.get("citation", "")).strip()
        topic_cell = f"<strong>{topic}</strong>"
        if citation:
            topic_cell += f'<div class="mono" style="font-size:0.75rem;color:#475569;margin-top:0.2rem;">{html.escape(citation)}</div>'
        old_rule = html.escape(str(d.get("oldRule", "")))
        new_rule = html.escape(str(d.get("newRule", "")))
        action = html.escape(str(d.get("action") or fallback_action or ""))
        rows_html.append(
            f"<tr><td>{topic_cell}</td><td>{old_rule}</td><td>{new_rule}</td><td>{action}</td></tr>"
        )
    return (
        '<div class="gil-table-wrap"><table class="gil-table">'
        "<thead><tr>"
        '<th style="width:19%;">Nội dung</th>'
        '<th style="width:27%;">Quy định cũ</th>'
        '<th style="width:27%;">Quy định mới</th>'
        '<th style="width:27%;">Việc kế toán cần làm</th>'
        "</tr></thead>"
        f"<tbody>{''.join(rows_html)}</tbody></table></div>"
    )


def _jump_to_regulation(reg_id: str) -> None:
    st.session_state["selected_reg_id"] = reg_id
    st.session_state["reg_search_query"] = ""
    st.session_state["reg_group_filter"] = "Tất cả"
    st.session_state["reg_status_filter"] = "Tất cả"
    st.session_state["nav_tab"] = TABS[1]


def _render_tab1_calendar_and_highlights(regs: list[dict[str, Any]]) -> None:
    today = get_vn_today()

    st.markdown(
        '<div class="section-heading">1. Lịch hạn thuế, BHXH và báo cáo định kỳ KCN Gilimex Bắc Ninh</div>',
        unsafe_allow_html=True,
    )

    key_milestones = get_next_key_milestones(ref_date=today)
    cards_html: list[str] = []
    for ev in key_milestones:
        sev = ev["severity"]
        days_txt = "Hôm nay" if ev["days_left"] == 0 else f"Còn {ev['days_left']} ngày"
        shift_html = (
            f'<div class="deadline-shift">{html.escape(ev["shift_note"])}</div>'
            if ev.get("shift_note")
            else ""
        )
        cards_html.append(
            f"""
<div class="deadline-card" style="border-left-color:{ev['severity_color']};">
    <div class="deadline-card-title">{html.escape(ev['obligation'])}</div>
    <div class="deadline-period">Kỳ: <strong>{html.escape(ev['period'])}</strong></div>
    <div class="deadline-card-meta">
        <span class="deadline-date">{ev['effective_date'].strftime('%d/%m/%Y')}</span>
        <span class="badge badge-{sev}">{html.escape(days_txt)} · {html.escape(ev['severity_label'])}</span>
    </div>
    {shift_html}
</div>
            """
        )
    st.markdown(f'<div class="kpi-grid">{"".join(cards_html)}</div>', unsafe_allow_html=True)

    c_cat, c_horizon = st.columns([2.2, 1.2])
    cat_options = ["all"] + list(REPORT_CATEGORIES.keys())
    cat_labels = {"all": "Tất cả nhóm báo cáo định kỳ", **REPORT_CATEGORIES}
    with c_cat:
        selected_cat = st.selectbox(
            "Lọc theo nhóm nghĩa vụ / báo cáo định kỳ",
            options=cat_options,
            format_func=lambda k: cat_labels[k],
            key="cal_category_filter",
        )
    horizon_options = [120, 365]
    horizon_labels = {120: "120 ngày tới", 365: "Cả năm (365 ngày tới)"}
    with c_horizon:
        selected_horizon = st.selectbox(
            "Phạm vi theo dõi",
            options=horizon_options,
            format_func=lambda d: horizon_labels[d],
            key="cal_horizon_filter",
        )

    upcoming = get_upcoming_deadlines(
        ref_date=today,
        horizon_days=selected_horizon,
        category=None if selected_cat == "all" else selected_cat,
    )
    if upcoming:
        rows: list[str] = []
        for ev in upcoming:
            sev = ev["severity"]
            days_txt = "Hôm nay" if ev["days_left"] == 0 else f"Còn {ev['days_left']} ngày"
            date_cell = f'<span class="mono" style="font-weight:600;">{ev["effective_date"].strftime("%d/%m/%Y")}</span>'
            if ev.get("shift_note"):
                date_cell += f'<div style="font-size:0.75rem;color:#475569;margin-top:0.15rem;">{html.escape(ev["shift_note"])}</div>'
            cat_badge = f"<span class='badge badge-neutral'>{html.escape(ev.get('category_label', ''))}</span>"
            recipient_txt = html.escape(ev.get("recipient", ""))
            rows.append(
                f"<tr>"
                f"<td><strong>{html.escape(ev['obligation'])}</strong>"
                f"<div style='font-size:0.75rem;color:#475569;margin-top:0.15rem;'>{html.escape(ev['legal_basis'])}</div></td>"
                f"<td>{cat_badge}<div style='font-size:0.75rem;color:#475569;margin-top:0.2rem;'>{recipient_txt}</div></td>"
                f"<td>{html.escape(ev['period'])}</td>"
                f"<td>{date_cell}</td>"
                f"<td class='mono' style='font-weight:600;color:{ev['severity_color']};'>{html.escape(days_txt)}</td>"
                f"<td><span class='badge badge-{sev}'>{html.escape(ev['severity_label'])}</span></td>"
                f"</tr>"
            )

        st.markdown(
            '<div class="gil-table-wrap"><table class="gil-table">'
            "<thead><tr>"
            "<th>Nghĩa vụ / Báo cáo</th><th>Nhóm &amp; Nơi nhận</th><th>Kỳ</th><th>Ngày hạn</th><th>Còn lại</th><th>Cảnh báo</th>"
            "</tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table></div>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div class="notice-bar">Không có mốc báo cáo nào thuộc nhóm đang chọn trong phạm vi ngày hiện tại. Chọn "Cả năm (365 ngày tới)" để xem đủ chu kỳ.</div>',
            unsafe_allow_html=True,
        )

    catalog = get_kcn_periodic_report_catalog()
    with st.expander(f"Danh mục tổng hợp {len(catalog)} báo cáo định kỳ trong năm của Công ty TNHH KCN Gilimex Bắc Ninh"):
        st.markdown(
            '<div class="notice-bar">'
            'Áp dụng cho chủ đầu tư dự án xây dựng và kinh doanh kết cấu hạ tầng KCN Thuận Thành III – Phân khu C '
            '(~196 ha, tổng vốn 1.986 tỷ đồng, trạm XLNT tập trung 4.400 m3/ngày đêm, thuộc hệ thống Tập đoàn Gilimex – GIL).'
            '</div>',
            unsafe_allow_html=True,
        )
        cat_rows: list[str] = []
        for item in catalog:
            cat_rows.append(
                f"<tr>"
                f"<td><span class='badge badge-neutral'>{html.escape(item['category_label'])}</span></td>"
                f"<td><strong>{html.escape(item['name'])}</strong>"
                f"<div style='font-size:0.75rem;color:#475569;margin-top:0.15rem;'>{html.escape(item['legal_basis'])}</div></td>"
                f"<td><strong>{html.escape(item['frequency'])}</strong>"
                f"<div style='font-size:0.75rem;color:#475569;margin-top:0.15rem;'>{html.escape(item['deadline'])}</div></td>"
                f"<td>{html.escape(item['recipient'])}</td>"
                f"<td style='font-size:0.82rem;color:#475569;'>{html.escape(item['note'])}</td>"
                f"</tr>"
            )
        st.markdown(
            '<div class="gil-table-wrap"><table class="gil-table">'
            "<thead><tr>"
            "<th style='width:15%;'>Nhóm</th>"
            "<th style='width:25%;'>Tên báo cáo &amp; Căn cứ</th>"
            "<th style='width:20%;'>Tần suất &amp; Hạn nộp</th>"
            "<th style='width:16%;'>Cơ quan nhận</th>"
            "<th style='width:24%;'>Lưu ý đặc thù KCN Gilimex</th>"
            "</tr></thead>"
            f"<tbody>{''.join(cat_rows)}</tbody></table></div>",
            unsafe_allow_html=True,
        )

    st.markdown('<div class="section-heading">2. Điểm mới trọng yếu giai đoạn 2025 – 2026</div>', unsafe_allow_html=True)
    reg_by_id = {r["id"]: r for r in regs}
    featured = [reg_by_id[rid] for rid in FEATURED_REG_IDS if rid in reg_by_id]

    for reg in featured:
        status_code, status_label = get_effective_status(reg.get("effectiveDate"), as_of=today)
        badge_cls = "badge-normal" if status_code == "active" else "badge-soon"
        st.markdown(
            f"""
<div class="reg-card">
    <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;flex-wrap:wrap;">
        <span class="reg-code">{html.escape(reg['code'])}</span>
        <div>
            <span class="badge badge-neutral">{html.escape(reg['categoryLabel'])}</span>
            <span class="badge {badge_cls}" style="margin-left:0.35rem;">{html.escape(status_label)} · {html.escape(reg.get('effectiveDate', ''))}</span>
        </div>
    </div>
    <div class="reg-title">{html.escape(reg['title'])}</div>
    <p class="reg-summary">{html.escape(reg['summary'])}</p>
</div>
            """,
            unsafe_allow_html=True,
        )
        c1, c2 = st.columns([4, 1.3])
        with c1:
            with st.expander(f"Xem nhanh bảng đối chiếu Cũ – Mới ({reg['code']})"):
                st.markdown(
                    _render_diff_table_html(reg.get("diffs") or [], reg.get("accountingTip", "")),
                    unsafe_allow_html=True,
                )
        with c2:
            st.button(
                "Mở chi tiết",
                key=f"open_reg_{reg['id']}",
                width="stretch",
                on_click=_jump_to_regulation,
                args=(reg["id"],),
            )


def _render_tab2_regulations(regs: list[dict[str, Any]]) -> None:
    today = get_vn_today()

    c_search, c_group, c_status = st.columns([2.4, 1.3, 1.1])
    with c_search:
        query = st.text_input(
            "Tìm kiếm văn bản",
            key="reg_search_query",
            placeholder="Nhập số hiệu, tên văn bản hoặc từ khóa (ví dụ: 99/2025, hoa don sai sot, 5 trieu, cham nop)...",
        )
    with c_group:
        selected_group = st.selectbox(
            "Nhóm luật",
            options=["Tất cả"] + LAW_GROUPS,
            key="reg_group_filter",
        )
    with c_status:
        selected_status = st.selectbox(
            "Trạng thái hiệu lực",
            options=["Tất cả", "Đang có hiệu lực", "Sắp có hiệu lực"],
            key="reg_status_filter",
        )

    pre_filtered: list[dict[str, Any]] = []
    for r in regs:
        if selected_group != "Tất cả" and r.get("categoryLabel") != selected_group:
            continue
        st_code, _ = get_effective_status(r.get("effectiveDate"), as_of=today)
        if selected_status == "Đang có hiệu lực" and st_code != "active":
            continue
        if selected_status == "Sắp có hiệu lực" and st_code != "upcoming":
            continue
        pre_filtered.append(r)

    filtered = search_and_rank_regulations(pre_filtered, query)

    st.caption(f"Hiển thị {len(filtered)} / {len(regs)} văn bản trong kho pháp chế.")

    if not filtered:
        st.markdown(
            '<div class="notice-bar">Không tìm thấy văn bản khớp với điều kiện lọc hiện tại. Thử xóa từ khóa hoặc chuyển Nhóm luật về Tất cả.</div>',
            unsafe_allow_html=True,
        )
        return

    filtered_ids = [r["id"] for r in filtered]
    clean_query = query.strip()
    prev_query = st.session_state.get("_last_reg_search_query", "")
    st.session_state["_last_reg_search_query"] = clean_query

    current_id = st.session_state.get("selected_reg_id")
    if (clean_query and clean_query != prev_query) or (current_id not in filtered_ids):
        current_id = filtered_ids[0]
        st.session_state["selected_reg_id"] = current_id

    id_to_label = {r["id"]: f"{r['code']} — {r['title']}" for r in filtered}
    chosen_id = st.selectbox(
        "Chọn văn bản để xem đối chiếu chi tiết",
        options=filtered_ids,
        index=filtered_ids.index(current_id),
        format_func=lambda rid: id_to_label[rid],
    )
    st.session_state["selected_reg_id"] = chosen_id
    reg = next(r for r in filtered if r["id"] == chosen_id)

    st_code, st_label = get_effective_status(reg.get("effectiveDate"), as_of=today)
    badge_cls = "badge-normal" if st_code == "active" else "badge-soon"

    st.markdown(
        f"""
<div class="reg-card" style="margin-top:0.4rem;">
    <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;flex-wrap:wrap;">
        <span class="reg-code">{html.escape(reg['code'])}</span>
        <div>
            <span class="badge badge-neutral">{html.escape(reg['categoryLabel'])}</span>
            <span class="badge {badge_cls}" style="margin-left:0.35rem;">{html.escape(st_label)}</span>
        </div>
    </div>
    <div class="reg-title" style="font-size:1.08rem;">{html.escape(reg['title'])}</div>
    <div style="font-size:0.82rem;color:#475569;margin-top:0.25rem;">
        Cơ quan ban hành: <strong>{html.escape(reg.get('issuer', ''))}</strong>
        &nbsp;·&nbsp; Ban hành: <span class="mono">{html.escape(reg.get('issueDate', ''))}</span>
        &nbsp;·&nbsp; Hiệu lực: <span class="mono"><strong>{html.escape(reg.get('effectiveDate', ''))}</strong></span>
        &nbsp;·&nbsp; Thay thế / sửa đổi: {html.escape(reg.get('replaces', 'Không'))}
    </div>
</div>
        """,
        unsafe_allow_html=True,
    )

    # Khối 1: Tóm tắt tác động (3 ý ngắn gọn)
    impact_points = (reg.get("highlights") or [])[:3]
    points_html = "".join(f"<li style='margin-bottom:0.35rem;'>{html.escape(str(pt))}</li>" for pt in impact_points)
    st.markdown(
        f"""
<div class="info-block">
    <div class="info-block-title">1. Tóm tắt tác động</div>
    <p style="font-size:0.88rem;color:#334155;margin:0 0 0.55rem 0;line-height:1.5;">{html.escape(reg.get('summary', ''))}</p>
    <ul style="margin:0;padding-left:1.2rem;font-size:0.87rem;line-height:1.5;">{points_html}</ul>
</div>
        """,
        unsafe_allow_html=True,
    )

    # Khối 2: Bảng đối chiếu Cũ – Mới
    st.markdown('<div class="info-block-title" style="margin-top:0.6rem;">2. Bảng đối chiếu Cũ – Mới</div>', unsafe_allow_html=True)
    st.markdown(
        _render_diff_table_html(reg.get("diffs") or [], reg.get("accountingTip", "")),
        unsafe_allow_html=True,
    )

    # Khối 3: Lưu ý rủi ro & Mức phạt liên quan
    risk_text = reg.get("riskAndPenalty") or reg.get("accountingTip", "")
    st.markdown(
        f"""
<div class="info-block-title" style="margin-top:0.6rem;">3. Lưu ý rủi ro & Mức phạt liên quan</div>
<div class="risk-box">{html.escape(risk_text)}</div>
        """,
        unsafe_allow_html=True,
    )


def _render_tool_accounts(accounts: list[dict[str, Any]]) -> None:
    c1, c2 = st.columns([2.5, 1.2])
    with c1:
        q = st.text_input(
            "Tra cứu số hiệu tài khoản hoặc tên nghiệp vụ",
            placeholder="Ví dụ: 111, 112, 131, 156, 215, 242, 331, 3387, 511, 642, 8211, tài sản sinh học...",
            key="acc_search_q",
        )
    with c2:
        chg_filter = st.selectbox(
            "Phân loại thay đổi",
            options=["Tất cả", "Bổ sung mới", "Chi tiết hóa", "Điều chỉnh / Lưu ý", "Giữ nguyên mã"],
            key="acc_change_filter",
        )

    matched = search_accounts_mapping(q, accounts, change_filter=chg_filter)
    st.caption(f"Tìm thấy {len(matched)} tài khoản phù hợp trong danh mục TT 200 -> TT 99/2025/TT-BTC.")

    if not matched:
        st.markdown(
            '<div class="notice-bar">Không tìm thấy tài khoản khớp. Thử nhập số hiệu tài khoản 3 chữ số (ví dụ 131, 156, 215, 242, 331, 511, 642).</div>',
            unsafe_allow_html=True,
        )
        return

    for acc in matched:
        chg = acc.get("change_type", "Giữ nguyên mã")
        badge_cls = "badge-urgent" if chg == "Bổ sung mới" else ("badge-soon" if chg in ("Chi tiết hóa", "Điều chỉnh / Lưu ý") else "badge-normal")
        st.markdown(
            f"""
<div class="acc-card">
    <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;flex-wrap:wrap;margin-bottom:0.45rem;">
        <div>
            <span class="mono" style="font-weight:600;color:#475569;">TT 200: {html.escape(acc['tt200_code'])}</span>
            <span style="margin:0 0.45rem;color:#94A3B8;">-&gt;</span>
            <span class="mono" style="font-weight:600;color:#0F766E;">TT 99/2025: {html.escape(acc['tt99_code'])}</span>
        </div>
        <div>
            <span class="badge badge-neutral">{html.escape(acc['group'])}</span>
            <span class="badge {badge_cls}" style="margin-left:0.3rem;">{html.escape(chg)}</span>
        </div>
    </div>
    <div style="font-size:0.9rem;font-weight:600;color:#0F172A;margin-bottom:0.35rem;">
        {html.escape(acc['tt99_name'])}
    </div>
    <div style="font-size:0.85rem;color:#334155;line-height:1.5;">
        <strong>Điểm cần lưu ý:</strong> {html.escape(acc['change_note'])}
    </div>
    <div class="journal-box"><strong>Ví dụ định khoản Nợ / Có:</strong>\n{html.escape(acc['journal_example'])}</div>
</div>
            """,
            unsafe_allow_html=True,
        )


def _render_tool_vat_check() -> None:
    st.markdown(
        '<div class="notice-bar">Căn cứ Luật Thuế GTGT 48/2024/QH15 và Điều 26 Nghị định 181/2025/NĐ-CP (hiệu lực từ 01/07/2025): hóa đơn từ <span class="mono"><strong>5.000.000 đ</strong></span> trở lên (đã gồm GTGT) bắt buộc thanh toán không dùng tiền mặt.</div>',
        unsafe_allow_html=True,
    )
    c1, c2 = st.columns(2)
    with c1:
        amount_vnd = st.number_input(
            "Giá trị thanh toán trên hóa đơn (VND, đã gồm GTGT)",
            min_value=0,
            value=5_000_000,
            step=100_000,
            format="%d",
            key="vat_amount_vnd",
        )
        st.caption(f"Giá trị đã nhập: {format_vnd(amount_vnd)}")
        same_day_vnd = st.number_input(
            "Tổng giá trị mua nhiều lần cùng ngày cùng NCC (VND, nhập 0 nếu chỉ có 1 hóa đơn)",
            min_value=0,
            value=0,
            step=100_000,
            format="%d",
            key="vat_same_day_vnd",
        )
    with c2:
        method = st.selectbox("Phương thức thanh toán", options=PAYMENT_METHODS, key="vat_method")
        inv_status = st.selectbox("Tình trạng hóa đơn điện tử", options=INVOICE_STATUSES, key="vat_inv_status")

    res = check_vat_deduction_v3(
        amount_vnd=amount_vnd,
        payment_method=method,
        invoice_status=inv_status,
        same_day_total_vnd=same_day_vnd,
    )
    box_cls = f"verdict-{res['status_level']}"
    st.markdown(
        f"""
<div class="{box_cls}">
    <div style="font-size:0.98rem;font-weight:700;margin-bottom:0.3rem;">{html.escape(res['conclusion'])}</div>
    <div style="font-size:0.87rem;line-height:1.5;margin-bottom:0.35rem;">{html.escape(res['detail'])}</div>
    <div style="font-size:0.8rem;color:#475569;"><strong>Căn cứ:</strong> {html.escape(res['legal_basis'])}</div>
</div>
        """,
        unsafe_allow_html=True,
    )

    col_req, col_doc = st.columns(2)
    with col_req:
        req_items = "".join(f"<li style='margin-bottom:0.3rem;'>{html.escape(x)}</li>" for x in res["additional_requirements"])
        st.markdown(
            f'<div class="info-block"><div class="info-block-title">Điều kiện cần bổ sung / Lưu ý</div>'
            f'<ul style="margin:0;padding-left:1.15rem;font-size:0.85rem;line-height:1.5;">{req_items}</ul></div>',
            unsafe_allow_html=True,
        )
    with col_doc:
        doc_items = "".join(f"<li style='margin-bottom:0.3rem;'>{html.escape(x)}</li>" for x in res["document_checklist"])
        st.markdown(
            f'<div class="info-block"><div class="info-block-title">Checklist chứng từ bắt buộc lưu hồ sơ</div>'
            f'<ul style="margin:0;padding-left:1.15rem;font-size:0.85rem;line-height:1.5;">{doc_items}</ul></div>',
            unsafe_allow_html=True,
        )


def _render_tool_cit_and_late() -> None:
    col_cit, col_late = st.columns(2)

    with col_cit:
        st.markdown('<div class="info-block-title">A. Xác định thuế suất & Thuế TNDN dự tính</div>', unsafe_allow_html=True)
        annual_rev = st.number_input(
            "Tổng doanh thu năm (VND)",
            min_value=0,
            value=12_000_000_000,
            step=500_000_000,
            format="%d",
            key="cit_annual_rev",
        )
        st.caption(f"Doanh thu năm: {format_vnd(annual_rev)}")
        taxable_inc = st.number_input(
            "Thu nhập tính thuế TNDN (VND)",
            min_value=0,
            value=1_500_000_000,
            step=50_000_000,
            format="%d",
            key="cit_taxable_inc",
        )
        has_rel = st.checkbox(
            "Có quan hệ liên kết không thuộc diện áp dụng mức ưu đãi 15%/17%",
            value=False,
            key="cit_has_rel",
        )
        cit_res = calc_cit_v3(annual_rev, taxable_inc, has_disqualifying_related_party=has_rel)
        st.markdown(
            f"""
<div class="metric-strip">
    <div class="metric-box">
        <div class="metric-label">Thuế suất áp dụng</div>
        <div class="metric-value" style="color:#0F766E;">{cit_res['rate_pct']}%</div>
    </div>
    <div class="metric-box">
        <div class="metric-label">Thuế TNDN dự tính</div>
        <div class="metric-value">{format_vnd(cit_res['estimated_tax_vnd'])}</div>
    </div>
</div>
<div class="notice-bar">
    <strong>Phân bậc:</strong> {html.escape(cit_res['tier_label'])}<br/>
    <strong>Căn cứ:</strong> {html.escape(cit_res['legal_basis'])}
</div>
            """,
            unsafe_allow_html=True,
        )

    with col_late:
        st.markdown('<div class="info-block-title">B. Tính tiền chậm nộp thuế (0,03%/ngày)</div>', unsafe_allow_html=True)
        tax_due = st.number_input(
            "Số tiền thuế chậm nộp (VND)",
            min_value=0,
            value=50_000_000,
            step=1_000_000,
            format="%d",
            key="late_tax_due",
        )
        st.caption(f"Số tiền thuế: {format_vnd(tax_due)}")
        today = get_vn_today()
        d_col1, d_col2 = st.columns(2)
        with d_col1:
            due_dt = st.date_input("Ngày hết hạn nộp", value=today - timedelta(days=10), format="DD/MM/YYYY", key="late_due_dt")
        with d_col2:
            pay_dt = st.date_input("Ngày thực nộp", value=today, format="DD/MM/YYYY", key="late_pay_dt")

        late_res = calc_late_payment_v3(tax_due, due_dt, pay_dt)
        st.markdown(
            f"""
<div class="metric-strip">
    <div class="metric-box">
        <div class="metric-label">Số ngày chậm nộp</div>
        <div class="metric-value" style="color:{'#B91C1C' if late_res['days_late'] > 0 else '#0F766E'};">{late_res['days_late']} ngày</div>
    </div>
    <div class="metric-box">
        <div class="metric-label">Tiền chậm nộp (0,03%/ngày)</div>
        <div class="metric-value">{format_vnd(late_res['late_interest_vnd'])}</div>
    </div>
</div>
<div class="notice-bar">
    <strong>Tổng thuế + chậm nộp:</strong> <span class="mono"><strong>{format_vnd(late_res['total_payable_vnd'])}</strong></span><br/>
    {html.escape(late_res['filing_penalty_ref'])}
</div>
            """,
            unsafe_allow_html=True,
        )


def _render_tool_pit() -> None:
    c1, c2 = st.columns(2)
    with c1:
        gross_vnd = st.number_input(
            "Tổng thu nhập chịu thuế tháng (VND)",
            min_value=0,
            value=25_000_000,
            step=500_000,
            format="%d",
            key="pit_gross_vnd",
        )
        st.caption(f"Thu nhập chịu thuế: {format_vnd(gross_vnd)}")
        ins_vnd = st.number_input(
            "Khoản đóng BHXH, BHYT, BHTN bắt buộc của NLĐ (VND)",
            min_value=0,
            value=2_625_000,
            step=100_000,
            format="%d",
            key="pit_ins_vnd",
        )
        dependents = st.number_input(
            "Số người phụ thuộc",
            min_value=0,
            max_value=20,
            value=1,
            step=1,
            key="pit_dependents",
        )

    with c2:
        ded_preset = st.selectbox(
            "Mức giảm trừ gia cảnh áp dụng",
            options=[
                "Mức hiện hành (11.000.000 đ bản thân / 4.400.000 đ NPT)",
                "Tùy chỉnh mức giảm trừ cập nhật",
            ],
            key="pit_ded_preset",
        )
        if ded_preset.startswith("Mức hiện hành"):
            personal_ded = 11_000_000
            dep_ded = 4_400_000
            st.markdown(
                '<div class="notice-bar" style="margin-top:0.4rem;">Đang áp dụng Nghị quyết 954/2020/UBTVQH14: bản thân <span class="mono">11.000.000 đ</span>/tháng, mỗi người phụ thuộc <span class="mono">4.400.000 đ</span>/tháng.</div>',
                unsafe_allow_html=True,
            )
        else:
            personal_ded = st.number_input(
                "Giảm trừ bản thân (VND/tháng)",
                min_value=0,
                value=15_500_000,
                step=500_000,
                format="%d",
                key="pit_custom_personal",
            )
            dep_ded = st.number_input(
                "Giảm trừ mỗi người phụ thuộc (VND/tháng)",
                min_value=0,
                value=6_200_000,
                step=200_000,
                format="%d",
                key="pit_custom_dep",
            )

    pit = calc_pit_v3(
        gross_taxable_income_vnd=gross_vnd,
        mandatory_insurance_vnd=ins_vnd,
        dependents=int(dependents),
        personal_deduction_vnd=personal_ded,
        dependent_deduction_vnd=dep_ded,
    )

    st.markdown(
        f"""
<div class="metric-strip">
    <div class="metric-box">
        <div class="metric-label">Giảm trừ bản thân</div>
        <div class="metric-value">{format_vnd(pit['personal_deduction_vnd'])}</div>
    </div>
    <div class="metric-box">
        <div class="metric-label">Giảm trừ NPT ({pit['dependents']} người)</div>
        <div class="metric-value">{format_vnd(pit['dependent_deduction_total_vnd'])}</div>
    </div>
    <div class="metric-box">
        <div class="metric-label">Thu nhập tính thuế</div>
        <div class="metric-value">{format_vnd(pit['assessable_income_vnd'])}</div>
    </div>
    <div class="metric-box">
        <div class="metric-label">Tổng thuế TNCN phải nộp</div>
        <div class="metric-value" style="color:#0F766E;">{format_vnd(pit['total_pit_vnd'])}</div>
    </div>
</div>
        """,
        unsafe_allow_html=True,
    )

    pit_rows: list[str] = []
    for row in pit["breakdown"]:
        pit_rows.append(
            "<tr>"
            f"<td><strong>{html.escape(row['bracket'])}</strong></td>"
            f"<td>{html.escape(row['range_label'])}</td>"
            f"<td class='mono' style='text-align:right;'>{row['rate_pct']}%</td>"
            f"<td class='mono' style='text-align:right;'>{format_vnd(row['taxable_portion_vnd'])}</td>"
            f"<td class='mono' style='text-align:right;font-weight:600;'>{format_vnd(row['tax_vnd'])}</td>"
            "</tr>"
        )
    st.markdown(
        '<div class="gil-table-wrap"><table class="gil-table">'
        "<thead><tr>"
        "<th>Bậc</th>"
        "<th>Khoảng thu nhập tính thuế/tháng</th>"
        '<th style="text-align:right;">Thuế suất</th>'
        '<th style="text-align:right;">Thu nhập tính thuế bậc này</th>'
        '<th style="text-align:right;">Thuế TNCN bậc này</th>'
        "</tr></thead>"
        f"<tbody>{''.join(pit_rows)}</tbody></table></div>",
        unsafe_allow_html=True,
    )


def _render_tab3_tools(accounts: list[dict[str, Any]]) -> None:
    tool_options = [
        "Chuyển đổi TK TT 200 -> TT 99",
        "Kiểm tra khấu trừ GTGT (5 triệu)",
        "Thuế TNDN & Tiền chậm nộp",
        "Tính nhanh Thuế TNCN",
    ]
    selected_tool = st.radio(
        "Chọn công cụ nghiệp vụ",
        options=tool_options,
        horizontal=True,
        label_visibility="collapsed",
        key="tool_selector",
    )

    if selected_tool == tool_options[0]:
        _render_tool_accounts(accounts)
    elif selected_tool == tool_options[1]:
        _render_tool_vat_check()
    elif selected_tool == tool_options[2]:
        _render_tool_cit_and_late()
    else:
        _render_tool_pit()


def _set_sample_question(q: str) -> None:
    st.session_state["qa_input_text"] = q
    st.session_state["qa_submitted_question"] = q


def _render_tab4_qa() -> None:
    st.markdown(
        '<div class="section-heading" style="margin-top:0.2rem;">Hỏi đáp tình huống pháp chế kế toán – thuế</div>',
        unsafe_allow_html=True,
    )

    with st.form("qa_form", clear_on_submit=False):
        q_text = st.text_input(
            "Nhập tình huống thực tế cần tra cứu",
            key="qa_input_text",
            placeholder="Ví dụ: Hóa đơn 6 triệu thanh toán tiền mặt có được khấu trừ GTGT không?",
        )
        submitted = st.form_submit_button("Tra cứu tình huống", type="primary")
        if submitted and q_text.strip():
            st.session_state["qa_submitted_question"] = q_text.strip()

    st.caption("Câu hỏi mẫu phổ biến:")
    btn_cols = st.columns(2)
    for idx, sample_q in enumerate(SAMPLE_QUESTIONS):
        with btn_cols[idx % 2]:
            st.button(
                sample_q,
                key=f"sample_q_{idx}",
                width="stretch",
                on_click=_set_sample_question,
                args=(sample_q,),
            )

    active_q = str(st.session_state.get("qa_submitted_question", "") or "").strip()
    if not active_q:
        return

    api_key = resolve_gemini_api_key(st.secrets)
    norm_key = normalize_question_key(active_q)
    with st.spinner("Đang tra cứu căn cứ pháp lý..."):
        if api_key:
            try:
                result = _cached_qa_ai(norm_key, active_q)
            except Exception:
                result = answer_offline(
                    active_q,
                    _cached_regulations(),
                    _cached_accounts(),
                    notice="Không thể kết nối dịch vụ phân tích trực tuyến. Đã tự động chuyển sang chế độ tra cứu nội bộ trên kho dữ liệu JSON.",
                )
        else:
            result = _cached_qa_local(norm_key, active_q)

    badge_cls = "badge-normal" if result["mode"] == "ai" else "badge-neutral"
    st.markdown(
        f"""
<div style="display:flex;align-items:center;justify-content:space-between;gap:0.5rem;flex-wrap:wrap;margin:0.85rem 0 0.5rem 0;">
    <div style="font-size:0.9rem;font-weight:600;color:#0F172A;">Tình huống: {html.escape(active_q)}</div>
    <span class="badge {badge_cls}">{html.escape(result['mode_label'])}</span>
</div>
        """,
        unsafe_allow_html=True,
    )

    if result.get("notice"):
        st.markdown(f'<div class="notice-bar">{html.escape(result["notice"])}</div>', unsafe_allow_html=True)

    with st.container(border=True):
        st.markdown(result["answer_md"])


def main() -> None:
    _track_visit_silently()
    _inject_styles()
    _render_header()

    if "nav_tab" not in st.session_state:
        st.session_state["nav_tab"] = TABS[0]

    active_tab = st.radio(
        "Điều hướng chính",
        options=TABS,
        horizontal=True,
        label_visibility="collapsed",
        key="nav_tab",
    )

    regs = _cached_regulations()
    accounts = _cached_accounts()

    if active_tab == TABS[0]:
        _render_tab1_calendar_and_highlights(regs)
    elif active_tab == TABS[1]:
        _render_tab2_regulations(regs)
    elif active_tab == TABS[2]:
        _render_tab3_tools(accounts)
    else:
        _render_tab4_qa()


if __name__ == "__main__":
    main()
