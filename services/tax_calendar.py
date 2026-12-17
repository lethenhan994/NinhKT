from datetime import date, timedelta
from typing import Any

from services.data_loader import get_vn_today

FIXED_VN_HOLIDAYS: set[tuple[int, int]] = {
    (1, 1),   # Tết Dương lịch
    (4, 30),  # Ngày Giải phóng miền Nam
    (5, 1),   # Ngày Quốc tế Lao động
    (9, 2),   # Quốc khánh
}

WEEKDAY_VN: dict[int, str] = {
    0: "Thứ 2",
    1: "Thứ 3",
    2: "Thứ 4",
    3: "Thứ 5",
    4: "Thứ 6",
    5: "Thứ 7",
    6: "Chủ nhật",
}


def _month_end(year: int, month: int) -> date:
    next_m = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return next_m - timedelta(days=1)


def adjust_deadline_working_day(nominal_date: date) -> tuple[date, str]:
    """Nếu ngày hạn rơi vào Thứ 7, Chủ nhật hoặc ngày lễ cố định, tự động dời sang ngày làm việc liền kề tiếp theo."""
    cur = nominal_date
    while cur.weekday() >= 5 or (cur.month, cur.day) in FIXED_VN_HOLIDAYS:
        cur += timedelta(days=1)
    if cur == nominal_date:
        return cur, ""
    day_name = WEEKDAY_VN.get(nominal_date.weekday(), "")
    reason = day_name if nominal_date.weekday() >= 5 else "ngày lễ"
    note = f"Hạn gốc {nominal_date.strftime('%d/%m/%Y')} ({reason}) -> ngày làm việc liền kề {cur.strftime('%d/%m/%Y')}"
    return cur, note


def classify_deadline_severity(days_left: int) -> tuple[str, str, str]:
    """Phân loại mức cảnh báo theo số ngày còn lại.

    Returns: (severity_code, label, hex_color)
    """
    if days_left <= 5:
        return "urgent", "Khẩn", "#B91C1C"
    if days_left <= 15:
        return "soon", "Sắp tới", "#B45309"
    return "normal", "Bình thường", "#0F766E"


def _build_all_events(center_year: int) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []

    for yr in (center_year - 1, center_year, center_year + 1):
        # 1. Hàng tháng: Tờ khai & nộp thuế GTGT, TNCN (ngày 20 tháng sau) và Đóng BHXH (cuối tháng)
        for m in range(1, 13):
            prev_m = 12 if m == 1 else m - 1
            prev_y = yr - 1 if m == 1 else yr

            d20 = date(yr, m, 20)
            eff_20, note_20 = adjust_deadline_working_day(d20)
            events.append(
                {
                    "type": "monthly_tax",
                    "obligation": "Tờ khai & nộp thuế GTGT, TNCN (theo tháng)",
                    "period": f"Tháng {prev_m:02d}/{prev_y}",
                    "nominal_date": d20,
                    "effective_date": eff_20,
                    "shift_note": note_20,
                    "legal_basis": "Điều 44 Luật QLT 38/2019/QH14",
                }
            )

            me = _month_end(yr, m)
            eff_me, note_me = adjust_deadline_working_day(me)
            events.append(
                {
                    "type": "monthly_bhxh",
                    "obligation": "Đóng BHXH, BHYT, BHTN hàng tháng",
                    "period": f"Tháng {m:02d}/{yr}",
                    "nominal_date": me,
                    "effective_date": eff_me,
                    "shift_note": note_me,
                    "legal_basis": "Luật BHXH 41/2024/QH15",
                }
            )

        # 2. Theo quý: Tờ khai GTGT, TNCN & tạm nộp thuế TNDN (ngày cuối tháng đầu quý tiếp theo)
        quarterly = [
            (date(yr, 1, 31), f"Quý IV/{yr - 1}", "Tạm nộp TNDN chậm nhất ngày 30/01; tờ khai GTGT, TNCN chậm nhất 31/01."),
            (date(yr, 4, 30), f"Quý I/{yr}", "Tạm nộp TNDN và tờ khai GTGT, TNCN chậm nhất ngày 30/04."),
            (date(yr, 7, 31), f"Quý II/{yr}", "Tạm nộp TNDN chậm nhất ngày 30/07; tờ khai GTGT, TNCN chậm nhất 31/07."),
            (date(yr, 10, 31), f"Quý III/{yr}", "Tạm nộp TNDN chậm nhất ngày 30/10; tờ khai GTGT, TNCN chậm nhất 31/10."),
        ]
        for d_q, q_label, q_hint in quarterly:
            eff_q, note_q = adjust_deadline_working_day(d_q)
            full_note = f"{note_q}. {q_hint}".strip(". ") if note_q else q_hint
            events.append(
                {
                    "type": "quarterly_tax",
                    "obligation": "Tờ khai GTGT, TNCN & tạm nộp thuế TNDN (theo quý)",
                    "period": q_label,
                    "nominal_date": d_q,
                    "effective_date": eff_q,
                    "shift_note": full_note,
                    "legal_basis": "Điều 44, Điều 55 Luật QLT 38/2019 & NĐ 91/2022",
                }
            )

        # 3. Theo năm: Báo cáo tài chính & Quyết toán thuế TNDN, TNCN (ngày 31/03 hằng năm)
        d_annual = date(yr, 3, 31)
        eff_annual, note_annual = adjust_deadline_working_day(d_annual)
        events.append(
            {
                "type": "annual_settlement",
                "obligation": "Báo cáo tài chính & Quyết toán thuế TNDN, TNCN năm",
                "period": f"Năm {yr - 1}",
                "nominal_date": d_annual,
                "effective_date": eff_annual,
                "shift_note": note_annual,
                "legal_basis": "Điều 44 Luật QLT 38/2019 & TT 99/2025/TT-BTC",
            }
        )

    return events


def _annotate_event(ev: dict[str, Any], today: date) -> dict[str, Any]:
    days_left = (ev["effective_date"] - today).days
    sev_code, sev_label, sev_color = classify_deadline_severity(days_left)
    annotated = dict(ev)
    annotated["days_left"] = days_left
    annotated["severity"] = sev_code
    annotated["severity_label"] = sev_label
    annotated["severity_color"] = sev_color
    return annotated


def get_next_key_milestones(ref_date: date | None = None) -> list[dict[str, Any]]:
    """Trả về 4 mốc gần nhất đại diện cho đúng 4 nhóm nghĩa vụ (tháng, quý, BHXH, quyết toán năm)."""
    today = ref_date or get_vn_today()
    all_events = _build_all_events(today.year)
    future = [ev for ev in all_events if ev["effective_date"] >= today]
    future.sort(key=lambda x: (x["effective_date"], x["nominal_date"]))

    picked: list[dict[str, Any]] = []
    seen_types: set[str] = set()
    for ev in future:
        t = ev["type"]
        if t not in seen_types:
            seen_types.add(t)
            picked.append(_annotate_event(ev, today))
        if len(seen_types) == 4:
            break

    picked.sort(key=lambda x: (x["effective_date"], x["nominal_date"]))
    return picked


def get_upcoming_deadlines(ref_date: date | None = None, horizon_days: int = 120) -> list[dict[str, Any]]:
    """Trả về toàn bộ các mốc nghĩa vụ thuế & BHXH trong khoảng horizon_days ngày tới (kèm mốc quyết toán năm gần nhất)."""
    today = ref_date or get_vn_today()
    horizon = today + timedelta(days=horizon_days)
    all_events = _build_all_events(today.year)

    upcoming = [
        _annotate_event(ev, today)
        for ev in all_events
        if today <= ev["effective_date"] <= horizon
    ]

    # Luôn đảm bảo có mốc Quyết toán năm (31/03) gần nhất để kế toán theo dõi kế hoạch năm
    if not any(ev["type"] == "annual_settlement" for ev in upcoming):
        annuals = [ev for ev in all_events if ev["type"] == "annual_settlement" and ev["effective_date"] >= today]
        annuals.sort(key=lambda x: x["effective_date"])
        if annuals:
            upcoming.append(_annotate_event(annuals[0], today))

    upcoming.sort(key=lambda x: (x["effective_date"], x["nominal_date"]))
    return upcoming
