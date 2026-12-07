import html
import re
from typing import Any


# =========================================================================
# CÂY QUYẾT ĐỊNH 1: DUYỆT CHI PHÍ & HÓA ĐƠN ĐẦU VÀO (NĐ 181/2025 & TT 96)
# =========================================================================
def decide_expense_approval(
    expense_type: str,
    amount_million: float,
    payment_method: str,
    same_day_ge_5m: bool = False,
    has_invoice: bool = True,
) -> dict[str, Any]:
    """Đưa ra kết luận duyệt chi phí trong 60 giây: GTGT, TNDN, chứng từ cần kẹp, bút toán và tin nhắn Zalo."""
    is_cash = payment_method == "Tiền mặt"
    is_cash_deposit = payment_method == "Nộp tiền mặt vào TK bên bán"
    non_cash_ok = not is_cash and not is_cash_deposit
    needs_non_cash = amount_million >= 5.0 or same_day_ge_5m

    if expense_type == "Mua quảng cáo / Phần mềm nước ngoài (FB, Google, SaaS)":
        return {
            "risk_level": "warning" if non_cash_ok else "high",
            "vat_status": "Được khấu trừ GTGT nhà thầu SAU KHI có chứng từ nộp thuế 01/NTNN" if non_cash_ok else "Không đủ điều kiện khấu trừ (thiếu thanh toán không dùng tiền mặt)",
            "cit_status": "Được trừ TNDN khi có đủ Invoice + Thanh toán qua ngân hàng + Giấy nộp thuế nhà thầu 01/NTNN",
            "law_ref": "Thông tư 103/2014/TT-BTC & Điều 26 NĐ 181/2025/NĐ-CP",
            "action_steps": [
                "Kiểm tra nhà cung cấp nước ngoài đã tự đăng ký nộp thuế tại Việt Nam chưa (cổng Etaxvn).",
                "Nếu chưa: quy đổi giá Net sang Gross, kê khai và nộp thuế Nhà thầu (Mẫu 01/NTNN) trong 10 ngày kể từ ngày thanh toán.",
                "Thanh toán bằng tài khoản ngân hàng công ty hoặc thẻ doanh nghiệp (không dùng tiền mặt).",
            ],
            "required_docs": [
                "Invoice / Hóa đơn thương mại của nhà cung cấp nước ngoài",
                "Chứng từ chuyển khoản ngân hàng / sao kê thẻ doanh nghiệp",
                "Tờ khai thuế nhà thầu 01/NTNN & Giấy nộp tiền thuế vào NSNN",
                "Bằng chứng chiến dịch quảng cáo / phần mềm phục vụ SXKD",
            ],
            "accounting_entry": "Nợ TK 641/642 (Net + TNDN nhà thầu) / Có TK 331, Có TK 3338.\nNộp GTGT nhà thầu: Nợ TK 1331 / Có TK 33312 → Nợ TK 33312, 3338 / Có TK 112.",
            "zalo_message": (
                f"Chào anh/chị, khoản chi mua dịch vụ nước ngoài {amount_million:,.1f} triệu đồng thuộc diện rà soát Thuế nhà thầu (TT 103/2014). "
                "Để chi phí được tính hợp lệ và khấu trừ thuế, nhờ anh/chị gửi giúp Invoice, sao kê thanh toán qua thẻ/TK công ty để Kế toán kê khai nộp thuế nhà thầu (01/NTNN) đúng hạn nhé."
            ),
        }

    if expense_type == "Thuê nhà / Văn phòng của cá nhân":
        return {
            "risk_level": "ok" if non_cash_ok else "warning",
            "vat_status": "Không có hóa đơn GTGT đầu vào để khấu trừ (trừ khi chủ nhà xuất hóa đơn lẻ).",
            "cit_status": "ĐƯỢC TRỪ TNDN nếu có Hợp đồng thuê, chứng từ thanh toán và chứng từ nộp thuế thay (nếu DN nộp thay).",
            "law_ref": "TT 96/2015/TT-BTC, TT 40/2021/TT-BTC & Luật 48/2024/QH15",
            "action_steps": [
                "Kiểm tra tổng tiền thuê năm dương lịch của chủ nhà (vượt 100tr đến hết 2025; vượt 200tr từ 01/01/2026 phải nộp 5% GTGT + 5% TNCN).",
                "Nếu hợp đồng quy định công ty nộp thuế thay: lập tờ khai 01/TTS và nộp thuế thay thì cả tiền thuê + tiền thuế đều được trừ TNDN.",
                "Nên thanh toán chuyển khoản trực tiếp vào tài khoản chủ nhà ghi trên hợp đồng.",
            ],
            "required_docs": [
                "Hợp đồng thuê nhà/văn phòng (ghi rõ giá thuê và bên chịu thuế)",
                "Bản sao CCCD 12 số của chủ nhà & giấy tờ quyền cho thuê",
                "Ủy nhiệm chi chuyển khoản thanh toán tiền thuê",
                "Tờ khai 01/TTS & Giấy nộp tiền thuế (nếu DN nộp thuế thay)",
            ],
            "accounting_entry": "Trả trước nhiều kỳ: Nợ TK 242 / Có TK 112 → Phân bổ hàng tháng: Nợ TK 642 / Có TK 242.",
            "zalo_message": (
                f"Chào anh/chị, khoản thuê văn phòng của cá nhân ({amount_million:,.1f} triệu) không cần hóa đơn GTGT nhưng để được tính chi phí hợp lệ theo TT 96/2015, "
                "nhờ gửi giúp Hợp đồng thuê nhà, bản sao CCCD 12 số của chủ nhà và thanh toán chuyển khoản từ TK công ty nhé."
            ),
        }

    if expense_type == "Mua hàng hóa / nông sản của cá nhân không kinh doanh":
        return {
            "risk_level": "ok",
            "vat_status": "Không phát sinh thuế GTGT đầu vào khấu trừ.",
            "cit_status": "ĐƯỢC TRỪ TNDN nếu lập đầy đủ Bảng kê 01/TNDN do Giám đốc ký duyệt.",
            "law_ref": "Điểm 2.4 Khoản 2 Điều 4 Thông tư 96/2015/TT-BTC",
            "action_steps": [
                "Lập Bảng kê thu mua hàng hóa, dịch vụ không có hóa đơn Mẫu 01/TNDN.",
                "Thu bản sao CCCD 12 số và chữ ký xác nhận của người bán trực tiếp.",
                "Kẹp đủ phiếu chi / chuyển khoản và biên bản giao nhận hàng hóa.",
            ],
            "required_docs": [
                "Bảng kê 01/TNDN có chữ ký người lập và Giám đốc duyệt",
                "Bản sao CCCD 12 số của người bán",
                "Phiếu chi / Ủy nhiệm chi + Biên bản giao nhận / Phiếu nhập kho",
            ],
            "accounting_entry": "Nợ TK 152 / 156 / 642 / Có TK 111 / 112.",
            "zalo_message": (
                f"Chào anh/chị, khoản mua hàng trực tiếp từ cá nhân không kinh doanh ({amount_million:,.1f} triệu) được hạch toán bằng Bảng kê 01/TNDN (TT 96/2015). "
                "Nhờ anh/chị lấy giúp ảnh chụp CCCD 12 số và chữ ký xác nhận giao nhận của người bán để Kế toán hoàn thiện chứng từ nhé."
            ),
        }

    # Các trường hợp mua hàng hóa / dịch vụ / tiếp khách có hóa đơn GTGT
    if not has_invoice:
        return {
            "risk_level": "high",
            "vat_status": "KHÔNG ĐƯỢC KHẤU TRỪ (không có hóa đơn GTGT hợp pháp).",
            "cit_status": "KHÔNG ĐƯỢC TRỪ TNDN (thiếu hóa đơn chứng từ hợp pháp theo Điều 4 TT 96/2015).",
            "law_ref": "Điều 4 Thông tư 96/2015/TT-BTC & Điều 26 NĐ 181/2025/NĐ-CP",
            "action_steps": [
                "Yêu cầu nhà cung cấp xuất hóa đơn điện tử hợp pháp trước khi duyệt thanh toán.",
                "Nếu không thể có hóa đơn, vẫn có thể hạch toán kế toán nội bộ nhưng BẮT BUỘC loại khỏi chi phí được trừ ở chỉ tiêu B4 tờ khai 03/TNDN.",
            ],
            "required_docs": [
                "Bắt buộc bổ sung Hóa đơn GTGT điện tử hợp pháp (XML + PDF)",
                "Đề nghị thanh toán có phê duyệt của Giám đốc",
            ],
            "accounting_entry": "Nợ TK 642 (chi phí nội bộ) / Có TK 111/112 — theo dõi loại toàn bộ ở chỉ tiêu B4 quyết toán TNDN.",
            "zalo_message": (
                f"Chào anh/chị, khoản chi {amount_million:,.1f} triệu hiện chưa có hóa đơn GTGT hợp pháp nên sẽ bị loại khi quyết toán thuế (TT 96/2015). "
                "Nhờ anh/chị liên hệ nhà cung cấp xuất hóa đơn điện tử về MST công ty giúp Kế toán nhé."
            ),
        }

    if needs_non_cash and not non_cash_ok:
        reason = (
            "Chứng từ nộp tiền mặt vào tài khoản bên bán bị loại trừ tại Khoản 1 Điều 26 NĐ 181/2025."
            if is_cash_deposit
            else "Từ 01/07/2025, hóa đơn từ 5 triệu đồng trở lên (hoặc gộp nhiều hóa đơn cùng ngày cùng NCC ≥ 5 triệu) bắt buộc thanh toán không dùng tiền mặt."
        )
        return {
            "risk_level": "high",
            "vat_status": f"KHÔNG ĐƯỢC KHẤU TRỪ GTGT. {reason}",
            "cit_status": "RỦI RO CAO BỊ LOẠI CHI PHÍ TNDN do không đáp ứng điều kiện thanh toán không dùng tiền mặt.",
            "law_ref": "Điều 26 Nghị định 181/2025/NĐ-CP (hiệu lực 01/07/2025)",
            "action_steps": [
                "Nếu chưa chốt giao dịch: DỪNG trả tiền mặt, yêu cầu hoàn lại tiền mặt và chuyển khoản từ tài khoản công ty sang tài khoản nhà cung cấp.",
                "Nếu đã lỡ thanh toán tiền mặt không thể đảo ngược: hạch toán toàn bộ giá trị gồm VAT vào chi phí kế toán nhưng theo dõi loại ở chỉ tiêu B4 khi quyết toán TNDN.",
                "Gửi thông báo nhắc lại quy định 5 triệu tới bộ phận mua hàng / nhân sự.",
            ],
            "required_docs": [
                "Hóa đơn GTGT điện tử hợp pháp",
                "Đảo ngược bằng Ủy nhiệm chi từ TK công ty (nếu NCC đồng ý hoàn tiền mặt)",
                "Nếu không khắc phục được: Biên bản giải trình trình Giám đốc phê duyệt ghi nhận chi phí không được trừ",
            ],
            "accounting_entry": "Nợ TK 152/156/641/642 (tổng gồm VAT) / Có TK 111 (không hạch toán TK 1331; loại khi tính thuế TNDN).",
            "zalo_message": (
                f"Chào anh/chị, theo Điều 26 Nghị định 181/2025/NĐ-CP (hiệu lực từ 01/07/2025), hóa đơn từ 5 triệu đồng trở lên "
                f"(khoản này là {amount_million:,.1f} triệu) bắt buộc chuyển khoản từ tài khoản công ty (không chấp nhận tiền mặt hoặc nộp tiền mặt vào TK bên bán). "
                "Nhờ anh/chị liên hệ NCC hoàn lại tiền mặt để công ty chuyển khoản lại, tránh bị loại thuế GTGT và chi phí TNDN nhé."
            ),
        }

    extra_note = (
        " Lưu ý kiểm tra mức trần chi phúc lợi (≤ 1 tháng lương bình quân) và trang phục tiền mặt (≤ 5 triệu/người/năm)."
        if "Tiếp khách" in expense_type
        else ""
    )
    return {
        "risk_level": "ok",
        "vat_status": "ĐỦ ĐIỀU KIỆN KHẤU TRỪ thuế GTGT đầu vào.",
        "cit_status": f"ĐỦ ĐIỀU KIỆN TÍNH CHI PHÍ ĐƯỢC TRỪ TNDN (nếu phục vụ SXKD và đủ chứng từ).{extra_note}",
        "law_ref": "Điều 26 Nghị định 181/2025/NĐ-CP & Điều 4 Thông tư 96/2015/TT-BTC",
        "action_steps": [
            "Kiểm tra tính hợp pháp của hóa đơn điện tử (MST, tên công ty, địa chỉ, chữ ký số người bán).",
            "Lưu đủ bộ chứng từ kẹp cùng phiếu chi / ủy nhiệm chi vào hồ sơ tháng.",
        ],
        "required_docs": [
            "Hóa đơn GTGT điện tử hợp pháp (XML + PDF)",
            "Ủy nhiệm chi / Sao kê ngân hàng (nếu ≥ 5 triệu) hoặc Phiếu chi (nếu < 5 triệu)",
            "Hợp đồng / Đề xuất duyệt chi / Biên bản giao nhận nghiệm thu",
        ],
        "accounting_entry": "Nợ TK 152/156/641/642 (giá chưa VAT), Nợ TK 1331 (thuế GTGT) / Có TK 112 (hoặc 111 / 331).",
        "zalo_message": (
            f"Chào anh/chị, bộ chứng từ khoản chi {amount_million:,.1f} triệu đã đáp ứng điều kiện thanh toán theo NĐ 181/2025. "
            "Kế toán sẽ tiến hành hạch toán và lưu hồ sơ."
        ),
    }


# =========================================================================
# CÂY QUYẾT ĐỊNH 2: XỬ LÝ HÓA ĐƠN ĐIỆN TỬ SAI SÓT (ĐIỀU 19 NĐ 70/2025)
# =========================================================================
def decide_invoice_error_handling(
    error_type: str,
    sent_to_buyer: bool = True,
    declared_tax: bool = False,
) -> dict[str, Any]:
    """Chốt quy trình xử lý hóa đơn điện tử sai sót theo Điều 19 NĐ 123/2020 (sửa bởi NĐ 70/2025)."""
    if not sent_to_buyer:
        return {
            "risk_level": "ok",
            "title": "Hủy hóa đơn sai sót & Lập hóa đơn mới (chưa gửi người mua)",
            "law_ref": "Khoản 1 Điều 19 NĐ 123/2020/NĐ-CP (sửa bởi NĐ 70/2025)",
            "steps": [
                "Gửi Thông báo hóa đơn điện tử có sai sót Mẫu 04/SS-HĐĐT tới cơ quan thuế để hủy hóa đơn đã cấp mã.",
                "Lập hóa đơn điện tử mới đúng thông tin, ký số và gửi cơ quan thuế cấp mã mới rồi gửi người mua.",
            ],
            "need_minutes": False,
            "tax_note": "Chưa gửi người mua và chưa kê khai → chỉ kê khai hóa đơn mới đúng.",
            "zalo_message": "Hóa đơn vừa lập có sai sót và chưa gửi khách hàng, Kế toán sẽ gửi Mẫu 04/SS-HĐĐT hủy hóa đơn cũ và xuất hóa đơn mới thay thế.",
        }

    if error_type == "Chỉ sai Tên hoặc Địa chỉ người mua (ĐÚNG MST và số tiền)":
        return {
            "risk_level": "ok",
            "title": "KHÔNG phải lập lại hóa đơn — Chỉ gửi thông báo Mẫu 04/SS-HĐĐT",
            "law_ref": "Điểm a Khoản 2 Điều 19 NĐ 123/2020/NĐ-CP (sửa bởi NĐ 70/2025)",
            "steps": [
                "Gửi thông báo cho người mua về việc hóa đơn có sai sót tên/địa chỉ (không lập lại hóa đơn).",
                "Gửi Thông báo Mẫu 04/SS-HĐĐT tới cơ quan thuế (riêng hóa đơn không mã chưa gửi dữ liệu thì không cần gửi 04/SS).",
            ],
            "need_minutes": False,
            "tax_note": "Không làm thay đổi nghĩa vụ thuế nên KHÔNG phải kê khai điều chỉnh tờ khai GTGT.",
            "zalo_message": (
                "Chào anh/chị, căn cứ Điều 19 NĐ 123/2020 (sửa bởi NĐ 70/2025), hóa đơn chỉ sai tên/địa chỉ nhưng đúng MST và số tiền "
                "thì không phải lập lại hóa đơn. Bên em sẽ gửi thông báo Mẫu 04/SS-HĐĐT lên cơ quan thuế và gửi bản xác nhận cho bên mình lưu cùng hóa đơn nhé."
            ),
        }

    tax_note = (
        "ĐÃ kê khai thuế: thực hiện khai bổ sung/điều chỉnh tờ khai GTGT theo quy định quản lý thuế (Luật 56/2024 & TT 80/2021)."
        if declared_tax
        else "CHƯA kê khai thuế: lưu đủ Biên bản thỏa thuận + hóa đơn điều chỉnh/thay thế để kê khai chính xác trong kỳ này."
    )
    return {
        "risk_level": "warning",
        "title": "Lập Biên bản thỏa thuận 2 bên → Xuất Hóa đơn Điều chỉnh (hoặc Hóa đơn Thay thế)",
        "law_ref": "Điểm b Khoản 2 Điều 19 NĐ 123/2020/NĐ-CP (sửa bởi NĐ 70/2025) & TT 32/2025",
        "steps": [
            "Hai bên ký Biên bản thỏa thuận ghi rõ nội dung sai sót (có thể tải ngay file Word chuẩn bên dưới).",
            "Bên bán xuất Hóa đơn điện tử Điều chỉnh (ghi tăng dương / giảm âm phần chênh lệch) HOẶC xuất Hóa đơn điện tử Thay thế toàn bộ hóa đơn cũ.",
            "Ghi rõ dòng chữ 'Điều chỉnh cho hóa đơn Mẫu số... Ký hiệu... Số... Ngày...' (hoặc 'Thay thế cho hóa đơn...').",
        ],
        "need_minutes": True,
        "tax_note": tax_note,
        "zalo_message": (
            f"Chào anh/chị, hóa đơn bị lỗi '{error_type}' ảnh hưởng thông tin trọng yếu nên theo Điều 19 NĐ 70/2025, "
            "nhờ bên mình ký giúp Biên bản thỏa thuận đính kèm để bên em xuất hóa đơn điện tử điều chỉnh/thay thế kịp thời nhé."
        ),
    }


# =========================================================================
# CÂY QUYẾT ĐỊNH 3: NHÂN SỰ, TNCN & BHXH (LUẬT 41/2024 & TT 111/2013)
# =========================================================================
def decide_hr_payroll_tax(
    worker_type: str,
    monthly_income_million: float,
    has_commitment_08: bool = False,
) -> dict[str, Any]:
    """Chốt nghĩa vụ BHXH và thuế TNCN cho từng nhóm nhân sự trong 30 giây."""
    if worker_type == "Giám đốc / Người quản lý KHÔNG hưởng lương":
        return {
            "risk_level": "warning",
            "bhxh_status": "BẮT BUỘC đóng BHXH từ 01/07/2025 (tổng 25%: 3% ốm đau thai sản + 22% hưu trí tử tuất trên mức chọn làm căn cứ đóng).",
            "pit_status": "Không phát sinh thuế TNCN từ tiền lương, tiền công (do không hưởng lương).",
            "law_ref": "Khoản 1 Điều 2 & Khoản 4 Điều 33 Luật BHXH 41/2024/QH15",
            "required_docs": [
                "Quyết định bổ nhiệm / Biên bản họp HĐTV ghi rõ không hưởng lương",
                "Tờ khai tham gia BHXH Mẫu TK1-TS và chứng từ đóng BHXH định kỳ",
            ],
            "zalo_message": (
                "Em báo anh/chị: theo Luật BHXH 41/2024 (hiệu lực 01/07/2025), Giám đốc / người quản lý doanh nghiệp không hưởng lương "
                "nay thuộc diện bắt buộc đóng BHXH (mức đóng 25% trên mức căn cứ tự chọn). Mình cần làm hồ sơ đăng ký tham gia BHXH để tránh bị truy thu ạ."
            ),
        }

    if worker_type == "Hợp đồng lao động xác định / không xác định thời hạn (≥ 1 tháng)":
        bhxh = "BẮT BUỘC đóng BHXH, BHYT, BHTN (NLĐ 10,5% + DN 21,5% + KPCĐ 2%) trên mức lương hợp đồng (không thấp hơn lương tối thiểu vùng NĐ 74/2024)."
        pit = "Tính thuế TNCN theo Biểu lũy tiến từng phần 7 bậc (được giảm trừ bản thân 11 triệu/tháng + 4,4 triệu/người phụ thuộc + BHXH + phụ cấp miễn thuế)."
        return {
            "risk_level": "ok",
            "bhxh_status": bhxh,
            "pit_status": pit,
            "law_ref": "Luật BHXH 41/2024, NĐ 74/2024 & TT 111/2013/TT-BTC",
            "required_docs": [
                "Hợp đồng lao động & Bảng chấm công, Bảng lương",
                "CCCD 12 số của nhân viên & người phụ thuộc (đồng bộ theo TT 86/2024)",
                "Hồ sơ báo tăng BHXH (nếu mới vào)",
            ],
            "zalo_message": (
                f"Nhân sự ký HĐLĐ chính thức (mức lương {monthly_income_million:,.1f} triệu/tháng) thuộc diện đóng BHXH bắt buộc và tính thuế TNCN theo biểu lũy tiến. "
                "Nhờ HCNS thu đủ CCCD 12 số và hồ sơ người phụ thuộc (nếu có) gửi Kế toán nhé."
            ),
        }

    if worker_type == "Lao động không trọn thời gian (Part-time)":
        # Mức tham chiếu hiện hành 2.34 triệu đồng
        must_bhxh = monthly_income_million >= 2.34
        bhxh = (
            "BẮT BUỘC đóng BHXH từ 01/07/2025 (thu nhập ≥ mức tiền lương làm căn cứ đóng BHXH bắt buộc thấp nhất: 2,34 triệu/tháng)."
            if must_bhxh
            else "Chưa đạt ngưỡng đóng BHXH bắt buộc (thu nhập tháng < 2,34 triệu đồng)."
        )
        pit = (
            "Nếu ký HĐLĐ ≥ 3 tháng: tính biểu lũy tiến. Nếu HĐLĐ < 3 tháng & chi ≥ 2 triệu/lần: khấu trừ 10% (trừ khi có Cam kết 08)."
            if monthly_income_million >= 2.0
            else "Dưới 2 triệu/lần: tạm thời chưa khấu trừ 10% thuế TNCN."
        )
        return {
            "risk_level": "warning" if must_bhxh else "ok",
            "bhxh_status": bhxh,
            "pit_status": pit,
            "law_ref": "Điểm a Khoản 1 Điều 2 Luật BHXH 41/2024 & Điều 25 TT 111/2013",
            "required_docs": [
                "Hợp đồng lao động không trọn thời gian (ghi rõ số giờ & đơn giá lương)",
                "CCCD 12 số + Bảng chấm công thực tế",
                "Hồ sơ báo tăng BHXH (nếu thu nhập ≥ 2,34 triệu/tháng từ 01/07/2025)",
            ],
            "zalo_message": (
                f"Lưu ý nhân sự Part-time thu nhập {monthly_income_million:,.1f} triệu/tháng: theo Luật BHXH 41/2024 (từ 01/07/2025), "
                "lao động không trọn thời gian có thu nhập đạt mức sàn BHXH (từ 2,34 triệu/tháng trở lên) thuộc diện đóng BHXH bắt buộc."
            ),
        }

    # Thử việc riêng lẻ (< 3 tháng) hoặc Cộng tác viên / Thời vụ
    if monthly_income_million < 2.0:
        pit_txt = "KHÔNG phải khấu trừ 10% thuế TNCN (tổng chi trả dưới 2.000.000 đồng/lần)."
        risk = "ok"
    elif has_commitment_08:
        pit_txt = "TẠM KHÔNG khấu trừ 10% do cá nhân đã ký Cam kết Mẫu 08/CK-TNCN (lưu ý: phải có MST/CCCD 12 số tại thời điểm cam kết và chỉ có thu nhập duy nhất 1 nơi)."
        risk = "ok"
    else:
        tax_10 = monthly_income_million * 0.10
        pit_txt = f"BẮT BUỘC KHẤU TRỪ 10% thuế TNCN = {tax_10:,.2f} triệu đồng trước khi trả (vì ≥ 2 triệu/lần và chưa có Cam kết 08/CK-TNCN)."
        risk = "warning"

    return {
        "risk_level": risk,
        "bhxh_status": "Không thuộc diện đóng BHXH bắt buộc (nếu là hợp đồng thử việc riêng lẻ hoặc hợp đồng dịch vụ/CTV không có quan hệ HĐLĐ ≥ 1 tháng).",
        "pit_status": pit_txt,
        "law_ref": "Điểm i Khoản 1 Điều 25 Thông tư 111/2013/TT-BTC & TT 32/2025",
        "required_docs": [
            "Hợp đồng thử việc / Hợp đồng dịch vụ CTV & Biên bản nghiệm thu",
            "Bản sao CCCD 12 số (đồng bộ theo TT 86/2024)",
            "Cam kết Mẫu 08/CK-TNCN (nếu không khấu trừ) HOẶC Chứng từ khấu trừ TNCN điện tử (TT 32/2025) nếu khấu trừ 10%",
        ],
        "zalo_message": (
            f"Chào bạn, khoản chi trả {monthly_income_million:,.1f} triệu thuộc diện hợp đồng dưới 3 tháng / CTV nên theo Điều 25 TT 111/2013 "
            "công ty cần khấu trừ 10% thuế TNCN trước khi chuyển khoản (hoặc bạn gửi bản ký Cam kết Mẫu 08/CK-TNCN nếu đủ điều kiện miễn khấu trừ nhé)."
        ),
    }


# =========================================================================
# TRÌNH TÁCH MỤC LỤC ĐIỀU KHOẢN & TÔ VÀNG TỪ KHÓA TRONG TOÀN VĂN
# =========================================================================
ARTICLE_SPLIT_RE = re.compile(r"(?m)^(Điều\s+\d+[\.:]?\s*[^\n]*)$")


def parse_fulltext_articles(full_text: str) -> list[dict[str, str]]:
    """Tách văn bản toàn văn thành danh sách các Điều (Điều 1, Điều 2...) để nhảy nhanh."""
    text = (full_text or "").strip()
    if not text:
        return []
    matches = list(ARTICLE_SPLIT_RE.finditer(text))
    if not matches:
        return [{"header": "Toàn văn văn bản", "body": text}]

    articles: list[dict[str, str]] = []
    if matches[0].start() > 0:
        preamble = text[: matches[0].start()].strip()
        if preamble:
            articles.append({"header": "Phần mở đầu / Căn cứ ban hành", "body": preamble})

    for idx, m in enumerate(matches):
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        articles.append({"header": m.group(1).strip(), "body": text[start:end].strip()})
    return articles


def highlight_keyword_html(text: str, keyword: str) -> str:
    """Escape HTML an toàn và tô vàng từ khóa tìm kiếm trong đoạn toàn văn."""
    safe = html.escape(text or "")
    kw = (keyword or "").strip()
    if not kw:
        return safe.replace("\n", "<br/>")
    pattern = re.compile(re.escape(html.escape(kw)), re.IGNORECASE)
    highlighted = pattern.sub(
        lambda m: f'<mark style="background:#FEF08A;color:#111827;padding:0 2px;border-radius:2px;">{m.group(0)}</mark>',
        safe,
    )
    return highlighted.replace("\n", "<br/>")
