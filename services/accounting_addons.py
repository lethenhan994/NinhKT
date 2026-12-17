import difflib
import html
from typing import Any

# =========================================================================
# 1. CHẨN ĐOÁN RỦI RO THANH TRA THUẾ (COMPLIANCE HEALTH CHECK)
# =========================================================================
COMPLIANCE_QUESTIONS: list[dict[str, Any]] = [
    {
        "id": "q_vat5m",
        "question": "Doanh nghiệp có phát sinh hóa đơn mua vào ≥ 5 triệu đồng (hoặc gộp cùng ngày cùng NCC ≥ 5 triệu) trả tiền mặt hoặc nộp tiền mặt vào TK bên bán?",
        "weight": 15,
        "law": "Điều 26 NĐ 181/2025/NĐ-CP",
        "risk": "Bị loại toàn bộ thuế GTGT đầu vào tương ứng và có nguy cơ loại chi phí được trừ khi quyết toán TNDN.",
        "action": "Rà soát và thông báo nội bộ bắt buộc chuyển khoản cho mọi hóa đơn mua vào ≥ 5 triệu đồng (NĐ 181/2025).",
    },
    {
        "id": "q_fct",
        "question": "Doanh nghiệp có mua quảng cáo (Facebook, Google, TikTok), phần mềm SaaS hoặc dịch vụ nước ngoài nhưng chưa kê khai/nộp thuế nhà thầu (mẫu 01/NTNN)?",
        "weight": 14,
        "law": "Thông tư 103/2014/TT-BTC",
        "risk": "Truy thu thuế GTGT & TNDN nhà thầu, phạt 20% khai thiếu và tính tiền chậm nộp 0.03%/ngày.",
        "action": "Rà soát toàn bộ hợp đồng/hóa đơn mua dịch vụ nước ngoài và kê khai thuế nhà thầu theo TT 103/2014.",
    },
    {
        "id": "q_bhxh_dir",
        "question": "Công ty có Giám đốc / Người quản lý không hưởng lương hoặc lao động bán thời gian đạt ngưỡng lương nhưng chưa đăng ký BHXH bắt buộc?",
        "weight": 12,
        "law": "Khoản 1 Điều 2 Luật BHXH 41/2024/QH15",
        "risk": "Truy thu BHXH bắt buộc từ 01/07/2025 kèm lãi chậm đóng và xử phạt hành chính về lao động.",
        "action": "Kiểm tra danh sách Giám đốc không hưởng lương & nhân sự part-time để đăng ký BHXH theo Luật 41/2024.",
    },
    {
        "id": "q_tt99_policy",
        "question": "Doanh nghiệp áp dụng TT 99/2025 có tùy biến tài khoản/chứng từ nhưng chưa ban hành Quy chế quản trị nội bộ & Quy chế hạch toán?",
        "weight": 10,
        "law": "Khoản 2 Điều 3 TT 99/2025/TT-BTC",
        "risk": "Thiếu cơ sở pháp lý giải trình hệ thống tài khoản và phân định trách nhiệm kiểm soát nội bộ từ kỳ 2026.",
        "action": "Ban hành Quy chế quản trị nội bộ & Quy chế hạch toán kế toán theo Khoản 2 Điều 3 TT 99/2025.",
    },
    {
        "id": "q_inv_timing",
        "question": "Đơn vị có thường xuyên lập hóa đơn điện tử sau ngày bàn giao hàng hóa hoặc sau ngày hoàn thành dịch vụ?",
        "weight": 14,
        "law": "Điều 9 NĐ 70/2025 & NĐ 125/2020/NĐ-CP",
        "risk": "Xử phạt nặng hành vi lập hóa đơn không đúng thời điểm theo từng hóa đơn vi phạm.",
        "action": "Chuẩn hóa quy trình đối chiếu biên bản giao hàng/nghiệm thu để xuất HĐĐT đúng thời điểm.",
    },
    {
        "id": "q_cccd12",
        "question": "Danh sách nhân viên và người phụ thuộc trên bảng lương vẫn còn người chưa đồng bộ số định danh cá nhân (CCCD 12 số)?",
        "weight": 8,
        "law": "Thông tư 86/2024/TT-BTC",
        "risk": "Lỗi hồ sơ quyết toán thuế TNCN và từ chối giảm trừ gia cảnh từ 01/07/2025.",
        "action": "Cập nhật 100% số định danh cá nhân (CCCD 12 số) cho nhân viên và người phụ thuộc theo TT 86/2024.",
    },
    {
        "id": "q_ebitda",
        "question": "Doanh nghiệp có phát sinh giao dịch liên kết (ngoài vay ngân hàng thương mại thông thường) nhưng chưa lập hồ sơ GDLK / chưa kiểm tra trần 30% EBITDA?",
        "weight": 10,
        "law": "NĐ 132/2020 & NĐ 20/2025/NĐ-CP",
        "risk": "Bị ấn định thuế hoặc loại chi phí lãi vay vượt trần 30% EBITDA và phạt hành chính thiếu phụ lục GDLK.",
        "action": "Rà soát quan hệ liên kết và lập tờ khai phụ lục GDLK kèm kiểm tra trần 30% EBITDA.",
    },
    {
        "id": "q_kcn_3387",
        "question": "Doanh nghiệp KCN có khoản tiền cho thuê lại đất nhận trước nhiều năm nhưng chưa tách sổ chi tiết phân bổ TK 3387 (TT 99/2025) & đối chiếu hồ sơ khấu trừ GPMB / tiền thuê đất (NĐ 103/2024)?",
        "weight": 10,
        "law": "TT 99/2025/TT-BTC & NĐ 103/2024/NĐ-CP",
        "risk": "Sai lệch doanh thu, lợi nhuận hợp nhất (GIL), phát sinh chênh lệch thuế TNDN hoãn lại (TK 243) hoặc chậm khấu trừ tiền bồi thường GPMB vào tiền thuê đất.",
        "action": "Thiết lập sổ chi tiết phân bổ TK 3387 theo từng lô đất thuê lại & đối chiếu hồ sơ khấu trừ GPMB (NĐ 103/2024).",
    },
    {
        "id": "q_pit10",
        "question": "Có chi trả thu nhập từ 2 triệu đồng/lần trở lên cho lao động thời vụ/vãng lai mà chưa khấu trừ 10% TNCN và cũng không có cam kết 08/CK-TNCN?",
        "weight": 8,
        "law": "Điều 25 TT 111/2013/TT-BTC",
        "risk": "Bị truy thu 10% thuế TNCN phải khấu trừ và phạt khai sai khi thanh tra thuế.",
        "action": "Rà soát chứng từ chi lao động vãng lai ≥ 2 triệu/lần, thu đủ cam kết 08 hoặc khấu trừ 10%.",
    },
]


def evaluate_compliance_health(yes_ids: list[str]) -> dict[str, Any]:
    """Chấm điểm tuân thủ (0–100) dựa trên các câu trả lời Có (tồn tại rủi ro)."""
    yes_set = set(yes_ids)
    total_penalty = 0
    findings = []
    for q in COMPLIANCE_QUESTIONS:
        if q["id"] in yes_set:
            total_penalty += q["weight"]
            findings.append(q)

    score = max(0, 100 - total_penalty)
    if score >= 80:
        level = "Rủi ro thấp (An toàn tốt)"
    elif score >= 55:
        level = "Rủi ro trung bình (Cần khắc phục sớm)"
    else:
        level = "Rủi ro cao (Cần rà soát khẩn trước kỳ quyết toán)"

    return {
        "score": score,
        "level": level,
        "findings": findings,
        "actions": [f["action"] for f in findings],
    }


# =========================================================================
# 2. SỔ TAY BÚT TOÁN HẠCH TOÁN MẪU (TT 99/2025 & TT 133)
# =========================================================================
JOURNAL_ENTRIES: list[dict[str, Any]] = [
    {
        "title": "Doanh thu nhận trước cho thuê lại đất KCN (TK 3387) & Thuế TNDN hoãn lại (TK 243)",
        "law": "Thông tư 99/2025/TT-BTC & VAS 17",
        "regime": "TT 99/2025 (KCN)",
        "entries": [
            "1. Khi thu tiền cho thuê lại đất KCN trả trước nhiều năm (30–50 năm):",
            "   Nợ TK 112 / Có TK 3387 (Doanh thu chưa thực hiện), Có TK 33311 (Thuế GTGT 10% sau trừ giá đất được trừ)",
            "2. Hàng năm phân bổ doanh thu & giá vốn hạ tầng theo thời hạn thuê:",
            "   Nợ TK 3387 / Có TK 5113 (hoặc 5117)  |  Đồng thời: Nợ TK 632 / Có TK 242 (giá vốn hạ tầng chờ phân bổ)",
            "3. Nếu chọn nộp thuế TNDN 1 lần theo doanh thu nhận trước → ghi nhận Tài sản thuế TNDN hoãn lại:",
            "   Nợ TK 243 / Có TK 8212 (và hoàn nhập dần hàng năm khi phân bổ TK 3387)",
        ],
        "note": "Áp dụng trọng tâm cho Công ty TNHH KCN Gilimex Bắc Ninh từ 01/01/2026; theo dõi sổ chi tiết TK 3387 theo từng khách hàng thứ cấp và từng lô đất để khớp kiểm toán hợp nhất GIL.",
    },
    {
        "title": "Tập hợp chi phí đầu tư xây dựng hạ tầng KCN (GPMB, san nền, đường nội bộ, trạm XLNT) & Vốn hóa lãi vay",
        "law": "Thông tư 99/2025/TT-BTC & VAS 16",
        "regime": "TT 99/2025 (KCN)",
        "entries": [
            "1. Tập hợp chi phí xây lắp, san nền, tư vấn, thiết kế hạ tầng KCN:",
            "   Nợ TK 2412 (XDCB dở dang — chi tiết theo hạng mục), Nợ TK 1332 (GTGT dự án đầu tư) / Có TK 331, 112",
            "2. Vốn hóa chi phí lãi vay đủ điều kiện trong giai đoạn đầu tư hạ tầng (VAS 16):",
            "   Nợ TK 2412 / Có TK 112, 335",
            "3. Khi hoàn thành/bàn giao đất thương phẩm: kết chuyển giá vốn hạ tầng sang TK 154/242 (đất thương phẩm) hoặc TK 211 (trạm XLNT dùng chung).",
        ],
        "note": "Phân bổ đơn giá vốn hạ tầng trên m² đất thương phẩm cho thuê lại theo quy hoạch chi tiết 1/500 (không tính diện tích cây xanh, đường giao thông công cộng vào mẫu số).",
    },
    {
        "title": "Ứng trước bồi thường GPMB & Khấu trừ vào tiền thuê đất KCN phải nộp NSNN",
        "law": "Luật Đất đai 31/2024/QH15 & NĐ 103/2024/NĐ-CP",
        "regime": "TT 99/2025 (KCN)",
        "entries": [
            "1. Khi ứng trước tiền bồi thường, hỗ trợ, tái định cư theo phương án UBND tỉnh phê duyệt:",
            "   Nợ TK 1388 (Phải thu khác — chi tiết GPMB chờ khấu trừ) / Có TK 112",
            "2. Khi nhận Thông báo nộp tiền thuê đất hàng năm và Quyết định khấu trừ GPMB của Cơ quan Thuế:",
            "   Nợ TK 627 / 242 (hoặc 2412 trong giai đoạn XDCB) / Có TK 3337 (Tiền thuê đất phải nộp)",
            "   Nợ TK 3337 / Có TK 1388 (phần tiền bồi thường GPMB được khấu trừ)",
        ],
        "note": "Lưu đầy đủ Quyết định phê duyệt phương án GPMB, chứng từ chi trả thực tế và văn bản xác nhận khấu trừ của Cơ quan Thuế tỉnh Bắc Ninh.",
    },
    {
        "title": "Thuế GTGT đầu vào không đủ điều kiện khấu trừ (Hóa đơn ≥ 5 triệu trả tiền mặt)",
        "law": "Điều 26 NĐ 181/2025/NĐ-CP · TT 99/2025",
        "regime": "TT 99 & TT 133",
        "entries": [
            "Nợ TK 152 / 156 / 641 / 642 (TT 99) hoặc TK 152 / 156 / 642 (TT 133): Toàn bộ giá trị gồm VAT",
            "    Có TK 111: Tổng tiền thanh toán",
        ],
        "note": "Lưu ý: Phần chi phí không có chứng từ thanh toán không dùng tiền mặt đối với hóa đơn ≥ 5 triệu đồng còn có rủi ro bị loại khỏi chi phí được trừ khi quyết toán thuế TNDN (theo dõi riêng để loại tại chỉ tiêu B4 tờ khai 03/TNDN).",
    },
    {
        "title": "Thuế GTGT đầu vào chưa khấu trừ hết, không được hoàn → tính vào chi phí được trừ",
        "law": "Luật Thuế TNDN 67/2025/QH15",
        "regime": "TT 99 & TT 133",
        "entries": [
            "Nợ TK 642 (Chi phí quản lý doanh nghiệp)",
            "    Có TK 133 (Thuế GTGT được khấu trừ — phần không được hoàn)",
        ],
        "note": "Điểm mới của Luật 67/2025 cho phép tính phần thuế GTGT chưa khấu trừ hết nhưng không thuộc diện hoàn thuế vào chi phí được trừ khi xác định thu nhập chịu thuế TNDN.",
    },
    {
        "title": "Thuế Nhà thầu nước ngoài (Hợp đồng giá Net — Quảng cáo, phần mềm SaaS)",
        "law": "Thông tư 103/2014/TT-BTC",
        "regime": "TT 99 & TT 133",
        "entries": [
            "1. Ghi nhận chi phí dịch vụ & thuế TNDN nhà thầu (DN Việt Nam chịu):",
            "   Nợ TK 641 / 642: Giá trị Net + Thuế TNDN nhà thầu",
            "       Có TK 331 (Phải trả nhà cung cấp nước ngoài): Giá trị Net",
            "       Có TK 3338 (Thuế TNDN nhà thầu phải nộp): Số thuế TNDN",
            "2. Khi nộp thuế GTGT nhà thầu (được khấu trừ nếu có chứng từ nộp thuế):",
            "   Nợ TK 1331 / Có TK 33312 (Thuế GTGT hàng nhập khẩu/nhà thầu)",
            "   Nợ TK 33312, 3338 / Có TK 112 (khi nộp tiền vào NSNN)",
        ],
        "note": "Phải quy đổi doanh thu tính TNDN trước, sau đó quy đổi doanh thu tính GTGT. Lưu chứng từ nộp thuế (mẫu 01/NTNN) để làm căn cứ khấu trừ GTGT và tính chi phí được trừ.",
    },
    {
        "title": "Ghi nhận Tài sản sinh học theo Thông tư 99/2025/TT-BTC",
        "law": "Thông tư 99/2025/TT-BTC (bổ sung TK 215)",
        "regime": "TT 99/2025",
        "entries": [
            "Nợ TK 215 (Tài sản sinh học — cây trồng, vật nuôi phục vụ nông nghiệp)",
            "Nợ TK 133 (nếu có thuế GTGT được khấu trừ)",
            "    Có TK 111 / 112 / 331 / 241",
        ],
        "note": "TK 215 là tài khoản mới bổ sung tại TT 99/2025 (áp dụng từ 01/01/2026). Cần cập nhật danh mục tài khoản trên phần mềm kế toán nếu đơn vị hoạt động nông nghiệp/chăn nuôi.",
    },
    {
        "title": "Hạch toán Thuế TNDN bổ sung theo Thuế tối thiểu toàn cầu (TK 82112)",
        "law": "Thông tư 99/2025/TT-BTC & Luật 67/2025/QH15",
        "regime": "TT 99/2025",
        "entries": [
            "Nợ TK 82112 (Chi phí thuế TNDN bổ sung theo quy định Thuế tối thiểu toàn cầu)",
            "    Có TK 3334 (Thuế thu nhập doanh nghiệp phải nộp)",
        ],
        "note": "Áp dụng cho đơn vị hợp thành thuộc tập đoàn đa quốc gia trong phạm vi chịu thuế tối thiểu toàn cầu (IIR / QDMTT).",
    },
    {
        "title": "Trích tiền lương & BHXH bắt buộc (kể cả Giám đốc không hưởng lương)",
        "law": "Luật BHXH 41/2024/QH15 · TT 99 & TT 133",
        "regime": "TT 99 & TT 133",
        "entries": [
            "1. Phần DN đóng (21.5%): Nợ TK 622/627/641/642 (TT 99) hoặc 154/642 (TT 133) / Có TK 3383, 3384, 3386",
            "2. Phần NLĐ đóng (10.5%): Nợ TK 334 / Có TK 3383, 3384, 3386",
            "3. Giám đốc không hưởng lương tự đóng 25% (3% ốm đau thai sản + 22% hưu trí tử tuất) trên mức chọn làm căn cứ đóng.",
        ],
        "note": "Kiểm tra Khoản 4 Điều 33 Luật BHXH 41/2024 về mức đóng của người quản lý doanh nghiệp không hưởng tiền lương từ 01/07/2025.",
    },
    {
        "title": "Xử lý hóa đơn điều chỉnh giảm doanh thu bán hàng (NĐ 70/2025)",
        "law": "Điều 19 NĐ 123/2020 (sửa bởi NĐ 70/2025/NĐ-CP)",
        "regime": "TT 99 & TT 133",
        "entries": [
            "Nợ TK 521 (TT 99) hoặc Nợ TK 511 (TT 133): Doanh thu điều chỉnh giảm",
            "Nợ TK 33311: Thuế GTGT đầu ra điều chỉnh giảm",
            "    Có TK 131 / 111 / 112: Tổng tiền giảm trừ cho khách hàng",
        ],
        "note": "Lập Biên bản thỏa thuận giữa 2 bên trước khi xuất hóa đơn điều chỉnh và kê khai điều chỉnh đúng kỳ theo quy định quản lý thuế.",
    },
]


# =========================================================================
# 3. SO SÁNH 2 VĂN BẢN / 2 FILE PDF TRỰC TIẾP (PURE PYTHON DIFF)
# =========================================================================
def compute_text_diff_html(old_text: str, new_text: str) -> tuple[str, dict[str, int]]:
    """So sánh 2 văn bản theo từng dòng, trả về HTML bảng diff trực quan và thống kê."""
    old_lines = [ln.strip() for ln in (old_text or "").splitlines() if ln.strip()]
    new_lines = [ln.strip() for ln in (new_text or "").splitlines() if ln.strip()]

    matcher = difflib.SequenceMatcher(None, old_lines, new_lines)
    rows_html: list[str] = []
    stats = {"added": 0, "removed": 0, "changed": 0, "equal": 0}

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            stats["equal"] += i2 - i1
            for ln in old_lines[i1:i2]:
                rows_html.append(
                    f'<tr><td style="width:50%;padding:7px 10px;border-bottom:1px solid #EAE8E1;color:#475569;">{html.escape(ln)}</td>'
                    f'<td style="width:50%;padding:7px 10px;border-bottom:1px solid #EAE8E1;color:#475569;">{html.escape(ln)}</td></tr>'
                )
        elif tag == "replace":
            stats["changed"] += max(i2 - i1, j2 - j1)
            left_block = "<br/>".join(html.escape(ln) for ln in old_lines[i1:i2])
            right_block = "<br/>".join(html.escape(ln) for ln in new_lines[j1:j2])
            rows_html.append(
                f'<tr><td style="width:50%;padding:8px 10px;border-bottom:1px solid #FECDD3;background:#FFF1F2;color:#881337;">{left_block}</td>'
                f'<td style="width:50%;padding:8px 10px;border-bottom:1px solid #A7F3D0;background:#ECFDF8;color:#115E59;">{right_block}</td></tr>'
            )
        elif tag == "delete":
            stats["removed"] += i2 - i1
            for ln in old_lines[i1:i2]:
                rows_html.append(
                    f'<tr><td style="width:50%;padding:8px 10px;border-bottom:1px solid #FECDD3;background:#FFF1F2;color:#881337;">− {html.escape(ln)}</td>'
                    f'<td style="width:50%;padding:8px 10px;border-bottom:1px solid #EAE8E1;background:#FAF9F6;color:#94A3B8;">(Đã bãi bỏ)</td></tr>'
                )
        elif tag == "insert":
            stats["added"] += j2 - j1
            for ln in new_lines[j1:j2]:
                rows_html.append(
                    f'<tr><td style="width:50%;padding:8px 10px;border-bottom:1px solid #EAE8E1;background:#FAF9F6;color:#94A3B8;">(Mới bổ sung)</td>'
                    f'<td style="width:50%;padding:8px 10px;border-bottom:1px solid #A7F3D0;background:#ECFDF8;color:#115E59;">+ {html.escape(ln)}</td></tr>'
                )

    table_html = (
        '<div style="border:1px solid #E8E6DF;border-radius:8px;overflow:hidden;background:#FFFFFF;">'
        '<table style="width:100%;border-collapse:collapse;font-size:13px;line-height:1.55;">'
        '<thead><tr>'
        '<th style="padding:10px 12px;text-align:left;background:#F7F6F2;border-bottom:1px solid #E8E6DF;color:#9F1239;">Văn bản Cũ / Dự thảo 1</th>'
        '<th style="padding:10px 12px;text-align:left;background:#F7F6F2;border-bottom:1px solid #E8E6DF;color:#0F766E;">Văn bản Mới / Bản ban hành</th>'
        '</tr></thead>'
        f'<tbody>{"".join(rows_html)}</tbody></table></div>'
    )
    return table_html, stats


# =========================================================================
# 4. THUẾ HỘ KINH DOANH & BÁN HÀNG SÀN TMĐT (NĐ 117/2025 & TT 32/2025)
# =========================================================================
HKD_INDUSTRY_RATES: dict[str, dict[str, float]] = {
    "Phân phối, cung cấp hàng hóa (Bán lẻ / TMĐT)": {"vat": 0.01, "pit": 0.005},
    "Dịch vụ, xây dựng không bao thầu nguyên vật liệu": {"vat": 0.05, "pit": 0.02},
    "Sản xuất, vận tải, dịch vụ có gắn với hàng hóa, ăn uống": {"vat": 0.03, "pit": 0.015},
    "Hoạt động kinh doanh khác": {"vat": 0.02, "pit": 0.01},
}


def calc_hkd_ecommerce_tax(
    platform_revenue_million: float,
    offline_revenue_million: float,
    industry_label: str,
    platform_withheld: bool = True,
) -> dict[str, Any]:
    """Tính thuế HKD bán đa kênh (sàn TMĐT + ngoài sàn) theo NĐ 117/2025 & TT 32/2025."""
    rates = HKD_INDUSTRY_RATES[industry_label]
    total_rev = max(0.0, platform_revenue_million) + max(0.0, offline_revenue_million)

    # Từ 01/01/2026 ngưỡng miễn thuế GTGT/TNCN HKD nâng lên 200 triệu/năm (Luật 48/2024)
    below_threshold = total_rev <= 200.0
    need_pos_invoice = total_rev >= 1000.0  # >= 1 tỷ/năm bắt buộc HĐĐT máy tính tiền (TT 32/2025)

    platform_vat = platform_revenue_million * rates["vat"]
    platform_pit = platform_revenue_million * rates["pit"]
    platform_total = platform_vat + platform_pit

    offline_vat = offline_revenue_million * rates["vat"]
    offline_pit = offline_revenue_million * rates["pit"]
    offline_total = offline_vat + offline_pit

    if below_threshold:
        tax_withheld_by_platform = platform_total if platform_withheld else 0.0
        tax_self_payable = 0.0
        note = (
            "Tổng doanh thu năm ≤ 200 triệu đồng thuộc diện không chịu thuế GTGT (từ 01/01/2026 theo Luật 48/2024). "
            "Nếu sàn TMĐT đã khấu trừ thuế theo từng giao dịch, hộ/cá nhân kinh doanh được làm thủ tục hoàn thuế cuối năm theo NĐ 117/2025."
        )
    else:
        tax_withheld_by_platform = platform_total if platform_withheld else 0.0
        tax_self_payable = offline_total if platform_withheld else (platform_total + offline_total)
        note = (
            "Sàn TMĐT có chức năng thanh toán đã khấu trừ nộp thay phần doanh thu qua sàn (Điều 4 NĐ 117/2025). "
            "Hộ kinh doanh chỉ cần kê khai, nộp thuế cho phần doanh thu bán ngoài sàn để tránh nộp trùng."
            if platform_withheld
            else "Sàn không có chức năng thanh toán / tự kê khai: Hộ kinh doanh tự kê khai và nộp thuế cho toàn bộ doanh thu."
        )

    return {
        "total_revenue": total_rev,
        "vat_rate": rates["vat"] * 100,
        "pit_rate": rates["pit"] * 100,
        "tax_withheld_by_platform": tax_withheld_by_platform,
        "tax_self_payable": tax_self_payable,
        "total_tax": platform_total + offline_total if not below_threshold else 0.0,
        "need_pos_invoice": need_pos_invoice,
        "below_threshold": below_threshold,
        "note": note,
    }


# =========================================================================
# 5. TRA CỨU BIẾN ĐỘNG THUẾ SUẤT GTGT & KIỂM TRA HOÀN THUẾ (LUẬT 48/2024)
# =========================================================================
VAT_RATE_CHANGES_2025: list[dict[str, str]] = [
    {
        "item": "Cho thuê lại đất gắn với hạ tầng KCN (hoạt động BĐS) vs Dịch vụ xây lắp, thi công hạ tầng, vật tư xây dựng (NQ 204/2025 & NĐ 174/2025)",
        "old_rate": "NĐ 180/2024 hết hạn 30/06/2025",
        "new_rate": "BĐS vẫn 10% (không giảm); xây lắp & dịch vụ không thuộc Phụ lục loại trừ áp dụng 8% đến 31/12/2026",
        "citation": "NQ 204/2025/QH15 & NĐ 174/2025/NĐ-CP",
        "impact": "KCN Gilimex Bắc Ninh phải tách rõ thuế suất 10% (cho thuê lại đất KCN) và 8% (dịch vụ/vật tư đủ điều kiện giảm) trên HĐĐT, đính kèm Phụ lục 01 khi khai 01/GTGT.",
    },
    {
        "item": "Phân bón; máy móc, thiết bị chuyên dùng phục vụ sản xuất nông nghiệp; tàu khai thác thủy sản",
        "old_rate": "Không chịu thuế",
        "new_rate": "5%",
        "citation": "Điều 9 Luật 48/2024/QH15",
        "impact": "Doanh nghiệp sản xuất/nhập khẩu phân bón được khấu trừ thuế GTGT đầu vào thay vì tính vào chi phí.",
    },
    {
        "item": "Lâm sản chưa qua chế biến; đường và phụ phẩm sản xuất đường (gỉ đường, bã mía, bã bùn)",
        "old_rate": "5%",
        "new_rate": "10%",
        "citation": "Điều 9 Luật 48/2024/QH15",
        "impact": "Cập nhật lại mã thuế suất trên phần mềm bán hàng/hóa đơn điện tử từ 01/07/2025.",
    },
    {
        "item": "Thiết bị, dụng cụ chuyên dùng giảng dạy, nghiên cứu, thí nghiệm; hoạt động văn hóa, triển lãm, thể dục thể thao, biểu diễn nghệ thuật, sản xuất/chiếu phim",
        "old_rate": "5%",
        "new_rate": "10%",
        "citation": "Điều 9 Luật 48/2024/QH15",
        "impact": "Kiểm tra lại hợp đồng dịch vụ sự kiện, truyền thông, cung cấp thiết bị giáo dục chuyển tiếp qua mốc 01/07/2025.",
    },
    {
        "item": "Dịch vụ xuất khẩu tiêu dùng ngoài Việt Nam & vận tải quốc tế",
        "old_rate": "0% (nhiều vướng mắc xác định tiêu dùng ngoài VN)",
        "new_rate": "0% (làm rõ danh mục & điều kiện chứng từ)",
        "citation": "Điều 9 Luật 48/2024 & NĐ 181/2025",
        "impact": "Bắt buộc có đủ hợp đồng, chứng từ thanh toán không dùng tiền mặt và hồ sơ chứng minh tiêu dùng ngoài lãnh thổ VN.",
    },
    {
        "item": "Hàng hóa, dịch vụ của hộ/cá nhân kinh doanh có doanh thu năm ≤ 200 triệu đồng",
        "old_rate": "Ngưỡng 100 triệu đồng/năm",
        "new_rate": "Không chịu thuế (nâng ngưỡng lên 200 triệu/năm từ 01/01/2026)",
        "citation": "Khoản 25 Điều 5 Luật 48/2024/QH15",
        "impact": "Giảm nghĩa vụ kê khai cho hộ kinh doanh quy mô siêu nhỏ từ 01/01/2026.",
    },
]


def check_vat_refund_eligibility(
    refund_case: str,
    uncredited_vat_million: float,
    months_consecutive: int = 12,
    seller_declared_paid: bool = True,
) -> dict[str, Any]:
    """Kiểm tra nhanh điều kiện hoàn thuế GTGT theo Điều 15 Luật 48/2024 & Phụ lục III TT 69/2025."""
    if not seller_declared_paid:
        return {
            "eligible": False,
            "title": "Chưa đủ điều kiện hoàn thuế.",
            "detail": "Luật 48/2024 bổ sung điều kiện chặt: người bán phải đã kê khai, nộp thuế GTGT theo quy định đối với hóa đơn đã xuất cho cơ sở đề nghị hoàn thuế.",
        }

    if uncredited_vat_million < 300.0:
        return {
            "eligible": False,
            "title": "Chưa đạt ngưỡng hoàn thuế (300 triệu).",
            "detail": f"Số thuế GTGT đầu vào chưa khấu trừ hết ({uncredited_vat_million:,.1f} trđ) chưa đạt mức tối thiểu 300 triệu đồng.",
        }

    if refund_case == "Chỉ sản xuất/cung cấp HHDV chịu thuế suất 5%" and months_consecutive < 12:
        return {
            "eligible": False,
            "title": "Chưa đủ thời gian lũy kế 12 tháng / 4 quý.",
            "detail": "Cơ chế hoàn thuế mới cho cơ sở kinh doanh hàng hóa, dịch vụ chịu thuế suất 5% yêu cầu sau 12 tháng liên tục hoặc 4 quý liên tục vẫn còn số thuế GTGT đầu vào chưa khấu trừ hết từ 300 triệu đồng trở lên.",
        }

    return {
        "eligible": True,
        "title": "Đủ điều kiện lập hồ sơ đề nghị hoàn thuế.",
        "detail": f"Đáp ứng ngưỡng ≥ 300 triệu đồng ({uncredited_vat_million:,.1f} trđ) và điều kiện kê khai của người bán theo Điều 15 Luật 48/2024 & TT 69/2025/TT-BTC.",
    }
