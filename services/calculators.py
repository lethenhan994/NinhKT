from datetime import date
from typing import Any

from services.data_loader import format_vnd, strip_accents, tokenize_query

VAT_NON_CASH_THRESHOLD_VND: float = 5_000_000.0
CIT_TIER_15_MAX_VND: float = 3_000_000_000.0
CIT_TIER_17_MAX_VND: float = 50_000_000_000.0
LATE_PAYMENT_DAILY_RATE: float = 0.0003  # 0.03%/ngày (Điều 59 Luật QLT 38/2019/QH14)

PIT_BRACKETS_VND: list[tuple[int, str, float, float]] = [
    (1, "Đến 5.000.000 đ", 5_000_000.0, 0.05),
    (2, "Trên 5.000.000 đến 10.000.000 đ", 5_000_000.0, 0.10),
    (3, "Trên 10.000.000 đến 18.000.000 đ", 8_000_000.0, 0.15),
    (4, "Trên 18.000.000 đến 32.000.000 đ", 14_000_000.0, 0.20),
    (5, "Trên 32.000.000 đến 52.000.000 đ", 20_000_000.0, 0.25),
    (6, "Trên 52.000.000 đến 80.000.000 đ", 28_000_000.0, 0.30),
    (7, "Trên 80.000.000 đ", float("inf"), 0.35),
]

PAYMENT_METHODS: list[str] = [
    "Chuyển khoản ngân hàng",
    "Tiền mặt",
    "Bù trừ công nợ",
    "Nộp tiền mặt vào tài khoản bên bán",
]

INVOICE_STATUSES: list[str] = [
    "Hóa đơn điện tử hợp lệ (đã cấp mã / truyền dữ liệu CQT)",
    "Hóa đơn điện tử có sai sót chưa điều chỉnh / thay thế",
    "Chưa có hóa đơn / Hóa đơn không hợp pháp",
]


def search_accounts_mapping(
    query: str,
    accounts: list[dict[str, Any]],
    change_filter: str = "Tất cả",
) -> list[dict[str, Any]]:
    """Tìm kiếm ánh xạ tài khoản TT 200 -> TT 99/2025 theo số hiệu TK hoặc tên nghiệp vụ (có dấu & không dấu)."""
    filtered = accounts
    if change_filter and change_filter != "Tất cả":
        filtered = [a for a in accounts if a.get("change_type") == change_filter]

    q_norm = strip_accents(query)
    if not q_norm:
        return filtered

    tokens = tokenize_query(query)
    scored: list[tuple[int, dict[str, Any]]] = []

    for acc in filtered:
        c200 = strip_accents(acc.get("tt200_code", ""))
        c99 = strip_accents(acc.get("tt99_code", ""))
        n200 = strip_accents(acc.get("tt200_name", ""))
        n99 = strip_accents(acc.get("tt99_name", ""))
        grp = strip_accents(acc.get("group", ""))
        note = strip_accents(acc.get("change_note", ""))
        ex = strip_accents(acc.get("journal_example", ""))
        kws = strip_accents(" ".join(acc.get("keywords") or []))

        score = 0
        if q_norm == c200 or q_norm == c99:
            score += 50
        elif c200.startswith(q_norm) or c99.startswith(q_norm):
            score += 30
        elif q_norm in c200 or q_norm in c99:
            score += 20

        full_text = f"{c200} {c99} {n200} {n99} {grp} {note} {ex} {kws}"
        if q_norm in full_text:
            score += 12

        if tokens and all(tok in full_text for tok in tokens):
            score += 10
            for tok in tokens:
                if tok in c200 or tok in c99:
                    score += 8
                if tok in n200 or tok in n99:
                    score += 5
                if tok in kws:
                    score += 4

        if score > 0:
            scored.append((score, acc))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [item for _, item in scored]


def check_vat_deduction_v3(
    amount_vnd: float,
    payment_method: str,
    invoice_status: str,
    same_day_total_vnd: float = 0.0,
) -> dict[str, Any]:
    """Kiểm tra điều kiện khấu trừ thuế GTGT đầu vào theo Luật Thuế GTGT 48/2024/QH15 & Điều 26 NĐ 181/2025/NĐ-CP."""
    clean_amount = max(0.0, float(amount_vnd))
    clean_same_day = max(0.0, float(same_day_total_vnd))
    effective_total = max(clean_amount, clean_same_day)
    is_bundled = clean_amount < VAT_NON_CASH_THRESHOLD_VND and clean_same_day >= VAT_NON_CASH_THRESHOLD_VND

    base_checklist = [
        "Hóa đơn điện tử bản XML và PDF hợp lệ, đúng MST, tên, địa chỉ, hàng hóa và thuế suất.",
        "Hợp đồng kinh tế / Đơn đặt hàng và Biên bản bàn giao / Nghiệm thu hàng hóa, dịch vụ.",
        "Phiếu nhập kho (đối với hàng hóa, vật tư) hoặc chứng từ chứng minh phục vụ hoạt động SXKD chịu thuế GTGT.",
    ]

    # 0. Chưa nhập giá trị thanh toán
    if effective_total <= 0:
        return {
            "eligible": False,
            "status_level": "warn",
            "conclusion": "Chưa đủ dữ liệu — vui lòng nhập giá trị thanh toán lớn hơn 0 đ.",
            "detail": "Cần có giá trị thanh toán trên hóa đơn (hoặc tổng mua cùng ngày cùng NCC) để đối chiếu ngưỡng 5.000.000 đ theo Điều 26 Nghị định 181/2025/NĐ-CP.",
            "legal_basis": "Điều 14 Luật Thuế GTGT 48/2024/QH15; Điều 26 Nghị định 181/2025/NĐ-CP.",
            "additional_requirements": [
                "Nhập tổng giá trị thanh toán đã bao gồm thuế GTGT ghi trên hóa đơn điện tử.",
            ],
            "document_checklist": base_checklist,
        }

    # 1. Kiểm tra tình trạng hóa đơn điện tử trước tiên
    if invoice_status == INVOICE_STATUSES[2]:
        return {
            "eligible": False,
            "status_level": "fail",
            "conclusion": "KHÔNG đủ điều kiện khấu trừ thuế GTGT đầu vào.",
            "detail": "Thiếu hóa đơn GTGT hợp pháp hoặc sử dụng hóa đơn không hợp pháp là điều kiện loại trừ bắt buộc tại Điều 14 Luật Thuế GTGT 48/2024/QH15.",
            "legal_basis": "Điều 14 Luật Thuế GTGT 48/2024/QH15; Nghị định 70/2025/NĐ-CP.",
            "additional_requirements": [
                "Yêu cầu nhà cung cấp xuất hóa đơn điện tử hợp pháp trước khi kê khai khấu trừ.",
                "Tra cứu tình trạng hoạt động và rủi ro hóa đơn của nhà cung cấp trên hệ thống CQT.",
            ],
            "document_checklist": base_checklist,
        }

    if invoice_status == INVOICE_STATUSES[1]:
        cash_violation = effective_total >= VAT_NON_CASH_THRESHOLD_VND and payment_method in (
            "Tiền mặt",
            "Nộp tiền mặt vào tài khoản bên bán",
        )
        if cash_violation:
            return {
                "eligible": False,
                "status_level": "fail",
                "conclusion": "KHÔNG đủ điều kiện khấu trừ (vi phạm đồng thời cả hóa đơn sai sót và thanh toán tiền mặt từ 5 triệu).",
                "detail": (
                    f"Hóa đơn điện tử đang có sai sót chưa điều chỉnh/thay thế, đồng thời giá trị {format_vnd(effective_total)} >= 5.000.000 đ "
                    f"được thanh toán theo hình thức '{payment_method}' không đáp ứng điều kiện thanh toán không dùng tiền mặt. "
                    "Kể cả sau khi xử lý sai sót hóa đơn, giao dịch vẫn không đủ điều kiện khấu trừ nếu không có chứng từ thanh toán không dùng tiền mặt hợp lệ."
                ),
                "legal_basis": "Điều 14 Luật Thuế GTGT 48/2024/QH15; Điều 26 NĐ 181/2025/NĐ-CP; Điều 19 NĐ 123/2020 (sửa đổi bởi NĐ 70/2025).",
                "additional_requirements": [
                    "Không kê khai khấu trừ thuế GTGT đầu vào và tách theo dõi chi phí không được trừ trên chỉ tiêu B4 tờ khai 03/TNDN.",
                    "Yêu cầu bên bán xử lý hóa đơn sai sót (điều chỉnh/thay thế) để đảm bảo tính hợp pháp của chứng từ kế toán.",
                    "Rà soát lại phương thức thanh toán với nhà cung cấp cho các giao dịch từ 5.000.000 đ trở lên.",
                ],
                "document_checklist": base_checklist + [
                    "Biên bản thỏa thuận xử lý hóa đơn sai sót có ký số hai bên và hóa đơn điều chỉnh/thay thế.",
                    "Bảng theo dõi loại trừ thuế GTGT không được khấu trừ và chi phí không được trừ TNDN.",
                ],
            }
        return {
            "eligible": False,
            "status_level": "warn",
            "conclusion": "CHƯA đủ điều kiện khấu trừ — cần xử lý sai sót hóa đơn trước.",
            "detail": "Hóa đơn điện tử có sai sót về MST, số tiền, thuế suất hoặc nội dung hàng hóa chưa được điều chỉnh/thay thế theo Điều 19 NĐ 123 (sửa đổi bởi NĐ 70/2025/NĐ-CP) không được kê khai khấu trừ ngay.",
            "legal_basis": "Điều 19 Nghị định 123/2020/NĐ-CP (sửa đổi bởi NĐ 70/2025/NĐ-CP); Điều 14 Luật Thuế GTGT 48/2024/QH15.",
            "additional_requirements": [
                "Lập biên bản thỏa thuận ghi rõ sai sót giữa hai bên (nếu sai MST, số tiền, thuế suất, tên hàng hóa).",
                "Yêu cầu bên bán lập hóa đơn điện tử điều chỉnh hoặc hóa đơn thay thế hợp lệ.",
                "Đồng thời kiểm tra điều kiện thanh toán không dùng tiền mặt nếu giá trị từ 5.000.000 đ trở lên.",
            ],
            "document_checklist": base_checklist + [
                "Biên bản thỏa thuận xử lý hóa đơn sai sót có ký số hai bên.",
                "Hóa đơn điện tử điều chỉnh hoặc hóa đơn thay thế đã được CQT cấp mã/tiếp nhận.",
            ],
        }

    # 2. Giá trị dưới 5.000.000 đ (và tổng mua cùng ngày cùng NCC < 5.000.000 đ)
    if effective_total < VAT_NON_CASH_THRESHOLD_VND:
        return {
            "eligible": True,
            "status_level": "ok",
            "conclusion": "ĐỦ điều kiện khấu trừ thuế GTGT đầu vào.",
            "detail": (
                f"Giá trị thanh toán {format_vnd(effective_total)} nhỏ hơn ngưỡng 5.000.000 đ (đã gồm GTGT) "
                "nên không bắt buộc chứng từ thanh toán không dùng tiền mặt."
            ),
            "legal_basis": "Điều 14 Luật Thuế GTGT 48/2024/QH15; Điều 26 Nghị định 181/2025/NĐ-CP (hiệu lực từ 01/07/2025).",
            "additional_requirements": [
                "Kiểm tra xem trong cùng một ngày công ty có mua thêm hóa đơn nào khác của cùng nhà cung cấp làm tổng giá trị đạt từ 5.000.000 đ trở lên hay không.",
            ],
            "document_checklist": base_checklist + [
                "Phiếu chi tiền mặt có đủ chữ ký phê duyệt hoặc chứng từ chuyển khoản/thẻ thanh toán.",
            ],
        }

    # 3. Giá trị từ 5.000.000 đ trở lên -> bắt buộc thanh toán không dùng tiền mặt
    bundled_note = (
        f" (do tổng mua nhiều lần cùng ngày cùng NCC đạt {format_vnd(effective_total)} >= 5.000.000 đ)"
        if is_bundled
        else f" (giá trị {format_vnd(effective_total)} >= 5.000.000 đ)"
    )

    if payment_method == "Chuyển khoản ngân hàng":
        return {
            "eligible": True,
            "status_level": "ok",
            "conclusion": "ĐỦ điều kiện khấu trừ thuế GTGT đầu vào.",
            "detail": f"Đáp ứng điều kiện thanh toán không dùng tiền mặt{bundled_note} theo Điều 26 Nghị định 181/2025/NĐ-CP.",
            "legal_basis": "Điều 14 Luật Thuế GTGT 48/2024/QH15; Điều 26 Nghị định 181/2025/NĐ-CP.",
            "additional_requirements": [
                "Đảm bảo chuyển tiền từ tài khoản ngân hàng của doanh nghiệp sang tài khoản của bên bán đúng thời hạn thanh toán ghi trên hợp đồng.",
                "Nếu thanh toán trả chậm, vẫn được tạm khấu trừ nhưng đến hạn trên hợp đồng phải có chứng từ ngân hàng; nếu không có phải kê khai điều chỉnh giảm.",
            ],
            "document_checklist": base_checklist + [
                "Ủy nhiệm chi / Giấy báo Nợ / Sao kê ngân hàng thể hiện chuyển khoản cho đúng nhà cung cấp.",
            ],
        }

    if payment_method == "Bù trừ công nợ":
        return {
            "eligible": True,
            "status_level": "ok",
            "conclusion": "ĐỦ điều kiện khấu trừ (với điều kiện đủ hồ sơ bù trừ theo quy định).",
            "detail": f"Phương thức bù trừ công nợ được chấp nhận là thanh toán không dùng tiền mặt{bundled_note} nếu quy định cụ thể trong hợp đồng và có biên bản đối chiếu xác nhận hai bên.",
            "legal_basis": "Khoản 2 Điều 26 Nghị định 181/2025/NĐ-CP.",
            "additional_requirements": [
                "Hợp đồng mua bán phải có điều khoản quy định rõ phương thức thanh toán bù trừ công nợ.",
                "Phần chênh lệch còn lại sau bù trừ (nếu từ 5.000.000 đ trở lên) phải thanh toán qua ngân hàng.",
            ],
            "document_checklist": base_checklist + [
                "Điều khoản bù trừ công nợ trong Hợp đồng / Phụ lục hợp đồng.",
                "Biên bản đối chiếu công nợ và Biên bản xác nhận bù trừ công nợ có chữ ký, đóng dấu hai bên.",
                "Chứng từ chuyển khoản ngân hàng đối với phần chênh lệch thanh toán thêm (nếu có).",
            ],
        }

    if payment_method == "Nộp tiền mặt vào tài khoản bên bán":
        return {
            "eligible": False,
            "status_level": "fail",
            "conclusion": "KHÔNG đủ điều kiện khấu trừ thuế GTGT đầu vào.",
            "detail": (
                f"Trường hợp bên mua nộp tiền mặt trực tiếp vào tài khoản ngân hàng của bên bán{bundled_note} "
                "bị loại trừ rõ ràng, KHÔNG được công nhận là chứng từ thanh toán không dùng tiền mặt."
            ),
            "legal_basis": "Khoản 1 Điều 26 Nghị định 181/2025/NĐ-CP.",
            "additional_requirements": [
                "Không kê khai khấu trừ thuế GTGT đầu vào và không tính vào chi phí được trừ khi quyết toán thuế TNDN.",
                "Nếu chưa chốt kỳ kê khai, đề nghị bên bán hoàn lại tiền và thực hiện chuyển khoản lại từ tài khoản công ty sang tài khoản bên bán (nếu hợp đồng và thực tế cho phép).",
            ],
            "document_checklist": base_checklist + [
                "Hạch toán loại trừ thuế GTGT không được khấu trừ và theo dõi tách biệt chỉ tiêu B4 tờ khai 03/TNDN.",
            ],
        }

    # Tiền mặt >= 5 triệu
    return {
        "eligible": False,
        "status_level": "fail",
        "conclusion": "KHÔNG đủ điều kiện khấu trừ thuế GTGT đầu vào.",
        "detail": (
            f"Từ 01/07/2025, hóa đơn mua vào từ 5.000.000 đ trở lên{bundled_note} thanh toán bằng tiền mặt "
            "không được khấu trừ thuế GTGT đầu vào và rủi ro bị loại khỏi chi phí được trừ thuế TNDN."
        ),
        "legal_basis": "Điều 14 Luật Thuế GTGT 48/2024/QH15; Điều 26 Nghị định 181/2025/NĐ-CP.",
        "additional_requirements": [
            "Thông báo ngay cho bộ phận mua hàng ngừng chi tiền mặt cho các hóa đơn từ 5.000.000 đ trở lên (hoặc mua nhiều lần cùng ngày cùng NCC đạt từ 5.000.000 đ).",
            "Không kê khai khấu trừ thuế GTGT trên tờ khai 01/GTGT; ghi nhận loại trừ chi phí không được trừ khi quyết toán thuế TNDN.",
        ],
        "document_checklist": base_checklist + [
            "Bảng theo dõi chi phí không được trừ (điều chỉnh tăng thu nhập chịu thuế tại chỉ tiêu B4 tờ khai 03/TNDN).",
        ],
    }


def calc_cit_v3(
    annual_revenue_vnd: float,
    taxable_income_vnd: float,
    has_disqualifying_related_party: bool = False,
) -> dict[str, Any]:
    """Xác định thuế suất TNDN (15% / 17% / 20%) theo Luật Thuế TNDN 67/2025/QH15 và tính số thuế dự tính."""
    rev = max(0.0, float(annual_revenue_vnd))
    income = max(0.0, float(taxable_income_vnd))

    if has_disqualifying_related_party:
        rate = 20
        tier_label = "Thuế suất phổ thông 20% (có quan hệ liên kết không thuộc diện áp dụng mức ưu đãi SME)"
    elif rev <= CIT_TIER_15_MAX_VND:
        rate = 15
        tier_label = "Bậc 15% — Doanh nghiệp có tổng doanh thu năm không quá 3 tỷ đồng"
    elif rev <= CIT_TIER_17_MAX_VND:
        rate = 17
        tier_label = "Bậc 17% — Doanh nghiệp có tổng doanh thu năm trên 3 tỷ đến 50 tỷ đồng"
    else:
        rate = 20
        tier_label = "Bậc 20% — Doanh nghiệp có tổng doanh thu năm trên 50 tỷ đồng"

    estimated_tax = income * rate / 100.0
    return {
        "annual_revenue_vnd": rev,
        "taxable_income_vnd": income,
        "rate_pct": rate,
        "tier_label": tier_label,
        "estimated_tax_vnd": estimated_tax,
        "legal_basis": "Luật Thuế TNDN 67/2025/QH15 (hiệu lực từ 01/10/2025, áp dụng từ kỳ tính thuế năm 2025).",
    }


def calc_late_payment_v3(
    tax_amount_vnd: float,
    due_date: date,
    actual_payment_date: date,
) -> dict[str, Any]:
    """Tính số ngày chậm nộp và tiền chậm nộp thuế theo công thức: Số tiền x 0,03% x Số ngày."""
    amount = max(0.0, float(tax_amount_vnd))
    days_late = max(0, (actual_payment_date - due_date).days)
    late_interest = amount * LATE_PAYMENT_DAILY_RATE * days_late

    if days_late == 0:
        filing_penalty_ref = "Nộp đúng hạn — không phát sinh tiền chậm nộp và không bị xử phạt chậm nộp tờ khai."
    elif days_late <= 5:
        filing_penalty_ref = "Tham chiếu phạt chậm nộp tờ khai (nếu nộp trễ tờ khai): Cảnh cáo (có tình tiết giảm nhẹ) hoặc 2 – 5 triệu đồng đối với tổ chức (Điều 13 NĐ 125/2020/NĐ-CP)."
    elif days_late <= 30:
        filing_penalty_ref = "Tham chiếu phạt chậm nộp tờ khai (nếu nộp trễ tờ khai): 2 – 5 triệu đồng đối với tổ chức (Khoản 2 Điều 13 NĐ 125/2020/NĐ-CP)."
    elif days_late <= 60:
        filing_penalty_ref = "Tham chiếu phạt chậm nộp tờ khai (nếu nộp trễ tờ khai): 5 – 8 triệu đồng đối với tổ chức (Khoản 3 Điều 13 NĐ 125/2020/NĐ-CP)."
    elif days_late <= 90:
        filing_penalty_ref = "Tham chiếu phạt chậm nộp tờ khai (nếu nộp trễ tờ khai): 8 – 15 triệu đồng đối với tổ chức (Khoản 4 Điều 13 NĐ 125/2020/NĐ-CP)."
    else:
        filing_penalty_ref = "Tham chiếu phạt chậm nộp tờ khai quá 90 ngày có phát sinh thuế (đã nộp đủ thuế trước khi công bố QĐ kiểm tra): 15 – 25 triệu đồng đối với tổ chức (Khoản 5 Điều 13 NĐ 125/2020/NĐ-CP)."

    return {
        "tax_amount_vnd": amount,
        "days_late": days_late,
        "daily_rate_pct": 0.03,
        "late_interest_vnd": late_interest,
        "total_payable_vnd": amount + late_interest,
        "filing_penalty_ref": filing_penalty_ref,
        "legal_basis": "Điều 59 Luật Quản lý thuế 38/2019/QH14 (0,03%/ngày tính trên số tiền thuế chậm nộp).",
    }


def calc_pit_v3(
    gross_taxable_income_vnd: float,
    mandatory_insurance_vnd: float,
    dependents: int = 0,
    personal_deduction_vnd: float = 11_000_000.0,
    dependent_deduction_vnd: float = 4_400_000.0,
) -> dict[str, Any]:
    """Tính thuế TNCN từ tiền lương, tiền công theo biểu lũy tiến từng phần 7 bậc (đơn vị: VND)."""
    gross = max(0.0, float(gross_taxable_income_vnd))
    insurance = max(0.0, float(mandatory_insurance_vnd))
    deps = max(0, int(dependents))
    personal_ded = max(0.0, float(personal_deduction_vnd))
    dep_unit_ded = max(0.0, float(dependent_deduction_vnd))
    dep_total_ded = deps * dep_unit_ded

    total_deduction = personal_ded + dep_total_ded + insurance
    assessable_income = max(0.0, gross - total_deduction)

    remaining = assessable_income
    total_pit = 0.0
    breakdown: list[dict[str, Any]] = []

    for level, range_label, width, rate in PIT_BRACKETS_VND:
        chunk = min(remaining, width) if remaining > 0 else 0.0
        tax = chunk * rate
        total_pit += tax
        remaining = max(0.0, remaining - chunk)
        breakdown.append(
            {
                "bracket": f"Bậc {level}",
                "range_label": range_label,
                "rate_pct": int(round(rate * 100)),
                "taxable_portion_vnd": chunk,
                "tax_vnd": tax,
            }
        )

    net_income = max(0.0, gross - insurance - total_pit)
    return {
        "gross_taxable_income_vnd": gross,
        "mandatory_insurance_vnd": insurance,
        "dependents": deps,
        "personal_deduction_vnd": personal_ded,
        "dependent_deduction_unit_vnd": dep_unit_ded,
        "dependent_deduction_total_vnd": dep_total_ded,
        "total_deduction_vnd": total_deduction,
        "assessable_income_vnd": assessable_income,
        "total_pit_vnd": total_pit,
        "net_income_vnd": net_income,
        "breakdown": breakdown,
    }
