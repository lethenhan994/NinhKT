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
) -> dict[str, Any]:
    """Tính BHXH/BHYT/BHTN (NLĐ 10.5%, DN 21.5%) và thuế TNCN lũy tiến 7 bậc (triệu đồng)."""
    # Trần đóng BHXH/BHYT tham chiếu mặc định 46.8 triệu (20 x 2.34 triệu mức tham chiếu)
    bh_base_raw = gross_million if insurance_base_million is None else insurance_base_million
    bhxh_bhyt_base = min(max(0.0, bh_base_raw), 46.8)
    bhtn_base = min(max(0.0, bh_base_raw), 99.2)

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


def generate_tax_calendar(ref_date: date | None = None, revenue_tier: str = "3-50ty") -> list[dict[str, Any]]:
    """Sinh danh sách mốc nghĩa vụ thuế & BHXH sắp tới trong 120 ngày kể từ ref_date."""
    today = ref_date or date.today()
    year = today.year
    is_monthly = revenue_tier == "tren-50ty"

    events: list[dict[str, Any]] = []
    for yr in (year, year + 1):
        # Mốc quý: GTGT/TNCN quý & Tạm nộp TNDN quý
        quarterly_deadlines = [
            (date(yr, 1, 30), f"Tạm nộp TNDN Quý IV/{yr - 1} & Khai thuế Quý IV/{yr - 1}", "Thuế GTGT / TNDN / TNCN"),
            (date(yr, 3, 31), f"Nộp BCTC & Quyết toán thuế TNDN, TNCN năm {yr - 1}", "Quyết toán năm"),
            (date(yr, 4, 30), f"Tạm nộp TNDN Quý I/{yr} & Khai thuế Quý I/{yr}", "Thuế GTGT / TNDN / TNCN"),
            (date(yr, 7, 30), f"Tạm nộp TNDN Quý II/{yr} & Khai thuế Quý II/{yr}", "Thuế GTGT / TNDN / TNCN"),
            (date(yr, 10, 30), f"Tạm nộp TNDN Quý III/{yr} & Khai thuế Quý III/{yr}", "Thuế GTGT / TNDN / TNCN"),
        ]
        for d, title, cat in quarterly_deadlines:
            events.append({"date": d, "title": title, "category": cat})

        # Mốc hàng tháng: BHXH (cuối tháng) & nếu DN > 50 tỷ thì khai GTGT/TNCN ngày 20 hàng tháng
        for m in range(1, 13):
            if is_monthly:
                prev_m = 12 if m == 1 else m - 1
                prev_y = yr - 1 if m == 1 else yr
                events.append(
                    {
                        "date": date(yr, m, 20),
                        "title": f"Nộp tờ khai GTGT & TNCN tháng {prev_m:02d}/{prev_y}",
                        "category": "Kê khai tháng (> 50 tỷ)",
                    }
                )
            # Ngày cuối tháng cho BHXH
            next_month = date(yr + 1, 1, 1) if m == 12 else date(yr, m + 1, 1)
            month_end = next_month - timedelta(days=1)
            events.append(
                {
                    "date": month_end,
                    "title": f"Hạn đóng BHXH, BHYT, BHTN tháng {m:02d}/{yr}",
                    "category": "Lao động & BHXH",
                }
            )

    horizon = today + timedelta(days=120)
    upcoming = [e for e in events if today <= e["date"] <= horizon]
    upcoming.sort(key=lambda x: x["date"])
    for e in upcoming:
        e["days_left"] = (e["date"] - today).days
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
        d: date = ev["date"]
        d_str = d.strftime("%Y%m%d")
        d_end = (d + timedelta(days=1)).strftime("%Y%m%d")
        summary = f"[Kế toán Gil] {ev['title']}"
        desc = f"Đơn vị: {company_name} | Nhóm: {ev['category']}"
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
