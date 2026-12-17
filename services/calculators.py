from datetime import date, timedelta
from typing import Any

FCT_INDUSTRY_RATES: dict[str, dict[str, Any]] = {
    "Dịch vụ thông thường (quảng cáo, tư vấn, SaaS...)": {"vat": 0.05, "cit": 0.05},
    "Bản quyền phần mềm / Sở hữu trí tuệ": {"vat": 0.00, "cit": 0.10},
    "Thương mại (cung cấp hàng hóa kèm dịch vụ tại VN)": {"vat": 0.01, "cit": 0.01},
    "Cho thuê máy móc, thiết bị": {"vat": 0.05, "cit": 0.05},
    "Lãi tiền vay nước ngoài": {"vat": 0.00, "cit": 0.05},
}

TT200_TO_TT99_MAPPING: list[dict[str, str]] = [
    {
        "group": "Tài sản dài hạn",
        "tt200": "Chưa tách riêng tài khoản tài sản sinh học",
        "tt99": "Bổ sung TK 215 — Tài sản sinh học",
        "note": "Áp dụng cho cây trồng, vật nuôi phục vụ hoạt động nông nghiệp theo chuẩn mực mới.",
    },
    {
        "group": "Chi phí thuế TNDN",
        "tt200": "TK 8211 — Chi phí thuế TNDN hiện hành",
        "tt99": "Bổ sung TK chi tiết 82112 (Thuế TNDN bổ sung theo Thuế tối thiểu toàn cầu)",
        "note": "Tách riêng phần thuế TNDN bổ sung theo quy định IIR/QDMTT.",
    },
    {
        "group": "Báo cáo tình hình tài chính",
        "tt200": "Tên gọi: Bảng cân đối kế toán (chưa có mã số 124, 125, 126)",
        "tt99": "Bổ sung mã số 124, 125, 126; sửa đổi chỉ tiêu 134 (Tài sản ngắn hạn phát sinh từ hợp đồng)",
        "note": "Cập nhật lại ánh xạ công thức lập BCTC trên phần mềm kế toán từ kỳ 01/01/2026.",
    },
    {
        "group": "Quy chế & Quản trị nội bộ",
        "tt200": "Chưa bắt buộc ban hành Quy chế quản trị nội bộ & Quy chế hạch toán riêng",
        "tt99": "Khoản 2 Điều 3: Tự xây dựng Quy chế quản trị nội bộ, kiểm soát nội bộ và Quy chế hạch toán khi tùy biến TK/chứng từ",
        "note": "Doanh nghiệp được tự chủ thiết kế sổ sách/TK nhưng phải có văn bản nội bộ quy định rõ.",
    },
    {
        "group": "Đơn vị tiền tệ BCTC",
        "tt200": "Quy định chuyển đổi BCTC ngoại tệ sang VND rải rác ở các hướng dẫn",
        "tt99": "Khoản 3 Điều 6: Chuẩn hóa phương pháp chuyển đổi BCTC lập bằng ngoại tệ sang VND khi công bố và kiểm toán",
        "note": "Kiểm tra lại tỷ giá quy đổi tài sản, nợ phải trả và vốn chủ sở hữu khi công bố BCTC.",
    },
    {
        "group": "Doanh thu cho thuê lại đất KCN (TK 3387)",
        "tt200": "Cho phép ghi nhận 1 lần toàn bộ doanh thu cho thuê lại đất KCN nếu thỏa mãn 4 điều kiện (Điều 79 TT 200)",
        "tt99": "Hạch toán vào TK 3387 (Doanh thu chưa thực hiện) và phân bổ dần theo thời hạn thuê; theo dõi thuế TNDN hoãn lại TK 243",
        "note": "Tác động trực tiếp đến Công ty TNHH KCN Gilimex Bắc Ninh và số liệu hợp nhất Công ty mẹ (GIL) từ kỳ 01/01/2026.",
    },
]


def calc_cit(
    revenue_billion: float,
    taxable_income_million: float,
    has_disqualifying_related_party: bool = False,
) -> dict[str, Any]:
    """Tính thuế suất và số thuế TNDN tạm tính theo Luật 67/2025/QH15."""
    if has_disqualifying_related_party:
        rate = 20
        tier = "Áp dụng thuế suất phổ thông 20% (có quan hệ liên kết/công ty con không thuộc diện ưu đãi SME)"
    elif revenue_billion <= 3:
        rate = 15
        tier = "Nhóm doanh thu năm không quá 3 tỷ đồng"
    elif revenue_billion <= 50:
        rate = 17
        tier = "Nhóm doanh thu năm trên 3 tỷ đến 50 tỷ đồng"
    else:
        rate = 20
        tier = "Doanh nghiệp thông thường có doanh thu trên 50 tỷ đồng/năm"

    tax_million = taxable_income_million * rate / 100.0
    return {"rate": rate, "tier": tier, "tax_million": tax_million}


def check_vat_deduction(
    invoice_million: float,
    method: str,
    same_day_total_million: float = 0.0,
) -> dict[str, Any]:
    """Kiểm tra điều kiện khấu trừ GTGT đầu vào theo Điều 26 NĐ 181/2025/NĐ-CP."""
    effective_total = max(invoice_million, same_day_total_million)
    is_bundled = same_day_total_million >= 5.0 and invoice_million < 5.0

    if effective_total < 5.0:
        return {
            "eligible": True,
            "title": "Đủ điều kiện khấu trừ.",
            "detail": "Giá trị hóa đơn (và tổng mua trong ngày cùng NCC) dưới 5 triệu đồng (đã gồm GTGT) không bắt buộc chứng từ thanh toán không dùng tiền mặt.",
        }

    if method in ("Chuyển khoản ngân hàng", "Thẻ ngân hàng / Ví điện tử", "Bù trừ công nợ có biên bản đối chiếu"):
        prefix = " (gộp nhiều hóa đơn cùng ngày cùng NCC ≥ 5 triệu)" if is_bundled else ""
        return {
            "eligible": True,
            "title": "Đủ điều kiện khấu trừ.",
            "detail": f"Đáp ứng chứng từ thanh toán không dùng tiền mặt{prefix} theo Điều 26 Nghị định 181/2025/NĐ-CP.",
        }

    if method == "Nộp tiền mặt vào tài khoản bên bán":
        return {
            "eligible": False,
            "title": "Không đủ điều kiện khấu trừ.",
            "detail": "Chứng từ bên mua nộp tiền mặt trực tiếp vào tài khoản bên bán bị loại trừ tại Khoản 1 Điều 26 Nghị định 181/2025/NĐ-CP.",
        }

    reason_extra = (
        " Dù từng hóa đơn dưới 5 triệu nhưng tổng giá trị mua nhiều lần trong cùng một ngày của cùng một người bán từ 5 triệu đồng trở lên vẫn bắt buộc thanh toán không dùng tiền mặt."
        if is_bundled
        else " Từ 01/07/2025, hóa đơn từ 5 triệu đồng trở lên (đã gồm GTGT) bắt buộc thanh toán không dùng tiền mặt."
    )
    return {
        "eligible": False,
        "title": "Không đủ điều kiện khấu trừ.",
        "detail": reason_extra.strip(),
    }


def calc_fct(
    contract_value: float,
    price_type: str,
    industry_label: str,
) -> dict[str, Any]:
    """Tính thuế nhà thầu nước ngoài (TT 103/2014/TT-BTC) theo hợp đồng Net hoặc Gross."""
    rates = FCT_INDUSTRY_RATES[industry_label]
    vat_rate = rates["vat"]
    cit_rate = rates["cit"]

    if price_type == "Net (bên VN chịu cả GTGT & TNDN)":
        cit_revenue = contract_value / (1.0 - cit_rate)
        cit_tax = cit_revenue * cit_rate
        vat_revenue = cit_revenue / (1.0 - vat_rate) if vat_rate > 0 else cit_revenue
        vat_tax = vat_revenue * vat_rate
    else:
        vat_revenue = contract_value
        vat_tax = vat_revenue * vat_rate
        cit_revenue = contract_value - vat_tax
        cit_tax = cit_revenue * cit_rate

    return {
        "vat_rate": vat_rate * 100,
        "cit_rate": cit_rate * 100,
        "cit_revenue": cit_revenue,
        "cit_tax": cit_tax,
        "vat_revenue": vat_revenue,
        "vat_tax": vat_tax,
        "total_tax": cit_tax + vat_tax,
    }


def calc_late_payment_and_penalty(
    tax_due_million: float,
    days_late: int,
    has_tax_payable: bool = True,
) -> dict[str, Any]:
    """Tính tiền chậm nộp (0.03%/ngày) và dự báo khung phạt chậm nộp tờ khai (Điều 13 NĐ 125/2020)."""
    late_interest = tax_due_million * 0.0003 * max(0, days_late)

    if days_late <= 0:
        penalty_range = "Không bị xử phạt (nộp đúng hạn)."
    elif days_late <= 5:
        penalty_range = "Cảnh cáo (nếu có tình tiết giảm nhẹ) hoặc phạt 2 – 5 triệu đồng (tổ chức)."
    elif days_late <= 30:
        penalty_range = "Phạt tiền từ 2 – 5 triệu đồng đối với tổ chức (Khoản 2 Điều 13 NĐ 125/2020)."
    elif days_late <= 60:
        penalty_range = "Phạt tiền từ 5 – 8 triệu đồng đối với tổ chức (Khoản 3 Điều 13 NĐ 125/2020)."
    elif days_late <= 90:
        penalty_range = "Phạt tiền từ 8 – 15 triệu đồng đối với tổ chức (Khoản 4 Điều 13 NĐ 125/2020)."
    else:
        if has_tax_payable:
            penalty_range = "Phạt tiền từ 15 – 25 triệu đồng đối với tổ chức (nếu đã nộp đủ thuế trước khi công bố quyết định kiểm tra; nếu chưa nộp có thể bị xử phạt hành vi trốn thuế 1–3 lần)."
        else:
            penalty_range = "Phạt tiền từ 8 – 15 triệu đồng đối với tổ chức (chậm trên 90 ngày nhưng không phát sinh số thuế phải nộp)."

    return {
        "late_interest_million": late_interest,
        "penalty_range": penalty_range,
    }


def calc_pit_and_insurance(
    gross_million: float,
    dependents: int = 0,
    exempt_allowance_million: float = 0.0,
    insurance_base_million: float | None = None,
    personal_deduction_million: float = 11.0,
    dependent_deduction_million: float = 4.4,
    bhtn_cap_million: float = 99.2,
) -> dict[str, Any]:
    """Tính BHXH/BHYT/BHTN (NLĐ 10.5%, DN 21.5%) và thuế TNCN lũy tiến 7 bậc (triệu đồng)."""
    # Trần đóng BHXH/BHYT tham chiếu mặc định 46.8 triệu (20 x 2.34 triệu mức tham chiếu)
    bh_base_raw = gross_million if insurance_base_million is None else insurance_base_million
    bhxh_bhyt_base = min(max(0.0, bh_base_raw), 46.8)
    bhtn_base = min(max(0.0, bh_base_raw), max(0.0, bhtn_cap_million))

    emp_bhxh = bhxh_bhyt_base * 0.08
    emp_bhyt = bhxh_bhyt_base * 0.015
    emp_bhtn = bhtn_base * 0.01
    emp_insurance = emp_bhxh + emp_bhyt + emp_bhtn

    er_insurance = bhxh_bhyt_base * 0.205 + bhtn_base * 0.01  # 17.5% BHXH + 3% BHYT + 1% BHTN

    total_deduction = (
        personal_deduction_million
        + max(0, dependents) * dependent_deduction_million
        + emp_insurance
        + max(0.0, exempt_allowance_million)
    )
    taxable_income = max(0.0, gross_million - total_deduction)

    brackets = [
        (5.0, 0.05),
        (5.0, 0.10),
        (8.0, 0.15),
        (14.0, 0.20),
        (20.0, 0.25),
        (28.0, 0.30),
        (float("inf"), 0.35),
    ]
    remaining = taxable_income
    pit_tax = 0.0
    for width, rate in brackets:
        if remaining <= 0:
            break
        chunk = min(remaining, width)
        pit_tax += chunk * rate
        remaining -= chunk

    net_million = max(0.0, gross_million - emp_insurance - pit_tax)
    return {
        "emp_insurance": emp_insurance,
        "er_insurance": er_insurance,
        "taxable_income": taxable_income,
        "pit_tax": pit_tax,
        "net_million": net_million,
    }


def calc_ebitda_interest_cap(
    net_profit_before_tax_million: float,
    net_interest_expense_million: float,
    depreciation_million: float,
    only_commercial_bank_loan: bool = False,
) -> dict[str, Any]:
    """Kiểm tra trần chi phí lãi vay 30% EBITDA theo NĐ 132/2020 & điểm mới NĐ 20/2025/NĐ-CP."""
    ebitda = net_profit_before_tax_million + net_interest_expense_million + depreciation_million

    if only_commercial_bank_loan:
        return {
            "subject_to_cap": False,
            "ebitda": ebitda,
            "cap_30pct": max(0.0, ebitda * 0.30),
            "deductible": max(0.0, net_interest_expense_million),
            "non_deductible": 0.0,
            "note": (
                "Theo điểm d Khoản 2 Điều 5 NĐ 132 (sửa bởi NĐ 20/2025/NĐ-CP), doanh nghiệp chỉ vay ngân hàng thương mại "
                "(tổ chức tín dụng không tham gia điều hành, kiểm soát, góp vốn) KHÔNG còn bị coi là có quan hệ liên kết → "
                "được trừ toàn bộ chi phí lãi vay hợp lệ."
            ),
        }

    cap_30 = max(0.0, ebitda * 0.30)
    deductible = min(max(0.0, net_interest_expense_million), cap_30)
    non_deductible = max(0.0, net_interest_expense_million - cap_30)
    note = (
        "Chi phí lãi vay thuần nằm trong ngưỡng 30% EBITDA → được trừ toàn bộ trong kỳ."
        if non_deductible == 0
        else (
            f"Vượt trần 30% EBITDA là {non_deductible:,.1f} triệu đồng. Phần vượt không được trừ trong kỳ này "
            "nhưng được kết chuyển sang các kỳ tính thuế tiếp theo (tối đa 5 năm liên tục)."
        )
    )
    return {
        "subject_to_cap": True,
        "ebitda": ebitda,
        "cap_30pct": cap_30,
        "deductible": deductible,
        "non_deductible": non_deductible,
        "note": note,
    }


FIXED_VN_HOLIDAYS = {(1, 1), (4, 30), (5, 1), (9, 2)}


def adjust_deadline_working_day(nominal_date: date) -> tuple[date, str]:
    """Chuyển hạn nộp trùng thứ Bảy, Chủ nhật hoặc ngày lễ cố định sang ngày làm việc kế tiếp (Điều 86 TT 80/2021)."""
    cur = nominal_date
    while cur.weekday() >= 5 or (cur.month, cur.day) in FIXED_VN_HOLIDAYS:
        cur += timedelta(days=1)
    if cur == nominal_date:
        return cur, ""
    return cur, f"Hạn thực tế (dời do trùng cuối tuần/lễ): {cur.strftime('%d/%m/%Y')}"


def generate_tax_calendar(
    ref_date: date | None = None,
    revenue_tier: str = "3-50ty",
    business_type: str | None = None,
) -> list[dict[str, Any]]:
    """Sinh danh sách mốc nghĩa vụ thuế, BHXH & báo cáo KCN sắp tới trong 120 ngày kể từ ref_date."""
    today = ref_date or date.today()
    year = today.year
    is_monthly = revenue_tier == "tren-50ty"

    events: list[dict[str, Any]] = []
    for yr in (year - 1, year, year + 1):
        # Tạm nộp thuế TNDN quý (chậm nhất ngày 30 tháng đầu quý sau — Điều 55 Luật QLT)
        if is_monthly:
            quarterly_deadlines = [
                (date(yr, 1, 30), f"Tạm nộp thuế TNDN Quý IV/{yr - 1} (đảm bảo tổng 4 quý ≥ 80%)", "Thuế TNDN quý"),
                (date(yr, 3, 31), f"Nộp BCTC & Quyết toán thuế TNDN, TNCN năm {yr - 1}", "Quyết toán năm"),
                (date(yr, 4, 30), f"Tạm nộp thuế TNDN Quý I/{yr}", "Thuế TNDN quý"),
                (date(yr, 7, 30), f"Tạm nộp thuế TNDN Quý II/{yr}", "Thuế TNDN quý"),
                (date(yr, 10, 30), f"Tạm nộp thuế TNDN Quý III/{yr}", "Thuế TNDN quý"),
            ]
        else:
            quarterly_deadlines = [
                (date(yr, 1, 30), f"Tạm nộp thuế TNDN Quý IV/{yr - 1} (đảm bảo tổng 4 quý ≥ 80%)", "Thuế TNDN quý"),
                (date(yr, 1, 31), f"Nộp tờ khai GTGT & TNCN Quý IV/{yr - 1}", "Kê khai quý (≤ 50 tỷ)"),
                (date(yr, 3, 31), f"Nộp BCTC & Quyết toán thuế TNDN, TNCN năm {yr - 1}", "Quyết toán năm"),
                (date(yr, 4, 30), f"Tạm nộp TNDN Quý I/{yr} & Nộp tờ khai GTGT, TNCN Quý I/{yr}", "Thuế GTGT / TNDN / TNCN"),
                (date(yr, 7, 30), f"Tạm nộp thuế TNDN Quý II/{yr}", "Thuế TNDN quý"),
                (date(yr, 7, 31), f"Nộp tờ khai GTGT & TNCN Quý II/{yr}", "Kê khai quý (≤ 50 tỷ)"),
                (date(yr, 10, 30), f"Tạm nộp thuế TNDN Quý III/{yr}", "Thuế TNDN quý"),
                (date(yr, 10, 31), f"Nộp tờ khai GTGT & TNCN Quý III/{yr}", "Kê khai quý (≤ 50 tỷ)"),
            ]
        for d, title, cat in quarterly_deadlines:
            eff_d, shift_note = adjust_deadline_working_day(d)
            events.append({"date": d, "effective_date": eff_d, "deadline_note": shift_note, "title": title, "category": cat})

        # Mốc đặc thù Chủ đầu tư Hạ tầng KCN (VD: Công ty TNHH KCN Gilimex Bắc Ninh)
        if business_type == "kcn-ha-tang":
            kcn_deadlines = [
                (date(yr, 1, 10), f"Báo cáo thực hiện dự án đầu tư KCN Quý IV/{yr - 1} (Mẫu A.I.11g)", "Đầu tư & Dự án KCN"),
                (date(yr, 1, 15), f"Báo cáo công tác Bảo vệ Môi trường KCN năm {yr - 1} (Mẫu 05A)", "Hạ tầng KCN & Môi trường"),
                (date(yr, 2, 10), f"Báo cáo Giám sát, đánh giá đầu tư năm {yr - 1} (Mẫu 01/GSĐGĐT)", "Đầu tư & Dự án KCN"),
                (date(yr, 4, 10), f"Báo cáo thực hiện dự án đầu tư KCN Quý I/{yr} (Mẫu A.I.11g)", "Đầu tư & Dự án KCN"),
                (date(yr, 5, 31), f"Nộp tiền thuê đất KCN Kỳ 1/{yr} (50% theo thông báo thuế)", "Thuế đất đai KCN"),
                (date(yr, 6, 20), f"Báo cáo tiến độ hạ tầng & tỷ lệ lấp đầy KCN 6 tháng/{yr}", "Hạ tầng KCN & Môi trường"),
                (date(yr, 7, 10), f"Báo cáo thực hiện dự án Quý II/{yr} & GSĐGĐT 6 tháng/{yr}", "Đầu tư & Dự án KCN"),
                (date(yr, 8, 15), f"BCTC bán niên soát xét 6 tháng/{yr} (hợp nhất Công ty mẹ GIL)", "Quyết toán & Hợp nhất"),
                (date(yr, 10, 10), f"Báo cáo thực hiện dự án đầu tư KCN Quý III/{yr} (Mẫu A.I.11g)", "Đầu tư & Dự án KCN"),
                (date(yr, 10, 31), f"Nộp tiền thuê đất Kỳ 2/{yr} & Thuế SD đất phi nông nghiệp năm {yr}", "Thuế đất đai KCN"),
                (date(yr, 12, 20), f"Báo cáo tiến độ hạ tầng & quỹ đất cho thuê lại KCN cả năm {yr}", "Hạ tầng KCN & Môi trường"),
            ]
            for d, title, cat in kcn_deadlines:
                eff_d, shift_note = adjust_deadline_working_day(d)
                events.append({"date": d, "effective_date": eff_d, "deadline_note": shift_note, "title": title, "category": cat})

        # Mốc hàng tháng: BHXH (cuối tháng) & nếu DN > 50 tỷ thì khai GTGT/TNCN ngày 20 hàng tháng
        for m in range(1, 13):
            if is_monthly:
                prev_m = 12 if m == 1 else m - 1
                prev_y = yr - 1 if m == 1 else yr
                d20 = date(yr, m, 20)
                eff_20, note_20 = adjust_deadline_working_day(d20)
                events.append(
                    {
                        "date": d20,
                        "effective_date": eff_20,
                        "deadline_note": note_20,
                        "title": f"Nộp tờ khai GTGT & TNCN tháng {prev_m:02d}/{prev_y}",
                        "category": "Kê khai tháng (> 50 tỷ)",
                    }
                )
            # Ngày cuối tháng cho BHXH
            next_month = date(yr + 1, 1, 1) if m == 12 else date(yr, m + 1, 1)
            month_end = next_month - timedelta(days=1)
            eff_me, note_me = adjust_deadline_working_day(month_end)
            events.append(
                {
                    "date": month_end,
                    "effective_date": eff_me,
                    "deadline_note": note_me,
                    "title": f"Hạn đóng BHXH, BHYT, BHTN tháng {m:02d}/{yr}",
                    "category": "Lao động & BHXH",
                }
            )

    horizon = today + timedelta(days=120)
    upcoming = [e for e in events if today <= e["effective_date"] <= horizon]
    upcoming.sort(key=lambda x: (x["effective_date"], x["date"]))
    for e in upcoming:
        e["days_left"] = (e["effective_date"] - today).days
    return upcoming


def build_tax_calendar_ics(events: list[dict[str, Any]], company_name: str = "Kế toán Gil") -> bytes:
    """Xuất danh sách lịch thuế sang định dạng chuẩn iCalendar (.ics)."""
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//KeToanGil//TaxCalendar//VN",
        "CALSCALE:GREGORIAN",
    ]
    for idx, ev in enumerate(events, start=1):
        d: date = ev.get("effective_date") or ev["date"]
        d_str = d.strftime("%Y%m%d")
        d_end = (d + timedelta(days=1)).strftime("%Y%m%d")
        summary = f"[Kế toán Gil] {ev['title']}"
        desc = f"Đơn vị: {company_name} | Nhóm: {ev['category']}"
        if ev.get("deadline_note"):
            desc += f" | {ev['deadline_note']}"
        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:ketoangil-{d_str}-{idx}@local",
                f"DTSTART;VALUE=DATE:{d_str}",
                f"DTEND;VALUE=DATE:{d_end}",
                f"SUMMARY:{summary}",
                f"DESCRIPTION:{desc}",
                "END:VEVENT",
            ]
        )
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines).encode("utf-8")


def _month_end(year: int, month: int) -> date:
    next_m = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return next_m - timedelta(days=1)


def generate_annual_company_reports(
    year: int,
    profile: dict[str, Any],
) -> list[dict[str, Any]]:
    """Sinh trọn bộ lịch báo cáo 12 tháng của 1 công ty / hộ kinh doanh theo quy định hiện hành."""
    regime = profile.get("regime", "tt99")
    rev_tier = profile.get("revenueTier", "3-50ty")
    is_monthly = rev_tier == "tren-50ty"
    reports: list[dict[str, Any]] = []

    def add_rep(
        slug: str,
        deadline: date,
        name: str,
        form_code: str,
        authority: str,
        law: str,
        category: str,
        department: str,
        note: str = "",
    ) -> None:
        eff_d, shift_note = adjust_deadline_working_day(deadline)
        full_note = f"{shift_note}. {note}".strip(". ") if shift_note else note
        reports.append(
            {
                "id": f"rep-{year}-{deadline.month:02d}-{slug}",
                "month": deadline.month,
                "deadline": deadline,
                "effective_deadline": eff_d,
                "deadline_note": shift_note,
                "name": name,
                "form_code": form_code,
                "authority": authority,
                "law": law,
                "category": category,
                "department": department,
                "note": full_note,
            }
        )

    if regime == "hkd":
        # Lịch báo cáo dành riêng cho Hộ kinh doanh nộp thuế kê khai
        quarter_deadlines = [
            (1, f"Quý IV/{year - 1}", date(year, 1, 31)),
            (4, f"Quý I/{year}", date(year, 4, 30)),
            (7, f"Quý II/{year}", date(year, 7, 31)),
            (10, f"Quý III/{year}", date(year, 10, 31)),
        ]
        for idx, (_, q_lbl, d_due) in enumerate(quarter_deadlines, start=1):
            add_rep(
                f"hkd-q{idx}",
                d_due,
                f"Tờ khai thuế Hộ kinh doanh {q_lbl} kèm Phụ lục bảng kê hoạt động",
                "01/CNKD & 01-2/BK-HĐKD",
                "Cơ quan Thuế quản lý trực tiếp",
                "TT 40/2021 & Luật QLT",
                "Thuế HKD",
                "Chủ hộ KD / Kế toán HKD",
                "Đối chiếu doanh thu bán qua sàn đã bị khấu trừ nộp thay theo NĐ 117/2025 để tránh nộp trùng.",
            )

        for m in range(1, 13):
            add_rep(
                f"hkd-tmdt-m{m:02d}",
                _month_end(year, m),
                f"Đối chiếu chứng từ khấu trừ thuế sàn TMĐT & cập nhật bộ 7 sổ S1–S7 tháng {m:02d}/{year}",
                "S1-HKD đến S7-HKD",
                "Lưu tại Hộ kinh doanh",
                "TT 88/2021 & NĐ 117/2025",
                "Sổ sách & TMĐT",
                "Kế toán HKD / Vận hành sàn",
                "Lưu trữ chứng từ khấu trừ từ Shopee/TikTok/Lazada; kiểm tra ngưỡng doanh thu ≥ 1 tỷ/năm dùng HĐĐT máy tính tiền (TT 32/2025).",
            )
            add_rep(
                f"hkd-bhxh-m{m:02d}",
                _month_end(year, m),
                f"Đóng BHXH bắt buộc cho Chủ hộ kinh doanh có ĐKKD tháng {m:02d}/{year}",
                "Hồ sơ thu BHXH",
                "Cơ quan BHXH quận/huyện",
                "Luật BHXH 41/2024/QH15",
                "Lao động & BHXH",
                "Chủ hộ kinh doanh",
                "Áp dụng bắt buộc từ 01/07/2025 đối với chủ hộ kinh doanh có đăng ký kinh doanh.",
            )
    else:
        bctc_law = "Thông tư 99/2025/TT-BTC" if regime == "tt99" else "Thông tư 133/2016/TT-BTC"
        bctc_forms = "B01-DN, B02-DN, B03-DN, B09-DN" if regime == "tt99" else "B01a/b-DNN, B02-DNN, B09-DNN"

        # 1. Các báo cáo định kỳ đầu năm (Tháng 01)
        add_rep(
            "atvsld",
            date(year, 1, 10),
            f"Báo cáo công tác An toàn, vệ sinh lao động (ATVSLĐ) năm {year - 1}",
            "Phụ lục II (TT 07/2016)",
            "Sở Nội vụ / Sở Y tế (tỉnh/TP)",
            "Thông tư 07/2016/TT-BLĐTBXH",
            "Lao động & BHXH",
            "HCNS / An toàn lao động (HSE)",
            "Bắt buộc với doanh nghiệp có sử dụng người lao động.",
        )
        add_rep(
            "bhtn",
            date(year, 1, 15),
            f"Báo cáo tình hình tham gia Bảo hiểm thất nghiệp năm {year - 1}",
            "Mẫu số 33 (TT 28/2015)",
            "Sở Nội vụ địa phương",
            "Thông tư 28/2015/TT-BLĐTBXH",
            "Lao động & BHXH",
            "Hành chính – Nhân sự (HCNS)",
            "Nộp định kỳ hàng năm trước ngày 15/01.",
        )
        add_rep(
            "mon-bai-note",
            date(year, 1, 30),
            f"Rà soát nghĩa vụ Lệ phí môn bài năm {year} (đối chiếu lộ trình miễn/bãi bỏ)",
            "01/LPMB (nếu phát sinh)",
            "Cơ quan Thuế quản lý",
            "NQ 198/2025/QH15 & NĐ 139/2016",
            "Thuế định kỳ",
            "Kế toán thuế",
            "Từ 01/01/2026 chấm dứt thu, nộp lệ phí môn bài theo Nghị quyết 198/2025/QH15; chỉ cần rà soát nếu còn nợ kỳ trước 2026.",
        )

        # 2. Tạm nộp thuế TNDN 4 quý
        cit_quarters = [
            ("q4-prev", date(year, 1, 30), f"Tạm nộp thuế TNDN Quý IV/{year - 1} (đảm bảo tổng 4 quý ≥ 80% quyết toán năm {year - 1})"),
            ("q1", date(year, 4, 30), f"Tạm nộp thuế TNDN Quý I/{year}"),
            ("q2", date(year, 7, 30), f"Tạm nộp thuế TNDN Quý II/{year}"),
            ("q3", date(year, 10, 30), f"Tạm nộp thuế TNDN Quý III/{year}"),
        ]
        for slug, d_due, title in cit_quarters:
            add_rep(
                f"cit-{slug}",
                d_due,
                title,
                "Giấy nộp tiền NSNN",
                "Kho bạc / Cổng Thuế điện tử",
                "NĐ 91/2022 & Luật 67/2025",
                "Thuế TNDN",
                "Kế toán thuế / Kế toán trưởng",
                "Không phải nộp tờ khai quý nhưng phải tự tính và nộp tiền đúng hạn để tránh tiền chậm nộp.",
            )

        # 3. Tờ khai GTGT & TNCN theo tháng (> 50 tỷ) hoặc theo quý (<= 50 tỷ)
        if is_monthly:
            for m in range(1, 13):
                prev_m = 12 if m == 1 else m - 1
                prev_y = year - 1 if m == 1 else year
                add_rep(
                    f"vat-pit-m{m:02d}",
                    date(year, m, 20),
                    f"Tờ khai thuế GTGT & TNCN khấu trừ tháng {prev_m:02d}/{prev_y}",
                    "01/GTGT & 05/KK-TNCN",
                    "Cơ quan Thuế (HTKK / eTax)",
                    "Luật QLT 38/2019 & TT 80/2021",
                    "Thuế GTGT / TNCN",
                    "Kế toán thuế",
                    "Áp dụng khai theo tháng đối với doanh nghiệp có tổng doanh thu năm trước > 50 tỷ đồng.",
                )
        else:
            q_tax = [
                ("q4-prev", date(year, 1, 31), f"Tờ khai thuế GTGT & TNCN khấu trừ Quý IV/{year - 1}"),
                ("q1", date(year, 4, 30), f"Tờ khai thuế GTGT & TNCN khấu trừ Quý I/{year}"),
                ("q2", date(year, 7, 31), f"Tờ khai thuế GTGT & TNCN khấu trừ Quý II/{year}"),
                ("q3", date(year, 10, 31), f"Tờ khai thuế GTGT & TNCN khấu trừ Quý III/{year}"),
            ]
            for slug, d_due, title in q_tax:
                add_rep(
                    f"vat-pit-{slug}",
                    d_due,
                    title,
                    "01/GTGT & 05/KK-TNCN",
                    "Cơ quan Thuế (HTKK / eTax)",
                    "Luật QLT 38/2019 & TT 80/2021",
                    "Thuế GTGT / TNCN",
                    "Kế toán thuế",
                    "Khai theo quý (doanh thu ≤ 50 tỷ/năm). Tờ khai TNCN chỉ nộp nếu phát sinh khấu trừ thuế TNCN trong quý.",
                )

        # 4. Bộ Báo cáo Quyết toán năm (Tháng 03 — chậm nhất 31/03)
        add_rep(
            "bctc",
            date(year, 3, 31),
            f"Báo cáo tài chính năm {year - 1} (kèm Báo cáo kiểm toán nếu thuộc diện bắt buộc)",
            bctc_forms,
            "Cơ quan Thuế, Thống kê & Sở Tài chính/ĐKKD",
            bctc_law,
            "Quyết toán năm",
            "Kế toán tổng hợp / Kế toán trưởng",
            "DN FDI, công ty đại chúng, tổ chức tín dụng bắt buộc đính kèm Báo cáo kiểm toán độc lập.",
        )
        add_rep(
            "qt-tndn",
            date(year, 3, 31),
            f"Tờ khai Quyết toán thuế TNDN năm {year - 1} & Phụ lục Giao dịch liên kết (nếu có)",
            "03/TNDN & Phụ lục GDLK",
            "Cơ quan Thuế (eTax)",
            "TT 80/2021, Luật 67/2025 & NĐ 20/2025",
            "Quyết toán năm",
            "Kế toán thuế / Kế toán trưởng",
            "Lưu ý NĐ 20/2025 loại trừ vay ngân hàng thương mại thông thường khỏi quan hệ liên kết.",
        )
        add_rep(
            "qt-tncn",
            date(year, 3, 31),
            f"Tờ khai Quyết toán thuế TNCN năm {year - 1} (tổ chức chi trả thu nhập)",
            "05/QTT-TNCN",
            "Cơ quan Thuế (eTax)",
            "TT 80/2021 & TT 86/2024",
            "Quyết toán năm",
            "Kế toán tiền lương & Kế toán thuế",
            "Đảm bảo 100% nhân viên và người phụ thuộc đã đồng bộ CCCD 12 số theo TT 86/2024/TT-BTC.",
        )

        # 5. Báo cáo Thống kê & Báo cáo Lao động 6 tháng / cả năm
        add_rep(
            "thong-ke",
            date(year, 4, 30),
            f"Phiếu điều tra / Báo cáo Thống kê doanh nghiệp năm {year - 1}",
            "Phiếu ĐTDN (Cổng Thống kê)",
            "Cục Thống kê tỉnh/TP",
            "Luật Thống kê & Phương án ĐTDN",
            "Thống kê",
            "Kế toán tổng hợp",
            "Kiểm tra thông báo/lịch thu thập cụ thể của Cục Thống kê địa phương (thường tháng 4–5).",
        )
        add_rep(
            "ld-6thang",
            date(year, 6, 5),
            f"Báo cáo tình hình sử dụng lao động 6 tháng đầu năm {year}",
            "Mẫu 01/PLI (NĐ 145/2020)",
            "Sở Nội vụ / Cổng DVC Quốc gia",
            "Nghị định 145/2020/NĐ-CP",
            "Lao động & BHXH",
            "Hành chính – Nhân sự (HCNS)",
            "Nộp trực tuyến qua Cổng Dịch vụ công Quốc gia trước ngày 05/06 hàng năm.",
        )
        add_rep(
            "ld-canam",
            date(year, 12, 5),
            f"Báo cáo tình hình sử dụng lao động cả năm {year}",
            "Mẫu 01/PLI (NĐ 145/2020)",
            "Sở Nội vụ / Cổng DVC Quốc gia",
            "Nghị định 145/2020/NĐ-CP",
            "Lao động & BHXH",
            "Hành chính – Nhân sự (HCNS)",
            "Nộp trực tuyến qua Cổng Dịch vụ công Quốc gia trước ngày 05/12 hàng năm.",
        )
        add_rep(
            "khoa-so-nam",
            date(year, 12, 25),
            f"Rà soát khóa sổ năm {year}: công nợ, kiểm kê kho, hóa đơn ≥ 5 triệu & chuẩn hóa TT 99/2025",
            "Biên bản kiểm kê & đối chiếu",
            "Nội bộ doanh nghiệp",
            "TT 99/2025 & NĐ 181/2025",
            "Kiểm soát nội bộ",
            "Kế toán trưởng & Kho / Mua hàng",
            "Rà soát chứng từ không dùng tiền mặt, trích trước chi phí hợp lý và đối chiếu tổng tạm nộp TNDN.",
        )

        # 6. BHXH & Kinh phí công đoàn hàng tháng
        for m in range(1, 13):
            add_rep(
                f"bhxh-m{m:02d}",
                _month_end(year, m),
                f"Đóng BHXH, BHYT, BHTN & Kinh phí Công đoàn (2%) tháng {m:02d}/{year}",
                "Bảng kê nộp BHXH & KPCĐ",
                "Cơ quan BHXH & Liên đoàn LĐ",
                "Luật BHXH 41/2024/QH15",
                "Lao động & BHXH",
                "HCNS & Kế toán tiền lương",
                "Luật BHXH 41/2024 mở rộng đối tượng đóng bắt buộc (Giám đốc không hưởng lương, part-time) và nới hạn đóng thêm 1 tháng.",
            )

        # 7. Báo cáo đặc thù bắt buộc cho Chủ đầu tư Hạ tầng KCN (VD: KCN Gilimex Bắc Ninh)
        if profile.get("businessType") == "kcn-ha-tang":
            add_rep(
                "kcn-bvmt",
                date(year, 1, 15),
                f"Báo cáo công tác Bảo vệ Môi trường KCN năm {year - 1} (Trạm XLNT & quan trắc tự động)",
                "Mẫu 05A (TT 02/2022/TT-BTNMT)",
                "Sở NN&MT & Ban Quản lý các KCN tỉnh Bắc Ninh",
                "Luật BVMT 72/2020 & NĐ 08/2022 (sửa bởi NĐ 05/2025)",
                "Hạ tầng KCN & Môi trường",
                "Ban Quản lý Hạ tầng / Môi trường KCN",
                "Bắt buộc nộp hàng năm trước ngày 15/01; khớp số liệu phí xử lý nước thải tập trung với Phòng Kế toán.",
            )
            add_rep(
                "kcn-gsdgdt-nam",
                date(year, 2, 10),
                f"Báo cáo Giám sát, đánh giá đầu tư cả năm {year - 1} (Dự án hạ tầng KCN)",
                "Mẫu 01/GSĐGĐT (NĐ 29/2021)",
                "Ban Quản lý các KCN tỉnh Bắc Ninh",
                "Luật Đầu tư 61/2020 & NĐ 29/2021/NĐ-CP",
                "Đầu tư & Dự án KCN",
                "Phòng Đầu tư / Kế toán dự án",
                "Khớp số liệu vốn giải ngân lũy kế với TK 2412 (XDCB dở dang) trên BCTC năm.",
            )
            add_rep(
                "kcn-gsdgdt-6t",
                date(year, 7, 10),
                f"Báo cáo Giám sát, đánh giá đầu tư 6 tháng đầu năm {year} (Dự án hạ tầng KCN)",
                "Mẫu 01/GSĐGĐT (NĐ 29/2021)",
                "Ban Quản lý các KCN tỉnh Bắc Ninh",
                "Luật Đầu tư 61/2020 & NĐ 29/2021/NĐ-CP",
                "Đầu tư & Dự án KCN",
                "Phòng Đầu tư / Kế toán dự án",
                "Đối chiếu tiến độ hạ tầng kỹ thuật và vốn thực hiện 6 tháng với tiến độ trên Giấy chứng nhận ĐKĐT.",
            )
            for slug_q, d_q, q_lbl in [
                ("q4-prev", date(year, 1, 10), f"Quý IV/{year - 1}"),
                ("q1", date(year, 4, 10), f"Quý I/{year}"),
                ("q2", date(year, 7, 10), f"Quý II/{year}"),
                ("q3", date(year, 10, 10), f"Quý III/{year}"),
            ]:
                add_rep(
                    f"kcn-dautu-{slug_q}",
                    d_q,
                    f"Báo cáo tình hình thực hiện dự án đầu tư KCN {q_lbl} (Cổng thông tin quốc gia về đầu tư)",
                    "Mẫu A.I.11g (TT 03/2021/TT-BKHĐT)",
                    "Ban Quản lý các KCN tỉnh Bắc Ninh",
                    "Luật Đầu tư 61/2020 & TT 03/2021",
                    "Đầu tư & Dự án KCN",
                    "Phòng Đầu tư / Kế hoạch & Kế toán dự án",
                    "Nộp trực tuyến trước ngày 10 của tháng đầu quý sau.",
                )
            add_rep(
                "kcn-thuedat-k1",
                date(year, 5, 31),
                f"Nộp tiền thuê đất trả hàng năm Kỳ 1/{year} (50% số phải nộp theo thông báo thuế)",
                "Thông báo nộp tiền thuê đất",
                "Cơ quan Thuế tỉnh Bắc Ninh",
                "Luật Đất đai 31/2024 & NĐ 103/2024/NĐ-CP",
                "Thuế đất đai KCN",
                "Kế toán thuế & Tài chính",
                "Đối chiếu số tiền bồi thường GPMB được khấu trừ & hồ sơ miễn tiền thuê đất thời gian XDCB cơ bản.",
            )
            add_rep(
                "kcn-thuedat-k2",
                date(year, 10, 31),
                f"Nộp tiền thuê đất Kỳ 2/{year} (50% còn lại) & Thuế Sử dụng đất phi nông nghiệp năm {year}",
                "02/TK-SDDPNN & Giấy nộp tiền",
                "Cơ quan Thuế tỉnh Bắc Ninh",
                "NĐ 103/2024 & Luật 48/2010/QH12",
                "Thuế đất đai KCN",
                "Kế toán thuế & Tài chính",
                "Tách rõ diện tích đất SXKD chịu thuế suất 0,03% và phần diện tích hạ tầng công cộng miễn thuế.",
            )
            add_rep(
                "kcn-ha-tang-6t",
                date(year, 6, 20),
                f"Báo cáo tiến độ hạ tầng, quỹ đất cho thuê lại & tỷ lệ lấp đầy KCN 6 tháng đầu năm {year}",
                "Biểu mẫu Ban QLKCN Bắc Ninh",
                "Ban Quản lý các KCN tỉnh Bắc Ninh",
                "Nghị định 35/2022/NĐ-CP",
                "Hạ tầng KCN & Môi trường",
                "Phòng Kinh doanh KCN & Ban QLDA",
                "Đồng bộ số liệu diện tích đất đã cho thuê lại giữa Phòng Kinh doanh, Ban QLDA và Phòng Kế toán.",
            )
            add_rep(
                "kcn-ha-tang-nam",
                date(year, 12, 20),
                f"Báo cáo tiến độ hạ tầng, quỹ đất cho thuê lại & tỷ lệ lấp đầy KCN cả năm {year}",
                "Biểu mẫu Ban QLKCN Bắc Ninh",
                "Ban Quản lý các KCN tỉnh Bắc Ninh",
                "Nghị định 35/2022/NĐ-CP",
                "Hạ tầng KCN & Môi trường",
                "Phòng Kinh doanh KCN & Ban QLDA",
                "Khớp diện tích bàn giao khách thuê thứ cấp với doanh thu nhận trước TK 3387 trên sổ sách.",
            )
            add_rep(
                "kcn-bctc-bannien",
                date(year, 8, 15),
                f"Báo cáo tài chính bán niên soát xét 6 tháng/{year} (phục vụ hợp nhất Công ty mẹ niêm yết GIL)",
                "BCTC bán niên (TT 99/2025)",
                "Công ty mẹ (GIL) & Kiểm toán độc lập",
                "TT 99/2025/TT-BTC & TT 96/2020/TT-BTC",
                "Quyết toán & Hợp nhất",
                "Kế toán trưởng / Kế toán tổng hợp",
                "Kiểm tra đối chiếu giao dịch nội bộ tập đoàn, phân bổ TK 3387 và thuế TNDN hoãn lại TK 243.",
            )

    reports.sort(key=lambda r: (r["deadline"], r["name"]))
    return reports


def build_annual_reports_ics(reports: list[dict[str, Any]], company_name: str = "Kế toán Gil") -> bytes:
    """Xuất toàn bộ lịch báo cáo cả năm sang file .ics (dùng hạn làm việc thực tế)."""
    events = [
        {
            "date": r["deadline"],
            "effective_date": r.get("effective_deadline") or r["deadline"],
            "deadline_note": r.get("deadline_note", ""),
            "title": f"{r['name']} ({r['form_code']})",
            "category": f"{r['category']} · Phụ trách: {r.get('department', '')} · Nơi nộp: {r['authority']}",
        }
        for r in reports
    ]
    return build_tax_calendar_ics(events, company_name=company_name)


def calc_non_agri_land_tax(
    total_area_ha: float,
    exempt_public_ratio_pct: float,
    land_price_vnd_per_m2: float,
    exemption_pct: float = 0.0,
) -> dict[str, Any]:
    """Tính Thuế Sử dụng đất phi nông nghiệp cho đất SXKD KCN (Luật 48/2010/QH12 & TT 153/2011/TT-BTC).

    Thuế suất đất SXKD phi nông nghiệp = 0,03%.
    """
    total_m2 = max(0.0, total_area_ha) * 10_000.0
    exempt_ratio = min(max(0.0, exempt_public_ratio_pct), 100.0) / 100.0
    taxable_m2 = total_m2 * (1.0 - exempt_ratio)
    gross_tax_vnd = taxable_m2 * max(0.0, land_price_vnd_per_m2) * 0.0003
    net_tax_vnd = gross_tax_vnd * (1.0 - min(max(0.0, exemption_pct), 100.0) / 100.0)

    return {
        "total_m2": total_m2,
        "taxable_m2": taxable_m2,
        "gross_tax_million": gross_tax_vnd / 1_000_000.0,
        "net_tax_million": net_tax_vnd / 1_000_000.0,
    }


def calc_ip_land_rent_and_gpmb(
    leased_area_ha: float,
    annual_unit_rent_vnd_per_m2: float,
    gpmb_deductible_billion: float = 0.0,
    in_construction_exemption: bool = False,
) -> dict[str, Any]:
    """Tính tiền thuê đất KCN trả hàng năm, khấu trừ bồi thường GPMB và phân kỳ 31/05 – 31/10 (NĐ 103/2024)."""
    leased_m2 = max(0.0, leased_area_ha) * 10_000.0
    annual_rent_billion = (leased_m2 * max(0.0, annual_unit_rent_vnd_per_m2)) / 1_000_000_000.0

    if in_construction_exemption:
        payable_this_year = 0.0
        gpmb_years = (gpmb_deductible_billion / annual_rent_billion) if annual_rent_billion > 0 else 0.0
        note = (
            "Đang trong thời gian miễn tiền thuê đất XDCB cơ bản (tối đa 3 năm theo NĐ 103/2024/NĐ-CP) → "
            "số tiền thuê đất phải nộp năm nay = 0 đồng. Tiền bồi thường GPMB được bảo lưu khấu trừ sau khi hết thời gian miễn."
        )
    else:
        gpmb_used = min(max(0.0, gpmb_deductible_billion), annual_rent_billion)
        payable_this_year = max(0.0, annual_rent_billion - gpmb_used)
        gpmb_years = (gpmb_deductible_billion / annual_rent_billion) if annual_rent_billion > 0 else 0.0
        if payable_this_year == 0 and annual_rent_billion > 0:
            note = (
                f"Tiền bồi thường GPMB ứng trước đủ khấu trừ toàn bộ tiền thuê đất năm nay (ước tính quy đổi khoảng {gpmb_years:,.1f} năm tiền thuê đất)."
            )
        else:
            note = (
                f"Nộp 2 kỳ theo quy định: Kỳ 1 chậm nhất 31/05 ({payable_this_year / 2:,.2f} tỷ đồng) "
                f"và Kỳ 2 chậm nhất 31/10 ({payable_this_year / 2:,.2f} tỷ đồng)."
            )

    return {
        "leased_m2": leased_m2,
        "annual_rent_billion": annual_rent_billion,
        "payable_this_year_billion": payable_this_year,
        "installment_50pct_billion": payable_this_year / 2.0,
        "gpmb_equivalent_years": gpmb_years,
        "note": note,
    }
