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

REPORT_CATEGORIES: dict[str, str] = {
    "tax_bhxh": "Thuế & BHXH",
    "land": "Đất đai KCN",
    "kcn_investment": "Đầu tư & Hạ tầng KCN",
    "env_safety": "Môi trường & PCCC KCN",
    "labor_group": "Lao động & Hợp nhất GIL",
}

CORE_MILESTONE_TYPES: set[str] = {
    "monthly_tax",
    "quarterly_tax",
    "monthly_bhxh",
    "annual_settlement",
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


def _make_event(
    *,
    event_type: str,
    category: str,
    obligation: str,
    period: str,
    nominal_date: date,
    legal_basis: str,
    recipient: str,
    extra_note: str = "",
) -> dict[str, Any]:
    eff_date, shift_note = adjust_deadline_working_day(nominal_date)
    if shift_note and extra_note:
        full_note = f"{shift_note}. {extra_note}"
    else:
        full_note = shift_note or extra_note
    return {
        "type": event_type,
        "category": category,
        "category_label": REPORT_CATEGORIES[category],
        "obligation": obligation,
        "period": period,
        "nominal_date": nominal_date,
        "effective_date": eff_date,
        "shift_note": full_note,
        "legal_basis": legal_basis,
        "recipient": recipient,
    }


def _build_all_events(center_year: int) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []

    for yr in (center_year - 1, center_year, center_year + 1):
        # 1. THUẾ & BHXH CỐT LÕI (Hàng tháng, quý, năm)
        for m in range(1, 13):
            prev_m = 12 if m == 1 else m - 1
            prev_y = yr - 1 if m == 1 else yr

            events.append(
                _make_event(
                    event_type="monthly_tax",
                    category="tax_bhxh",
                    obligation="Tờ khai & nộp thuế GTGT, TNCN (theo tháng)",
                    period=f"Tháng {prev_m:02d}/{prev_y}",
                    nominal_date=date(yr, m, 20),
                    legal_basis="Điều 44 Luật QLT 38/2019/QH14",
                    recipient="Cơ quan Thuế quản lý",
                )
            )

            events.append(
                _make_event(
                    event_type="monthly_bhxh",
                    category="tax_bhxh",
                    obligation="Đóng BHXH, BHYT, BHTN & Kinh phí Công đoàn 2% hàng tháng",
                    period=f"Tháng {m:02d}/{yr}",
                    nominal_date=_month_end(yr, m),
                    legal_basis="Luật BHXH 41/2024 & Luật Công đoàn 50/2024",
                    recipient="Cơ quan BHXH & Công đoàn cấp trên",
                )
            )

        quarterly_tax = [
            (date(yr, 1, 31), f"Quý IV/{yr - 1}", "Tạm nộp TNDN chậm nhất ngày 30/01; tờ khai GTGT, TNCN chậm nhất 31/01."),
            (date(yr, 4, 30), f"Quý I/{yr}", "Tạm nộp TNDN và tờ khai GTGT, TNCN chậm nhất ngày 30/04."),
            (date(yr, 7, 31), f"Quý II/{yr}", "Tạm nộp TNDN chậm nhất ngày 30/07; tờ khai GTGT, TNCN chậm nhất 31/07."),
            (date(yr, 10, 31), f"Quý III/{yr}", "Tạm nộp TNDN chậm nhất ngày 30/10; tờ khai GTGT, TNCN chậm nhất 31/10."),
        ]
        for d_q, q_label, q_hint in quarterly_tax:
            events.append(
                _make_event(
                    event_type="quarterly_tax",
                    category="tax_bhxh",
                    obligation="Tờ khai GTGT, TNCN & tạm nộp thuế TNDN (theo quý)",
                    period=q_label,
                    nominal_date=d_q,
                    legal_basis="Điều 44, Điều 55 Luật QLT 38/2019 & NĐ 91/2022",
                    recipient="Cơ quan Thuế quản lý",
                    extra_note=q_hint,
                )
            )

        events.append(
            _make_event(
                event_type="annual_settlement",
                category="tax_bhxh",
                obligation="BCTC năm (kiểm toán), Quyết toán TNDN, TNCN & Phụ lục GDLK",
                period=f"Năm {yr - 1}",
                nominal_date=date(yr, 3, 31),
                legal_basis="Điều 44 Luật QLT 38/2019, TT 99/2025/TT-BTC & NĐ 20/2025",
                recipient="Cơ quan Thuế, Sở Tài chính & Tập đoàn GIL",
                extra_note="Bao gồm Phụ lục Giao dịch liên kết (nếu phát sinh với Tập đoàn GIL/công ty liên kết).",
            )
        )

        # 2. ĐẤT ĐAI KCN (Tiền thuê đất hằng năm & Thuế SDĐPNN)
        events.append(
            _make_event(
                event_type="land_rent_p1",
                category="land",
                obligation="Nộp Tiền thuê đất hằng năm KCN - Kỳ 1 (50% hoặc nộp 1 lần cả năm)",
                period=f"Kỳ 1/{yr}",
                nominal_date=date(yr, 5, 31),
                legal_basis="Khoản 3 Điều 18 NĐ 126/2020/NĐ-CP & NĐ 103/2024",
                recipient="Cơ quan Thuế quản lý",
                extra_note="Áp dụng đối với diện tích đất thuê trả tiền hằng năm từ năm thứ 2 trở đi (sau thời gian miễn XDCB).",
            )
        )
        events.append(
            _make_event(
                event_type="land_rent_p2",
                category="land",
                obligation="Nộp Tiền thuê đất hằng năm KCN - Kỳ 2 (50% còn lại)",
                period=f"Kỳ 2/{yr}",
                nominal_date=date(yr, 10, 31),
                legal_basis="Khoản 3 Điều 18 NĐ 126/2020/NĐ-CP & NĐ 103/2024",
                recipient="Cơ quan Thuế quản lý",
            )
        )
        events.append(
            _make_event(
                event_type="land_non_agri_tax",
                category="land",
                obligation="Nộp Thuế Sử dụng đất phi nông nghiệp (đất SXKD KCN)",
                period=f"Năm {yr}",
                nominal_date=date(yr, 10, 31),
                legal_basis="Khoản 2 Điều 18 NĐ 126/2020 & TT 153/2011/TT-BTC",
                recipient="Cơ quan Thuế quản lý",
                extra_note="Thuế suất 0,03%; nếu phát sinh chênh lệch theo tờ khai tổng hợp thì nộp chậm nhất 31/03 năm sau.",
            )
        )

        # 3. ĐẦU TƯ, HẠ TẦNG KCN & KINH DOANH BĐS KCN
        kcn_quarterly = [
            (date(yr, 1, 10), f"Quý IV/{yr - 1}"),
            (date(yr, 4, 10), f"Quý I/{yr}"),
            (date(yr, 7, 10), f"Quý II/{yr}"),
            (date(yr, 10, 10), f"Quý III/{yr}"),
        ]
        for d_kcn, q_lbl in kcn_quarterly:
            events.append(
                _make_event(
                    event_type="kcn_invest_q",
                    category="kcn_investment",
                    obligation="Báo cáo tình hình thực hiện dự án đầu tư & hoạt động KCN (theo quý)",
                    period=q_lbl,
                    nominal_date=d_kcn,
                    legal_basis="Điều 102 NĐ 31/2021, NĐ 35/2022 & TT 03/2021/TT-BKHĐT",
                    recipient="BQL các KCN Bắc Ninh & Hệ thống TTQG về đầu tư",
                    extra_note="Báo cáo tiến độ hạ tầng, diện tích đất cho thuê lại, tỷ lệ lấp đầy và số DN thứ cấp trước ngày 10 tháng đầu quý sau.",
                )
            )
            events.append(
                _make_event(
                    event_type="re_market_q",
                    category="kcn_investment",
                    obligation="Báo cáo tình hình giao dịch & kinh doanh bất động sản KCN (theo quý)",
                    period=q_lbl,
                    nominal_date=d_kcn,
                    legal_basis="Khoản 6 Điều 17 NĐ 94/2024/NĐ-CP (Luật KDBĐS 2023)",
                    recipient="Sở Xây dựng Bắc Ninh",
                    extra_note="Kê khai sản phẩm đất có hạ tầng/nhà xưởng đủ điều kiện kinh doanh và giao dịch cho thuê lại trong quý.",
                )
            )

        events.append(
            _make_event(
                event_type="re_market_y",
                category="kcn_investment",
                obligation="Báo cáo tình hình giao dịch & kinh doanh bất động sản KCN (cả năm)",
                period=f"Năm {yr - 1}",
                nominal_date=date(yr, 1, 15),
                legal_basis="Khoản 6 Điều 17 NĐ 94/2024/NĐ-CP",
                recipient="Sở Xây dựng Bắc Ninh",
            )
        )
        events.append(
            _make_event(
                event_type="kcn_supervision_y",
                category="kcn_investment",
                obligation="Báo cáo giám sát, đánh giá thực hiện đầu tư cả năm (Mẫu số 13)",
                period=f"Năm {yr - 1}",
                nominal_date=date(yr, 2, 10),
                legal_basis="NĐ 29/2021/NĐ-CP & TT 05/2023/TT-BKHĐT",
                recipient="BQL các KCN Bắc Ninh",
                extra_note="Đánh giá tiến độ góp vốn, giải phóng mặt bằng, đầu tư hạ tầng theo Giấy CNĐKĐT.",
            )
        )
        events.append(
            _make_event(
                event_type="kcn_invest_y",
                category="kcn_investment",
                obligation="Báo cáo tình hình thực hiện dự án đầu tư KCN hằng năm",
                period=f"Năm {yr - 1}",
                nominal_date=date(yr, 3, 31),
                legal_basis="Điều 102 NĐ 31/2021 & TT 03/2021/TT-BKHĐT",
                recipient="BQL các KCN Bắc Ninh & Cơ quan Thống kê",
            )
        )
        events.append(
            _make_event(
                event_type="kcn_supervision_6m",
                category="kcn_investment",
                obligation="Báo cáo giám sát, đánh giá thực hiện đầu tư 6 tháng đầu năm (Mẫu số 13)",
                period=f"6 tháng đầu năm {yr}",
                nominal_date=date(yr, 7, 10),
                legal_basis="NĐ 29/2021/NĐ-CP & TT 05/2023/TT-BKHĐT",
                recipient="BQL các KCN Bắc Ninh",
            )
        )

        # 4. MÔI TRƯỜNG, TÀI NGUYÊN NƯỚC & PCCC KCN
        for d_ww, ww_lbl in (
            (date(yr, 1, 20), f"Quý IV/{yr - 1}"),
            (date(yr, 4, 20), f"Quý I/{yr}"),
            (date(yr, 7, 20), f"Quý II/{yr}"),
            (date(yr, 10, 20), f"Quý III/{yr}"),
        ):
            events.append(
                _make_event(
                    event_type="env_wastewater_fee",
                    category="env_safety",
                    obligation="Tờ khai & nộp Phí BVMT đối với nước thải công nghiệp (theo quý)",
                    period=ww_lbl,
                    nominal_date=d_ww,
                    legal_basis="Điều 8 NĐ 346/2025/NĐ-CP (hiệu lực 01/01/2026, thay NĐ 53/2020)",
                    recipient="Sở Nông nghiệp và Môi trường Bắc Ninh & Kho bạc Nhà nước",
                    extra_note="Áp dụng cho Trạm XLNT tập trung KCN (4.400 m3/ngày đêm); nộp chậm nhất ngày 20 tháng đầu quý sau.",
                )
            )
        events.append(
            _make_event(
                event_type="env_annual_kcn",
                category="env_safety",
                obligation="Báo cáo công tác Bảo vệ môi trường hằng năm của Chủ đầu tư KCN (Mẫu 06)",
                period=f"Năm {yr - 1}",
                nominal_date=date(yr, 1, 20),
                legal_basis="Luật BVMT 2020, NĐ 05/2025 & TT 07/2025/TT-BTNMT",
                recipient="BQL các KCN & Sở Nông nghiệp và Môi trường Bắc Ninh",
                extra_note="DN thứ cấp trong KCN nộp trước 15/01; Chủ đầu tư KCN tổng hợp kèm số liệu Trạm XLNT tập trung (4.400 m3/ngày đêm) nộp trước 20/01.",
            )
        )
        events.append(
            _make_event(
                event_type="water_resource_y",
                category="env_safety",
                obligation="Báo cáo tình hình khai thác, sử dụng tài nguyên nước hằng năm",
                period=f"Năm {yr - 1}",
                nominal_date=date(yr, 1, 30),
                legal_basis="Khoản 1 Điều 29 NĐ 54/2024/NĐ-CP (Luật TNN 2023)",
                recipient="Cơ quan cấp phép & Sở Nông nghiệp và Môi trường",
                extra_note="Áp dụng nếu KCN có giấy phép khai thác nước mặt/nước dưới đất (Mẫu 60/61).",
            )
        )
        for d_pccc, p_lbl in (
            (date(yr, 6, 15), f"6 tháng đầu năm {yr}"),
            (date(yr, 12, 15), f"6 tháng cuối năm {yr}"),
        ):
            events.append(
                _make_event(
                    event_type="pccc_6m",
                    category="env_safety",
                    obligation="Báo cáo kết quả công tác PCCC và CNCH định kỳ 6 tháng (Mẫu PC04)",
                    period=p_lbl,
                    nominal_date=d_pccc,
                    legal_basis="Khoản 2 Điều 14 NĐ 105/2025/NĐ-CP & Luật PCCC 55/2024/QH15",
                    recipient="Cảnh sát PCCC & CNCH / UBND cấp xã",
                    extra_note="Kèm kết quả tự kiểm tra an toàn PCCC và duy trì bảo hiểm cháy nổ bắt buộc hạ tầng KCN.",
                )
            )

        # 5. LAO ĐỘNG, ATVSLĐ & BÁO CÁO HỢP NHẤT TẬP ĐOÀN GILIMEX (GIL)
        events.append(
            _make_event(
                event_type="osh_annual",
                category="labor_group",
                obligation="Báo cáo công tác An toàn, vệ sinh lao động (ATVSLĐ) hằng năm",
                period=f"Năm {yr - 1}",
                nominal_date=date(yr, 1, 10),
                legal_basis="Thông tư 07/2016/TT-BLĐTBXH",
                recipient="Sở Nội vụ & Sở Y tế Bắc Ninh",
            )
        )
        for d_lab, l_lbl in (
            (date(yr, 6, 5), f"6 tháng đầu năm {yr}"),
            (date(yr, 12, 5), f"Cả năm {yr}"),
        ):
            events.append(
                _make_event(
                    event_type="labor_usage_6m",
                    category="labor_group",
                    obligation="Báo cáo tình hình sử dụng lao động định kỳ 6 tháng (Mẫu 01/PLI)",
                    period=l_lbl,
                    nominal_date=d_lab,
                    legal_basis="Nghị định 145/2020/NĐ-CP",
                    recipient="Sở Nội vụ Bắc Ninh (Cổng DVCQG) & Cơ quan BHXH",
                )
            )

        for d_grp, g_lbl in (
            (date(yr, 1, 20), f"Quý IV/{yr - 1}"),
            (date(yr, 4, 20), f"Quý I/{yr}"),
            (date(yr, 7, 20), f"Quý II/{yr}"),
            (date(yr, 10, 20), f"Quý III/{yr}"),
        ):
            events.append(
                _make_event(
                    event_type="group_consol_q",
                    category="labor_group",
                    obligation="Gửi BCTC quý về Tập đoàn Gilimex (GIL) phục vụ hợp nhất công ty niêm yết",
                    period=g_lbl,
                    nominal_date=d_grp,
                    legal_basis="Điều 14 Thông tư 96/2020/TT-BTC",
                    recipient="Ban Tài chính Kế toán Tập đoàn (GIL)",
                    extra_note="Mốc tham chiếu đủ 4 quý/năm để công ty mẹ niêm yết (GIL) kịp hợp nhất và công bố trong 20-30 ngày sau kết thúc quý.",
                )
            )
        events.append(
            _make_event(
                event_type="group_consol_6m",
                category="labor_group",
                obligation="Hoàn tất BCTC bán niên soát xét phục vụ hợp nhất Tập đoàn Gilimex (GIL)",
                period=f"Bán niên {yr}",
                nominal_date=date(yr, 8, 14),
                legal_basis="Điều 14 Thông tư 96/2020/TT-BTC",
                recipient="Ban Tài chính Kế toán Tập đoàn (GIL) & Kiểm toán độc lập",
                extra_note="Công ty mẹ niêm yết có công ty con phải công bố BCTC bán niên soát xét chậm nhất 60 ngày từ 30/06 (29/08).",
            )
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
    """Trả về 4 mốc gần nhất đại diện cho đúng 4 nhóm nghĩa vụ cốt lõi (tháng, quý, BHXH, quyết toán năm)."""
    today = ref_date or get_vn_today()
    all_events = _build_all_events(today.year)
    future = [
        ev
        for ev in all_events
        if ev["effective_date"] >= today and ev["type"] in CORE_MILESTONE_TYPES
    ]
    future.sort(key=lambda x: (x["effective_date"], x["nominal_date"]))

    picked: list[dict[str, Any]] = []
    seen_types: set[str] = set()
    for ev in future:
        t = ev["type"]
        if t not in seen_types:
            seen_types.add(t)
            picked.append(_annotate_event(ev, today))
        if len(seen_types) == len(CORE_MILESTONE_TYPES):
            break

    picked.sort(key=lambda x: (x["effective_date"], x["nominal_date"]))
    return picked


def get_upcoming_deadlines(
    ref_date: date | None = None,
    horizon_days: int = 120,
    category: str | None = None,
) -> list[dict[str, Any]]:
    """Trả về toàn bộ các mốc nghĩa vụ thuế, BHXH và báo cáo định kỳ KCN trong khoảng horizon_days ngày tới."""
    today = ref_date or get_vn_today()
    horizon = today + timedelta(days=horizon_days)
    all_events = _build_all_events(today.year)

    valid_cat = category if category in REPORT_CATEGORIES else None

    upcoming = [
        _annotate_event(ev, today)
        for ev in all_events
        if today <= ev["effective_date"] <= horizon
        and (valid_cat is None or ev["category"] == valid_cat)
    ]

    # Luôn đảm bảo có mốc Quyết toán năm (31/03) gần nhất khi xem Tất cả hoặc Thuế & BHXH
    if valid_cat in (None, "tax_bhxh") and not any(ev["type"] == "annual_settlement" for ev in upcoming):
        annuals = [ev for ev in all_events if ev["type"] == "annual_settlement" and ev["effective_date"] >= today]
        annuals.sort(key=lambda x: x["effective_date"])
        if annuals:
            upcoming.append(_annotate_event(annuals[0], today))

    upcoming.sort(key=lambda x: (x["effective_date"], x["nominal_date"], x["category"]))
    return upcoming


def get_kcn_periodic_report_catalog() -> list[dict[str, Any]]:
    """Danh mục tổng hợp toàn bộ báo cáo định kỳ trong năm của Công ty TNHH KCN Gilimex Bắc Ninh."""
    return [
        {
            "category_label": REPORT_CATEGORIES["tax_bhxh"],
            "name": "Tờ khai & nộp thuế GTGT, TNCN",
            "frequency": "Hàng tháng / Hàng quý",
            "deadline": "Ngày 20 tháng sau (tháng) hoặc ngày cuối tháng đầu quý sau (quý)",
            "recipient": "Cơ quan Thuế quản lý",
            "legal_basis": "Điều 44 Luật QLT 38/2019/QH14",
            "note": "Kê khai tách riêng hoạt động cho thuê lại đất có hạ tầng, phí quản lý và dịch vụ xử lý nước thải.",
        },
        {
            "category_label": REPORT_CATEGORIES["tax_bhxh"],
            "name": "Tạm nộp thuế TNDN theo quý",
            "frequency": "Hàng quý",
            "deadline": "Ngày 30/01, 30/04, 30/07, 30/10",
            "recipient": "Cơ quan Thuế quản lý",
            "legal_basis": "Điều 55 Luật QLT 38/2019 & NĐ 91/2022",
            "note": "Tổng 4 quý tạm nộp phải đạt tối thiểu 80% số thuế TNDN phải nộp cả năm để tránh tính tiền chậm nộp.",
        },
        {
            "category_label": REPORT_CATEGORIES["tax_bhxh"],
            "name": "BCTC năm (kiểm toán), Quyết toán TNDN, TNCN & Phụ lục GDLK",
            "frequency": "Hàng năm",
            "deadline": "Ngày 31/03 năm sau",
            "recipient": "Cơ quan Thuế, Sở Tài chính & Tập đoàn GIL",
            "legal_basis": "Luật QLT 38/2019, TT 99/2025/TT-BTC & NĐ 20/2025",
            "note": "Lưu ý lập đầy đủ Phụ lục Giao dịch liên kết khi có vay vốn, bảo lãnh hoặc dịch vụ quản lý với Tập đoàn GIL.",
        },
        {
            "category_label": REPORT_CATEGORIES["tax_bhxh"],
            "name": "Đóng BHXH, BHYT, BHTN & Kinh phí Công đoàn 2%",
            "frequency": "Hàng tháng",
            "deadline": "Ngày cuối cùng của tháng",
            "recipient": "Cơ quan BHXH & Công đoàn cấp trên",
            "legal_basis": "Luật BHXH 41/2024 & Luật Công đoàn 50/2024",
            "note": "Trích nộp KPCĐ 2% đồng thời với kỳ đóng BHXH bắt buộc hằng tháng.",
        },
        {
            "category_label": REPORT_CATEGORIES["land"],
            "name": "Nộp Tiền thuê đất hằng năm (diện tích đất KCN)",
            "frequency": "2 kỳ / năm (hoặc 1 lần)",
            "deadline": "Kỳ 1: 31/05 (50% hoặc cả năm); Kỳ 2: 31/10 (50% còn lại)",
            "recipient": "Cơ quan Thuế quản lý",
            "legal_basis": "Khoản 3 Điều 18 NĐ 126/2020 & NĐ 103/2024",
            "note": "Theo dõi kỹ thời gian miễn tiền thuê đất trong giai đoạn XDCB cơ bản và hồ sơ giao/thuê đất từng đợt (196 ha).",
        },
        {
            "category_label": REPORT_CATEGORIES["land"],
            "name": "Nộp Thuế Sử dụng đất phi nông nghiệp (đất SXKD KCN)",
            "frequency": "Hàng năm",
            "deadline": "Ngày 31/10 hằng năm (chênh lệch tờ khai tổng hợp: 31/03 năm sau)",
            "recipient": "Cơ quan Thuế quản lý",
            "legal_basis": "Khoản 2 Điều 18 NĐ 126/2020 & TT 153/2011/TT-BTC",
            "note": "Khai lần đầu hoặc khi có biến động diện tích đất trong 30 ngày bằng Mẫu 02/TK-SDDPNN; thuế suất 0,03%.",
        },
        {
            "category_label": REPORT_CATEGORIES["kcn_investment"],
            "name": "Báo cáo tình hình thực hiện dự án đầu tư & hoạt động KCN",
            "frequency": "Hàng quý & Hàng năm",
            "deadline": "Quý: trước 10/01, 10/04, 10/07, 10/10; Năm: trước 31/03 năm sau",
            "recipient": "BQL các KCN Bắc Ninh, Cơ quan Thống kê & Cổng TTQG về đầu tư",
            "legal_basis": "Điều 102 NĐ 31/2021, NĐ 35/2022 & TT 03/2021/TT-BKHĐT",
            "note": "Cập nhật tiến độ giải ngân vốn (1.986 tỷ đồng), diện tích san nền, hạ tầng, đất sạch bàn giao và tỷ lệ lấp đầy.",
        },
        {
            "category_label": REPORT_CATEGORIES["kcn_investment"],
            "name": "Báo cáo giám sát, đánh giá thực hiện đầu tư (Mẫu số 13)",
            "frequency": "6 tháng & Hàng năm",
            "deadline": "6 tháng: trước 10/07; Cả năm: trước 10/02 năm sau",
            "recipient": "BQL các KCN Bắc Ninh",
            "legal_basis": "NĐ 29/2021/NĐ-CP & TT 05/2023/TT-BKHĐT",
            "note": "Đối chiếu khớp số liệu diện tích đất cho thuê lại và tổng vốn đầu tư thực hiện với báo cáo theo TT 03/2021.",
        },
        {
            "category_label": REPORT_CATEGORIES["kcn_investment"],
            "name": "Báo cáo tình hình giao dịch & kinh doanh bất động sản KCN",
            "frequency": "Hàng quý & Hàng năm",
            "deadline": "Quý: trước 10/01, 10/04, 10/07, 10/10; Năm: trước 15/01 năm sau",
            "recipient": "Sở Xây dựng Bắc Ninh",
            "legal_basis": "Khoản 6 Điều 17 NĐ 94/2024/NĐ-CP (Luật KDBĐS 2023)",
            "note": "Kê khai quỹ đất công nghiệp gắn hạ tầng, nhà xưởng đủ điều kiện đưa vào kinh doanh và giao dịch trong kỳ.",
        },
        {
            "category_label": REPORT_CATEGORIES["env_safety"],
            "name": "Tờ khai & nộp Phí BVMT đối với nước thải công nghiệp",
            "frequency": "Hàng quý",
            "deadline": "Chậm nhất ngày 20/01, 20/04, 20/07, 20/10",
            "recipient": "Sở Nông nghiệp và Môi trường Bắc Ninh & Kho bạc Nhà nước",
            "legal_basis": "Điều 8 NĐ 346/2025/NĐ-CP (hiệu lực 01/01/2026, thay NĐ 53/2020)",
            "note": "Bắt buộc đối với Trạm xử lý nước thải tập trung KCN (4.400 m3/ngày đêm); tự tính theo lưu lượng và hàm lượng ô nhiễm thực tế trong quý.",
        },
        {
            "category_label": REPORT_CATEGORIES["env_safety"],
            "name": "Báo cáo công tác Bảo vệ môi trường của Chủ đầu tư KCN (Mẫu 06)",
            "frequency": "Hàng năm",
            "deadline": "Trước ngày 20/01 năm sau (DN thứ cấp trong KCN nộp trước 15/01)",
            "recipient": "BQL các KCN & Sở Nông nghiệp và Môi trường Bắc Ninh",
            "legal_basis": "Luật BVMT 2020, NĐ 05/2025 & TT 07/2025/TT-BTNMT",
            "note": "Tổng hợp kết quả vận hành Trạm xử lý nước thải tập trung (4.400 m3/ngày đêm), quan trắc tự động và chất thải rắn.",
        },
        {
            "category_label": REPORT_CATEGORIES["env_safety"],
            "name": "Báo cáo tình hình khai thác, sử dụng tài nguyên nước",
            "frequency": "Hàng năm (nếu có giấy phép)",
            "deadline": "Trước ngày 30/01 năm sau",
            "recipient": "Cơ quan cấp phép & Sở Nông nghiệp và Môi trường",
            "legal_basis": "Khoản 1 Điều 29 NĐ 54/2024/NĐ-CP",
            "note": "Lập theo Mẫu 60 (nước mặt) hoặc Mẫu 61 (nước dưới đất) nếu KCN được cấp phép khai thác trực tiếp.",
        },
        {
            "category_label": REPORT_CATEGORIES["env_safety"],
            "name": "Báo cáo kết quả công tác PCCC và CNCH (Mẫu PC04)",
            "frequency": "Định kỳ 6 tháng",
            "deadline": "Trước 15/06 (6 tháng đầu năm) và trước 15/12 (6 tháng cuối năm)",
            "recipient": "Cảnh sát PCCC & CNCH / UBND cấp xã",
            "legal_basis": "Khoản 2 Điều 14 NĐ 105/2025/NĐ-CP & Luật PCCC 55/2024/QH15",
            "note": "Lưu kèm biên bản tự kiểm tra PCCC định kỳ, bảo trì hệ thống cấp nước chữa cháy KCN và bảo hiểm cháy nổ bắt buộc.",
        },
        {
            "category_label": REPORT_CATEGORIES["labor_group"],
            "name": "Báo cáo tình hình sử dụng lao động (Mẫu 01/PLI)",
            "frequency": "Định kỳ 6 tháng",
            "deadline": "Trước 05/06 (6 tháng đầu năm) và trước 05/12 (cả năm)",
            "recipient": "Sở Nội vụ Bắc Ninh (Cổng DVCQG) & Cơ quan BHXH",
            "legal_basis": "Nghị định 145/2020/NĐ-CP",
            "note": "Nộp trực tuyến qua Cổng Dịch vụ công Quốc gia để liên thông cơ quan quản lý lao động và BHXH.",
        },
        {
            "category_label": REPORT_CATEGORIES["labor_group"],
            "name": "Báo cáo công tác An toàn, vệ sinh lao động (ATVSLĐ)",
            "frequency": "Hàng năm",
            "deadline": "Trước ngày 10/01 năm sau",
            "recipient": "Sở Nội vụ & Sở Y tế Bắc Ninh",
            "legal_basis": "Thông tư 07/2016/TT-BLĐTBXH",
            "note": "Tổng hợp tai nạn lao động, huấn luyện ATVSLĐ và khám sức khỏe định kỳ cho nhân sự ban quản lý/vận hành KCN.",
        },
        {
            "category_label": REPORT_CATEGORIES["labor_group"],
            "name": "BCTC quý & bán niên soát xét phục vụ hợp nhất Tập đoàn Gilimex (GIL)",
            "frequency": "Hàng quý (4 quý) & Bán niên",
            "deadline": "Quý: ~20/01, 20/04, 20/07, 20/10; Bán niên soát xét: ~14/08 (mẹ công bố trước 29/08)",
            "recipient": "Ban Tài chính Kế toán Tập đoàn (GIL) & Kiểm toán độc lập",
            "legal_basis": "Điều 14 Thông tư 96/2020/TT-BTC",
            "note": "Đảm bảo đối chiếu công nợ nội bộ, vốn góp và doanh thu nhận trước (TK 3387) kịp tiến độ công bố đủ 4 quý và bán niên của công ty mẹ niêm yết GIL.",
        },
    ]
