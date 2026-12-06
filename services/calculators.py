from typing import Any

FCT_INDUSTRY_RATES: dict[str, dict[str, Any]] = {
    "Dịch vụ thông thường (quảng cáo, tư vấn, SaaS...)": {"vat": 0.05, "cit": 0.05},
    "Bản quyền phần mềm / Sở hữu trí tuệ": {"vat": 0.00, "cit": 0.10},
    "Thương mại (cung cấp hàng hóa kèm dịch vụ tại VN)": {"vat": 0.01, "cit": 0.01},
    "Cho thuê máy móc, thiết bị": {"vat": 0.05, "cit": 0.05},
    "Lãi tiền vay nước ngoài": {"vat": 0.00, "cit": 0.05},
}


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
        # Gross: giá hợp đồng đã bao gồm cả thuế GTGT và TNDN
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
