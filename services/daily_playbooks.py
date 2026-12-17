from typing import Any

from services.search_utils import strip_accents, tokenize_query

PLAYBOOK_DOMAINS = [
    "Tất cả phần hành",
    "Hạ tầng KCN & Đất đai",
    "Mua hàng & Chi phí",
    "Bán hàng & Hóa đơn",
    "Lương, TNCN & BHXH",
    "TSCĐ & Dự phòng",
    "Vốn, Vay & Nước ngoài",
]

DAILY_PLAYBOOKS: list[dict[str, Any]] = [
    {
        "id": "pb-kcn-rev-3387",
        "domain": "Hạ tầng KCN & Đất đai",
        "title": "Hạch toán tiền cho thuê lại đất KCN nhận trước 1 lần (30–50 năm) theo Thông tư 99/2025",
        "verdict": "Từ 01/01/2026 theo TT 99/2025: ghi nhận vào TK 3387 (Doanh thu chưa thực hiện) và phân bổ dần theo thời hạn thuê; theo dõi chênh lệch thuế TNDN hoãn lại (TK 243).",
        "doc_code": "99/2025/TT-BTC",
        "legal_excerpt": (
            "Thông tư 99/2025/TT-BTC (hiệu lực 01/01/2026) & VAS 17: Tiền cho thuê lại đất gắn với hạ tầng KCN nhận trước cho nhiều năm "
            "phải phản ánh vào TK 3387 (Doanh thu chưa thực hiện) và phân bổ dần vào doanh thu (TK 5113/5117) tương ứng với giá vốn đất/hạ tầng phân bổ hàng năm. "
            "Nếu doanh nghiệp chọn nộp thuế TNDN 1 lần theo doanh thu nhận trước thì phát sinh chênh lệch tạm thời được khấu trừ (ghi nhận Tài sản thuế TNDN hoãn lại TK 243)."
        ),
        "explanation_template": (
            "Căn cứ Thông tư 99/2025/TT-BTC (áp dụng từ 01/01/2026) và Chuẩn mực VAS 17, khoản tiền khách hàng thứ cấp trả trước một lần cho hợp đồng thuê lại đất KCN nhiều năm "
            "được hạch toán vào TK 3387 (Doanh thu chưa thực hiện) và phân bổ đều theo thời hạn thuê trên BCTC, đồng thời theo dõi tách biệt với nghĩa vụ thuế TNDN (ghi nhận thuế TNDN hoãn lại TK 243 nếu nộp thuế TNDN 1 lần)."
        ),
        "required_docs": [
            "Hợp đồng nguyên tắc & Hợp đồng cho thuê lại đất gắn với cơ sở hạ tầng KCN",
            "Biên bản bàn giao đất thực địa & Giấy chứng nhận quyền sử dụng đất (hoặc hồ sơ cấp sổ cho khách thứ cấp)",
            "Hóa đơn GTGT điện tử xuất theo tiến độ thu tiền / bàn giao đất (NĐ 70/2025)",
            "Bảng tính phân bổ TK 3387, giá vốn hạ tầng (TK 242/154) và thuế TNDN hoãn lại (TK 243) theo từng lô đất",
        ],
        "accounting_entry": (
            "• Khi nhận tiền thuê đất trả trước: Nợ TK 112 / Có TK 3387 (chưa VAT), Có TK 33311 (thuế GTGT).\n"
            "• Hàng năm phân bổ doanh thu & giá vốn: Nợ TK 3387 / Có TK 511; đồng thời Nợ TK 632 / Có TK 242 (hoặc chi phí hạ tầng chờ phân bổ).\n"
            "• Nếu nộp thuế TNDN 1 lần năm nhận tiền: ghi nhận Tài sản thuế TNDN hoãn lại Nợ TK 243 / Có TK 8212."
        ),
        "keywords": ["3387", "doanh thu kcn", "cho thue lai dat", "kcn", "tt99", "243", "thue hoan lai", "50 nam"],
    },
    {
        "id": "pb-kcn-vat-8pct",
        "domain": "Hạ tầng KCN & Đất đai",
        "title": "Phân tách thuế suất GTGT 10% (cho thuê lại đất KCN) và 8% (dịch vụ/xây lắp hạ tầng) theo NQ 204/2025 & NĐ 174/2025",
        "verdict": "KHÔNG GIẢM xuống 8% đối với hoạt động kinh doanh bất động sản (cho thuê lại đất gắn với hạ tầng KCN — áp dụng 10%); được giảm 8% (01/07/2025 – 31/12/2026) cho dịch vụ quản lý/xây lắp không thuộc Phụ lục loại trừ.",
        "doc_code": "204/2025/QH15 & NĐ 174/2025",
        "legal_excerpt": (
            "Nghị quyết 204/2025/QH15 và Nghị định 174/2025/NĐ-CP (hiệu lực 01/07/2025 – 31/12/2026): Giảm 2% thuế suất thuế GTGT (từ 10% xuống 8%) "
            "đối với nhóm hàng hóa, dịch vụ đang áp dụng mức 10%, TRỪ kinh doanh bất động sản, viễn thông, tài chính, ngân hàng, chứng khoán, bảo hiểm, kim loại và hàng chịu TTĐB (Phụ lục I, II). "
            "Phải lập hóa đơn riêng hoặc tách dòng thuế suất rõ ràng và kê khai Mẫu số 01 Phụ lục III kèm tờ khai 01/GTGT."
        ),
        "explanation_template": (
            "Căn cứ Nghị quyết 204/2025/QH15 và Nghị định 174/2025/NĐ-CP, hoạt động cho thuê lại đất gắn với hạ tầng KCN thuộc nhóm kinh doanh bất động sản nên KHÔNG thuộc diện giảm thuế GTGT (vẫn xuất hóa đơn 10%, trừ giá đất được trừ). "
            "Các dịch vụ thi công, xây lắp, vật tư hạ tầng không thuộc Phụ lục loại trừ áp dụng thuế suất 8% đến hết 31/12/2026 và cần kiểm tra kỹ mã thuế suất trước khi hạch toán khấu trừ."
        ),
        "required_docs": [
            "Hợp đồng cho thuê lại đất KCN / Hợp đồng dịch vụ quản lý vận hành / Hợp đồng xây lắp hạ tầng",
            "Hóa đơn GTGT điện tử tách rõ dòng thuế suất 10% (BĐS) và 8% (dịch vụ/xây lắp đủ điều kiện)",
            "Phụ lục giảm thuế GTGT (Mẫu số 01 ban hành kèm NĐ 174/2025/NĐ-CP) nộp cùng tờ khai 01/GTGT",
        ],
        "accounting_entry": (
            "• Xuất HĐ cho thuê lại đất KCN (10%): Nợ TK 131 / 112 / Có TK 3387 (chưa VAT), Có TK 33311 (10% sau trừ giá đất).\n"
            "• Nhận HĐ thi công/vật tư hạ tầng đủ điều kiện giảm (8%): Nợ TK 2412, Nợ TK 1332 (8%) / Có TK 331 / 112."
        ),
        "keywords": ["204/2025", "174/2025", "giam thue gtgt", "8%", "thue suat 8", "cho thue lai dat", "bat dong san", "kcn"],
    },
    {
        "id": "pb-kcn-cost-2412",
        "domain": "Hạ tầng KCN & Đất đai",
        "title": "Tập hợp chi phí đầu tư xây dựng hạ tầng KCN (GPMB, san nền, đường nội bộ, trạm XLNT) & phân bổ giá vốn",
        "verdict": "Tập hợp toàn bộ vào TK 2412 (XDCB dở dang) theo từng hạng mục; khi hoàn thành/bàn giao đất thương phẩm thì phân bổ giá vốn theo m² đất cho thuê lại.",
        "doc_code": "99/2025/TT-BTC",
        "legal_excerpt": (
            "Thông tư 99/2025/TT-BTC & TT 96/2015/TT-BTC: Chi phí bồi thường GPMB (phần không được khấu trừ vào tiền thuê đất), san nền, giao thông nội bộ, "
            "cấp thoát nước, trạm XLNT tập trung và chi phí lãi vay đủ điều kiện vốn hóa (VAS 16) được tập hợp vào TK 2412. "
            "Giá vốn của diện tích đất thương phẩm đã bàn giao được phân bổ theo tỷ lệ diện tích thương phẩm (không tính diện tích đường/cây xanh dùng chung vào mẫu số)."
        ),
        "explanation_template": (
            "Toàn bộ chi phí đầu tư hạ tầng kỹ thuật KCN (GPMB, san nền, đường giao thông, cấp thoát nước, trạm XLNT và lãi vay vốn hóa theo VAS 16) "
            "được tập hợp chi tiết theo từng hạng mục trên TK 2412, sau đó phân bổ giá vốn trên m² đất thương phẩm thực tế cho thuê lại theo quy hoạch chi tiết 1/500 đã được phê duyệt."
        ),
        "required_docs": [
            "Quyết định phê duyệt Quy hoạch chi tiết 1/500 & Tổng dự toán dự án đầu tư hạ tầng KCN",
            "Hồ sơ nghiệm thu khối lượng hoàn thành từng giai đoạn, Hợp đồng thi công, Hóa đơn GTGT & Chứng từ chuyển khoản",
            "Phương án bồi thường GPMB được UBND tỉnh phê duyệt & chứng từ chi trả bồi thường",
            "Bảng tổng hợp phân bổ giá vốn hạ tầng/m² đất thương phẩm (phục vụ kiểm toán hợp nhất GIL)",
        ],
        "accounting_entry": (
            "• Tập hợp chi phí XDCB hạ tầng: Nợ TK 2412 (chi tiết hạng mục), Nợ TK 1332 / Có TK 331 / 112.\n"
            "• Vốn hóa chi phí lãi vay dự án (VAS 16): Nợ TK 2412 / Có TK 112 / 335.\n"
            "• Khi hoàn thành hạng mục dùng chung / đất thương phẩm bàn giao: kết chuyển từ TK 2412 sang TK 211 (trạm XLNT/tài sản dùng chung) hoặc TK 154/242 (giá vốn đất KCN chờ phân bổ)."
        ),
        "keywords": ["2412", "xdcb", "ha tang kcn", "gpmb", "san nen", "gia von dat kcn", "von hoa lai vay"],
    },
    {
        "id": "pb-kcn-vat-refund",
        "domain": "Hạ tầng KCN & Đất đai",
        "title": "Hoàn thuế GTGT dự án đầu tư xây dựng hạ tầng KCN (Tờ khai 02/GTGT, ngưỡng ≥ 300 triệu)",
        "verdict": "ĐƯỢC HOÀN THUẾ GTGT trong giai đoạn đầu tư khi số thuế đầu vào dự án lũy kế ≥ 300 triệu, kê khai riêng trên Mẫu 02/GTGT và đã góp đủ vốn điều lệ.",
        "doc_code": "48/2024/QH15",
        "legal_excerpt": (
            "Điều 15 Luật Thuế GTGT 48/2024/QH15, NĐ 181/2025/NĐ-CP & TT 69/2025/TT-BTC: Cơ sở kinh doanh có dự án đầu tư mới đang trong giai đoạn đầu tư "
            "có số thuế GTGT đầu vào chưa khấu trừ từ 300 triệu đồng trở lên được hoàn thuế GTGT. Điều kiện bắt buộc: đã góp đủ số vốn điều lệ như đã đăng ký, "
            "chứng từ thanh toán không dùng tiền mặt cho hóa đơn ≥ 5 triệu và người bán đã kê khai, nộp thuế."
        ),
        "explanation_template": (
            "Căn cứ Điều 15 Luật Thuế GTGT 48/2024/QH15 và Nghị định 181/2025/NĐ-CP, dự án đầu tư xây dựng hạ tầng KCN trong giai đoạn đầu tư được đề nghị hoàn thuế GTGT "
            "khi kê khai riêng trên tờ khai 02/GTGT, có số thuế GTGT đầu vào lũy kế từ 300 triệu đồng trở lên, đã góp đủ vốn điều lệ theo tiến độ và đáp ứng đầy đủ điều kiện chứng từ không dùng tiền mặt."
        ),
        "required_docs": [
            "Tờ khai thuế GTGT dành cho dự án đầu tư (Mẫu 02/GTGT) & Giấy đề nghị hoàn trả khoản thu NSNN (Mẫu 01/ĐNHT)",
            "Giấy chứng nhận đăng ký đầu tư, Quyết định chủ trương đầu tư & Giấy phép xây dựng hạ tầng KCN",
            "Chứng từ chứng minh đã góp đủ vốn điều lệ theo đăng ký (Ủy nhiệm chi / Báo cáo kiểm toán vốn góp)",
            "Bảng kê hóa đơn đầu vào dự án kèm 100% chứng từ thanh toán không dùng tiền mặt (≥ 5 triệu)",
        ],
        "accounting_entry": (
            "• Theo dõi riêng thuế GTGT dự án: Nợ TK 1332 / Có TK 331 / 112.\n"
            "• Khi nhận tiền hoàn thuế GTGT từ Kho bạc: Nợ TK 112 / Có TK 1332."
        ),
        "keywords": ["hoan thue du an", "02/gtgt", "01/dnht", "300 trieu", "du an kcn", "48/2024"],
    },
    {
        "id": "pb-kcn-land-rent",
        "domain": "Hạ tầng KCN & Đất đai",
        "title": "Nghĩa vụ tiền thuê đất KCN, khấu trừ tiền bồi thường GPMB & miễn tiền thuê đất thời gian XDCB",
        "verdict": "Được khấu trừ tiền bồi thường GPMB đã ứng trước vào tiền thuê đất phải nộp và miễn tiền thuê đất trong thời gian XDCB cơ bản (tối đa 3 năm) theo NĐ 103/2024.",
        "doc_code": "103/2024/NĐ-CP",
        "legal_excerpt": (
            "Luật Đất đai 31/2024/QH15 & Nghị định 103/2024/NĐ-CP: Chủ đầu tư KCN ứng trước kinh phí bồi thường, hỗ trợ, tái định cư theo phương án được duyệt "
            "được trừ vào tiền thuê đất phải nộp; đồng thời được miễn tiền thuê đất trong thời gian xây dựng cơ bản (tối đa 03 năm kể từ ngày có quyết định cho thuê đất)."
        ),
        "explanation_template": (
            "Căn cứ Luật Đất đai 31/2024/QH15 và Nghị định 103/2024/NĐ-CP, Công ty TNHH KCN Gilimex Bắc Ninh cần nộp hồ sơ đề nghị xác nhận số tiền bồi thường GPMB được khấu trừ "
            "và hồ sơ miễn tiền thuê đất trong thời gian XDCB cơ bản ngay sau mỗi đợt có quyết định giao/cho thuê đất để tối ưu dòng tiền và tránh tính tiền chậm nộp."
        ),
        "required_docs": [
            "Quyết định cho thuê đất của UBND tỉnh Bắc Ninh & Hợp đồng thuê đất với Sở NN&MT",
            "Quyết định phê duyệt phương án bồi thường GPMB & chứng từ đã chi trả bồi thường thực tế",
            "Quyết định miễn tiền thuê đất thời gian XDCB cơ bản & Thông báo nộp tiền thuê đất của Cơ quan Thuế",
        ],
        "accounting_entry": (
            "• Ứng trước tiền bồi thường GPMB: Nợ TK 1388 / 2412 / Có TK 112.\n"
            "• Khi có thông báo khấu trừ vào tiền thuê đất: Nợ TK 3337 (Tiền thuê đất phải nộp) / Có TK 1388 (phần được khấu trừ)."
        ),
        "keywords": ["tien thue dat", "mien thue dat xdcb", "khau tru gpmb", "103/2024", "31/2024", "kcn"],
    },
    {
        "id": "pb-vat-5m-cash",
        "domain": "Mua hàng & Chi phí",
        "title": "Hóa đơn mua vào từ 5 triệu đồng trở lên trả tiền mặt hoặc nộp tiền mặt vào TK bên bán",
        "verdict": "KHÔNG ĐƯỢC KHẤU TRỪ thuế GTGT đầu vào và có rủi ro bị loại khỏi chi phí được trừ khi quyết toán TNDN.",
        "doc_code": "181/2025/NĐ-CP",
        "legal_excerpt": (
            "Điều 26 Nghị định 181/2025/NĐ-CP (hiệu lực 01/07/2025): Cơ sở kinh doanh phải có chứng từ thanh toán không dùng tiền mặt "
            "đối với hàng hóa, dịch vụ mua vào (bao gồm cả hàng hóa nhập khẩu) từ 05 triệu đồng trở lên đã bao gồm thuế GTGT. "
            "Chứng từ bên mua nộp tiền mặt vào tài khoản của bên bán KHÔNG được coi là chứng từ thanh toán không dùng tiền mặt."
        ),
        "explanation_template": (
            "Căn cứ Khoản 1 Điều 26 Nghị định 181/2025/NĐ-CP hướng dẫn Luật Thuế GTGT 48/2024/QH15 (hiệu lực từ 01/07/2025), "
            "mọi hóa đơn mua hàng hóa, dịch vụ có tổng giá trị thanh toán từ 5.000.000 đồng trở lên (đã bao gồm thuế GTGT) bắt buộc phải có chứng từ thanh toán không dùng tiền mặt. "
            "Do đó, đề nghị bộ phận liên quan thực hiện chuyển khoản từ tài khoản công ty thay vì thanh toán tiền mặt hoặc nộp tiền mặt vào tài khoản bên bán để tránh bị xuất toán thuế."
        ),
        "required_docs": [
            "Hóa đơn GTGT điện tử hợp pháp (XML + PDF)",
            "Ủy nhiệm chi / Giấy báo Nợ chuyển khoản từ tài khoản công ty sang tài khoản nhà cung cấp",
            "Hợp đồng / Đơn đặt hàng & Biên bản bàn giao nghiệm thu",
            "Nếu thanh toán qua thẻ cá nhân/nhân viên ủy quyền: phải có Quy chế tài chính/Quyết định ủy quyền thanh toán và chứng từ công ty chuyển khoản hoàn ứng cho nhân viên",
        ],
        "accounting_entry": (
            "• Nếu ĐỦ điều kiện (chuyển khoản): Nợ TK 152/156/641/642, Nợ TK 1331 / Có TK 112 (hoặc 331)\n"
            "• Nếu lỡ trả tiền mặt (KHÔNG đủ điều kiện khấu trừ): Nợ TK 152/156/642 (tổng gồm VAT) / Có TK 111 và theo dõi riêng để loại chi phí tại chỉ tiêu B4 tờ khai 03/TNDN."
        ),
        "keywords": ["5 trieu", "tien mat", "nop tien mat vao tai khoan", "khau tru gtgt", "181/2025"],
    },
    {
        "id": "pb-vat-5m-same-day",
        "domain": "Mua hàng & Chi phí",
        "title": "Mua hàng nhiều lần trong cùng một ngày của cùng một nhà cung cấp (từng hóa đơn < 5 triệu nhưng tổng ≥ 5 triệu)",
        "verdict": "BẮT BUỘC thanh toán không dùng tiền mặt cho toàn bộ các hóa đơn cộng gộp trong ngày đó.",
        "doc_code": "181/2025/NĐ-CP",
        "legal_excerpt": (
            "Điều 26 Nghị định 181/2025/NĐ-CP: Trường hợp mua hàng hóa, dịch vụ của một người nộp thuế có giá trị dưới 05 triệu đồng "
            "nhưng mua nhiều lần trong cùng một ngày có tổng giá trị từ 05 triệu đồng trở lên thì chỉ được khấu trừ thuế đối với trường hợp có chứng từ thanh toán không dùng tiền mặt."
        ),
        "explanation_template": (
            "Căn cứ Điều 26 Nghị định 181/2025/NĐ-CP, trường hợp mua hàng nhiều lần trong cùng một ngày của cùng một nhà cung cấp có tổng giá trị từ 5.000.000 đồng trở lên "
            "(dù tách thành nhiều hóa đơn dưới 5 triệu) vẫn bắt buộc phải có chứng từ thanh toán không dùng tiền mặt mới đủ điều kiện khấu trừ thuế GTGT đầu vào."
        ),
        "required_docs": [
            "Tập hợp đầy đủ các hóa đơn mua vào cùng ngày của cùng nhà cung cấp",
            "Chứng từ chuyển khoản ngân hàng thanh toán cho tổng giá trị các hóa đơn trên",
            "Bảng đối chiếu công nợ hoặc phiếu giao nhận hàng hóa theo từng đợt giao",
        ],
        "accounting_entry": (
            "Nợ TK 152/156/642 (giá chưa VAT), Nợ TK 1331 (thuế GTGT) / Có TK 331 → Khi thanh toán: Nợ TK 331 / Có TK 112."
        ),
        "keywords": ["nhieu hoa don cung ngay", "tach hoa don", "5 trieu", "cung nha cung cap"],
    },
    {
        "id": "pb-rent-individual",
        "domain": "Mua hàng & Chi phí",
        "title": "Thuê nhà, văn phòng hoặc kho bãi của cá nhân không có hóa đơn GTGT",
        "verdict": "ĐƯỢC TÍNH vào chi phí được trừ TNDN nếu có đủ Hợp đồng, chứng từ thanh toán và chứng từ nộp thuế thay (nếu thỏa thuận DN nộp thuế thay).",
        "doc_code": "40/2021/TT-BTC",
        "legal_excerpt": (
            "TT 40/2021/TT-BTC, TT 96/2015/TT-BTC & Luật 48/2024/QH15: Cá nhân cho thuê tài sản có tổng doanh thu cho thuê trong năm dương lịch trên ngưỡng chịu thuế "
            "(100 triệu/năm đến hết 2025; 200 triệu/năm từ 01/01/2026) phải nộp 5% thuế GTGT và 5% thuế TNCN. Doanh nghiệp thuê nhà có thể khai, nộp thuế thay nếu hợp đồng quy định."
        ),
        "explanation_template": (
            "Căn cứ Thông tư 96/2015/TT-BTC và Thông tư 40/2021/TT-BTC, khoản chi phí thuê văn phòng của cá nhân được tính vào chi phí được trừ khi tính thuế TNDN "
            "khi có đầy đủ Hợp đồng thuê nhà, chứng từ thanh toán tiền thuê và chứng từ nộp thuế thay (mẫu 01/TTS, nếu doanh nghiệp nộp thuế thay chủ nhà theo thỏa thuận hợp đồng)."
        ),
        "required_docs": [
            "Hợp đồng thuê nhà/văn phòng (ghi rõ giá thuê đã gồm hay chưa gồm thuế và bên nào nộp thuế)",
            "Bản sao CCCD 12 số của chủ nhà & giấy tờ chứng minh quyền sở hữu/cho thuê hợp pháp",
            "Chứng từ thanh toán tiền thuê nhà (nên chuyển khoản cho mọi khoản chi)",
            "Tờ khai 01/TTS và Giấy nộp tiền thuế GTGT (5%) + TNCN (5%) vào NSNN nếu doanh thu thuê vượt ngưỡng chịu thuế",
        ],
        "accounting_entry": (
            "• Trả tiền thuê nhiều kỳ: Nợ TK 242 / Có TK 112 → Hàng tháng phân bổ: Nợ TK 642 (hoặc 627/154) / Có TK 242.\n"
            "• Nếu DN nộp thuế thay (giá Net): Phần thuế nộp thay được tính vào chi phí được trừ (Nợ TK 642 / Có TK 3338 → Nợ TK 3338 / Có TK 112)."
        ),
        "keywords": ["thue nha", "thue van phong", "ca nhan", "01/tts", "khong co hoa don"],
    },
    {
        "id": "pb-buy-individual-no-inv",
        "domain": "Mua hàng & Chi phí",
        "title": "Mua nông sản, hàng hóa, đồ dùng trực tiếp của cá nhân không kinh doanh (không có hóa đơn)",
        "verdict": "ĐƯỢC TÍNH chi phí được trừ nếu lập Bảng kê thu mua hàng hóa, dịch vụ không có hóa đơn (Mẫu 01/TNDN) kèm chứng từ thanh toán.",
        "doc_code": "96/2015/TT-BTC",
        "legal_excerpt": (
            "Điểm 2.4 Khoản 2 Điều 4 Thông tư 96/2015/TT-BTC: Doanh nghiệp mua nông, lâm, thủy sản của người sản xuất trực tiếp bán ra; "
            "mua tài sản, dịch vụ của hộ/cá nhân không kinh doanh trực tiếp bán ra được lập Bảng kê Mẫu 01/TNDN do người đại diện theo pháp luật hoặc người được ủy quyền ký chịu trách nhiệm."
        ),
        "explanation_template": (
            "Căn cứ Điểm 2.4 Khoản 2 Điều 4 Thông tư 96/2015/TT-BTC, đối với hàng hóa/nông sản mua trực tiếp của người sản xuất hoặc cá nhân không kinh doanh không có hóa đơn, "
            "doanh nghiệp được lập Bảng kê 01/TNDN kèm chứng từ thanh toán để tính vào chi phí được trừ khi xác định thu nhập chịu thuế TNDN."
        ),
        "required_docs": [
            "Bảng kê thu mua hàng hóa, dịch vụ mua vào không có hóa đơn (Mẫu 01/TNDN) có chữ ký Giám đốc",
            "Bản sao CCCD 12 số và chữ ký xác nhận của người bán",
            "Phiếu chi tiền mặt hoặc Ủy nhiệm chi chuyển khoản thanh toán cho người bán",
            "Biên bản giao nhận hàng hóa / Phiếu nhập kho",
        ],
        "accounting_entry": (
            "Nợ TK 152 / 156 / 642 (giá mua thực tế) / Có TK 111 / 112 / 331."
        ),
        "keywords": ["bang ke 01/tndn", "mua cua ca nhan", "nong san", "khong co hoa don"],
    },
    {
        "id": "pb-welfare-entertainment",
        "domain": "Mua hàng & Chi phí",
        "title": "Chi tiếp khách, công tác phí, phúc lợi nhân viên & chi trang phục bằng tiền",
        "verdict": "ĐƯỢC TRỪ nếu có hóa đơn chứng từ hợp pháp, quy định trong Quy chế tài chính và nằm trong mức trần khống chế.",
        "doc_code": "96/2015/TT-BTC",
        "legal_excerpt": (
            "Điều 4 Thông tư 96/2015/TT-BTC: Chi trang phục bằng tiền tối đa 5 triệu đồng/người/năm (bằng hiện vật không khống chế nếu có hóa đơn); "
            "chi có tính chất phúc lợi trực tiếp cho người lao động tổng không quá 01 tháng lương bình quân thực tế thực hiện trong năm tính thuế."
        ),
        "explanation_template": (
            "Căn cứ Điều 4 Thông tư 96/2015/TT-BTC, chi trang phục bằng tiền được tính vào chi phí được trừ tối đa 5.000.000 đồng/người/năm; "
            "tổng chi phúc lợi trực tiếp cho người lao động không vượt quá 01 tháng lương bình quân thực tế trong năm và phải có đầy đủ hóa đơn, chứng từ thanh toán hợp lệ."
        ),
        "required_docs": [
            "Quy chế tài chính / Quy chế chi tiêu nội bộ có quy định rõ định mức công tác phí, tiếp khách, phúc lợi, trang phục",
            "Hóa đơn GTGT hợp pháp + Chứng từ thanh toán không dùng tiền mặt (nếu ≥ 5 triệu đồng)",
            "Đề xuất duyệt chi / Quyết định cử đi công tác / Danh sách nhân viên nhận phúc lợi có ký nhận",
        ],
        "accounting_entry": (
            "Nợ TK 641 / 642 (chi phí bán hàng / quản lý), Nợ TK 1331 (nếu đủ điều kiện) / Có TK 111 / 112 / 331. Phần vượt trần theo dõi loại ở chỉ tiêu B4 tờ khai 03/TNDN."
        ),
        "keywords": ["tiep khach", "cong tac phi", "phuc loi", "trang phuc", "5 trieu", "1 thang luong"],
    },
    {
        "id": "pb-invoice-error",
        "domain": "Bán hàng & Hóa đơn",
        "title": "Hóa đơn điện tử đã phát hành bị sai Mã số thuế, sai tên/địa chỉ hoặc sai số tiền",
        "verdict": "KHÔNG TỰ Ý XÓA HỦY tùy tiện; phân biệt lỗi không ảnh hưởng tiền (chỉ thông báo 04/SS) và lỗi ảnh hưởng MST/số tiền (lập HĐ điều chỉnh hoặc thay thế).",
        "doc_code": "70/2025/NĐ-CP",
        "legal_excerpt": (
            "Điều 19 Nghị định 123/2020/NĐ-CP (được sửa đổi bởi Nghị định 70/2025/NĐ-CP) & TT 32/2025/TT-BTC: "
            "• Sai tên, địa chỉ người mua nhưng đúng MST và các nội dung khác: thông báo cho người mua và gửi Mẫu 04/SS-HĐĐT cho cơ quan thuế (không phải lập lại hóa đơn).\n"
            "• Sai MST, sai số tiền, thuế suất, quy cách hàng hóa: hai bên lập Biên bản thỏa thuận rồi lập hóa đơn điện tử điều chỉnh hoặc hóa đơn thay thế."
        ),
        "explanation_template": (
            "Căn cứ Điều 19 Nghị định 123/2020/NĐ-CP (sửa đổi, bổ sung tại Nghị định 70/2025/NĐ-CP), đối với hóa đơn điện tử có sai sót về mã số thuế hoặc số tiền, "
            "hai bên cần ký Biên bản thỏa thuận ghi rõ nội dung sai sót, sau đó bên bán lập hóa đơn điện tử điều chỉnh (hoặc thay thế) theo đúng quy định."
        ),
        "required_docs": [
            "Hóa đơn điện tử gốc bị sai sót",
            "Biên bản thỏa thuận xử lý hóa đơn sai sót có chữ ký số/đóng dấu của 2 bên (tạo nhanh tại mục Biểu mẫu nội bộ trong app)",
            "Hóa đơn điện tử điều chỉnh / thay thế mới phát hành (hoặc Thông báo 04/SS-HĐĐT nếu chỉ sai tên/địa chỉ)",
        ],
        "accounting_entry": (
            "• Điều chỉnh giảm doanh thu: Nợ TK 521 (TT 99) hoặc TK 511 (TT 133), Nợ TK 33311 / Có TK 131.\n"
            "• Điều chỉnh tăng doanh thu: Nợ TK 131 / Có TK 511, Có TK 33311."
        ),
        "keywords": ["hoa don sai sot", "sai ma so thue", "sai ten", "dieu chinh hoa don", "thay the hoa don", "04/ss"],
    },
    {
        "id": "pb-invoice-timing",
        "domain": "Bán hàng & Hóa đơn",
        "title": "Thời điểm bắt buộc xuất hóa đơn bán hàng hóa và cung cấp dịch vụ",
        "verdict": "Bán hàng: thời điểm chuyển giao quyền sở hữu/sử dụng (không phân biệt đã thu tiền hay chưa). Dịch vụ: thời điểm hoàn thành hoặc thời điểm thu tiền trước.",
        "doc_code": "70/2025/NĐ-CP",
        "legal_excerpt": (
            "Điều 9 Nghị định 123/2020/NĐ-CP (sửa đổi bởi Khoản 4 Điều 9 Nghị định 70/2025/NĐ-CP): "
            "Thời điểm lập hóa đơn bán hàng là thời điểm chuyển giao quyền sở hữu hoặc quyền sử dụng hàng hóa cho người mua; "
            "dịch vụ là thời điểm hoàn thành việc cung cấp dịch vụ hoặc thời điểm thu tiền trước (trừ tiền đặt cọc/tạm ứng đảm bảo thực hiện hợp đồng dịch vụ kế toán, kiểm toán, tư vấn...)."
        ),
        "explanation_template": (
            "Căn cứ Điều 9 Nghị định 123/2020/NĐ-CP (được sửa đổi bởi Nghị định 70/2025/NĐ-CP), hóa đơn bán hàng phải lập đúng ngày bàn giao hàng hóa, "
            "hóa đơn dịch vụ lập đúng ngày nghiệm thu hoàn thành hoặc ngày thu tiền trước. Xuất hóa đơn lùi/trễ ngày so với biên bản bàn giao sẽ bị xử phạt hành vi lập hóa đơn không đúng thời điểm theo Nghị định 125/2020/NĐ-CP."
        ),
        "required_docs": [
            "Hợp đồng kinh tế / Đơn đặt hàng",
            "Biên bản bàn giao hàng hóa / Phiếu xuất kho / Biên bản nghiệm thu hoàn thành dịch vụ (ngày khớp với ngày hóa đơn)",
            "Hóa đơn điện tử đã cấp mã cơ quan thuế",
        ],
        "accounting_entry": (
            "Ghi nhận doanh thu: Nợ TK 131 / 112 / Có TK 511, Có TK 33311. Đồng thời ghi nhận giá vốn: Nợ TK 632 / Có TK 155 / 156 / 154."
        ),
        "keywords": ["thoi diem xuat hoa don", "sai thoi diem", "nghiem thu", "thu tien truoc", "dat coc"],
    },
    {
        "id": "pb-gift-goods",
        "domain": "Bán hàng & Hóa đơn",
        "title": "Hàng hóa cho, biếu, tặng khách hàng hoặc nhân viên có phải xuất hóa đơn không?",
        "verdict": "BẮT BUỘC phải xuất hóa đơn GTGT và tính thuế GTGT đầu ra như bán hàng thông thường (trừ hàng khuyến mại đã đăng ký hợp lệ với Sở Công Thương).",
        "doc_code": "70/2025/NĐ-CP",
        "legal_excerpt": (
            "Khoản 1 Điều 4 Nghị định 123/2020/NĐ-CP (sửa bởi NĐ 70/2025) & Luật Thuế GTGT 48/2024: "
            "Khi bán hàng hóa, cung cấp dịch vụ, bao gồm cả các trường hợp dùng để khuyến mại, quảng cáo, hàng mẫu, cho, biếu, tặng, trao đổi, trả thay lương cho người lao động, người bán phải lập hóa đơn."
        ),
        "explanation_template": (
            "Căn cứ Nghị định 123/2020/NĐ-CP (sửa đổi bởi Nghị định 70/2025/NĐ-CP), hàng hóa dùng để cho, biếu, tặng khách hàng hoặc nhân viên bắt buộc phải lập hóa đơn GTGT "
            "và kê khai thuế GTGT đầu ra theo giá tính thuế của hàng hóa cùng loại hoặc tương đương tại thời điểm phát sinh."
        ),
        "required_docs": [
            "Chương trình / Quyết định tặng quà khách hàng hoặc nhân viên (phục vụ SXKD)",
            "Hóa đơn GTGT đầu vào mua quà tặng + Chứng từ thanh toán không dùng tiền mặt (nếu ≥ 5 triệu)",
            "Hóa đơn GTGT đầu ra xuất biếu tặng + Danh sách người nhận quà",
        ],
        "accounting_entry": (
            "Nợ TK 641 / 642 (giá vốn hàng tặng + thuế GTGT đầu ra nếu DN chịu) / Có TK 156 (giá vốn), Có TK 33311 (thuế GTGT đầu ra)."
        ),
        "keywords": ["cho bieu tang", "qua tang", "khuyen mai", "xuat hoa don qua tang"],
    },
    {
        "id": "pb-bhxh-director",
        "domain": "Lương, TNCN & BHXH",
        "title": "Giám đốc / Người quản lý doanh nghiệp không hưởng lương có phải đóng BHXH bắt buộc không?",
        "verdict": "BẮT BUỘC đóng BHXH từ ngày 01/07/2025 theo Luật Bảo hiểm xã hội 41/2024/QH15.",
        "doc_code": "41/2024/QH15",
        "legal_excerpt": (
            "Khoản 1 Điều 2 & Khoản 4 Điều 33 Luật BHXH số 41/2024/QH15 (hiệu lực 01/07/2025): "
            "Người quản lý doanh nghiệp, kiểm soát viên, người đại diện phần vốn nhà nước/doanh nghiệp không hưởng tiền lương thuộc đối tượng tham gia BHXH bắt buộc. "
            "Mức đóng gồm 3% vào quỹ ốm đau thai sản và 22% vào quỹ hưu trí tử tuất (tổng 25%) trên mức tiền lương do đối tượng tự lựa chọn làm căn cứ đóng."
        ),
        "explanation_template": (
            "Căn cứ Khoản 1 Điều 2 và Khoản 4 Điều 33 Luật Bảo hiểm xã hội số 41/2024/QH15 (có hiệu lực từ 01/07/2025), "
            "Giám đốc / người quản lý doanh nghiệp không hưởng tiền lương nay thuộc diện bắt buộc tham gia BHXH (tổng tỷ lệ đóng 25% trên mức căn cứ đóng lựa chọn). "
            "Đề nghị đơn vị rà soát và thực hiện đăng ký tham gia BHXH theo đúng quy định."
        ),
        "required_docs": [
            "Quyết định bổ nhiệm Giám đốc / Biên bản họp HĐTV hoặc HĐQT ghi rõ không hưởng lương",
            "Tờ khai tham gia BHXH (Mẫu TK1-TS) và hồ sơ báo tăng gửi cơ quan BHXH",
            "Chứng từ nộp tiền BHXH định kỳ hàng tháng/quý",
        ],
        "accounting_entry": (
            "Trường hợp Giám đốc tự nộp qua công ty (thu hộ, chi hộ): Thu tiền Nợ TK 111/112 / Có TK 3388 → Khi nộp BHXH: Nợ TK 3388 / Có TK 112."
        ),
        "keywords": ["giam doc khong huong luong", "nguoi quan ly", "bhxh bat buoc", "41/2024", "25%"],
    },
    {
        "id": "pb-pit-10pct",
        "domain": "Lương, TNCN & BHXH",
        "title": "Chi trả lương thử việc, cộng tác viên hoặc lao động thời vụ từ 2 triệu đồng/lần trở lên",
        "verdict": "PHẢI KHẤU TRỪ 10% thuế TNCN trước khi trả thu nhập (trừ khi cá nhân đủ điều kiện và làm Cam kết Mẫu 08/CK-TNCN).",
        "doc_code": "111/2013/TT-BTC",
        "legal_excerpt": (
            "Điểm i Khoản 1 Điều 25 Thông tư 111/2013/TT-BTC: Các tổ chức trả tiền công, tiền thù lao, tiền chi khác cho cá nhân cư trú không ký HĐLĐ "
            "hoặc ký HĐLĐ dưới 03 tháng có tổng mức trả thu nhập từ 2.000.000 đồng/lần trở lên phải khấu trừ thuế theo mức 10% trên thu nhập trước khi trả."
        ),
        "explanation_template": (
            "Căn cứ Điểm i Khoản 1 Điều 25 Thông tư 111/2013/TT-BTC, khi chi trả thu nhập từ 2.000.000 đồng/lần trở lên cho cá nhân không ký hợp đồng lao động "
            "hoặc hợp đồng dưới 3 tháng (kể cả thử việc riêng lẻ), doanh nghiệp bắt buộc khấu trừ 10% thuế TNCN, trừ trường hợp cá nhân đã có mã số thuế/CCCD 12 số, "
            "chỉ có thu nhập duy nhất tại 1 nơi và ký Cam kết Mẫu 08/CK-TNCN ước tính tổng thu nhập năm chưa đến mức chịu thuế."
        ),
        "required_docs": [
            "Hợp đồng dịch vụ / Hợp đồng thời vụ / Hợp đồng thử việc & Biên bản nghiệm thu công việc",
            "Bản sao CCCD 12 số của cá nhân (đồng bộ theo TT 86/2024)",
            "Cam kết Mẫu 08/CK-TNCN (nếu không khấu trừ 10%) HOẶC Chứng từ khấu trừ thuế TNCN điện tử theo TT 32/2025 (nếu có khấu trừ 10%)",
        ],
        "accounting_entry": (
            "Nợ TK 642/641/154 (tổng thù lao) / Có TK 3335 (10% thuế TNCN khấu trừ), Có TK 111/112 (90% thực trả)."
        ),
        "keywords": ["thu viec", "cong tac vien", "thoi vu", "vang lai", "2 trieu", "10%", "cam ket 08"],
    },
    {
        "id": "pb-pit-allowances",
        "domain": "Lương, TNCN & BHXH",
        "title": "Các khoản phụ cấp (ăn ca, điện thoại, xăng xe, làm thêm giờ) có được miễn thuế TNCN không?",
        "verdict": "ĐƯỢC MIỄN thuế TNCN nếu đúng loại quy định tại TT 111/2013 và được ghi cụ thể trong Hợp đồng lao động / Quy chế lương thưởng.",
        "doc_code": "111/2013/TT-BTC",
        "legal_excerpt": (
            "Khoản 2 Điều 2 Thông tư 111/2013/TT-BTC: Các khoản phụ cấp ăn giữa ca, điện thoại, công tác phí, trang phục (theo định mức quy định) "
            "và phần tiền lương làm việc ban đêm, làm thêm giờ được trả cao hơn so với tiền lương làm việc ban ngày, làm việc trong giờ không tính vào thu nhập chịu thuế TNCN."
        ),
        "explanation_template": (
            "Căn cứ Khoản 2 Điều 2 Thông tư 111/2013/TT-BTC, các khoản phụ cấp ăn ca, khoán chi điện thoại, công tác phí theo đúng định mức trong Quy chế nội bộ "
            "và phần chênh lệch lương làm thêm giờ (phần vượt trên 100%) được miễn tính vào thu nhập chịu thuế TNCN của người lao động."
        ),
        "required_docs": [
            "Hợp đồng lao động & Quy chế lương thưởng quy định rõ mức phụ cấp ăn ca, điện thoại, công tác phí",
            "Bảng chấm công theo dõi tách riêng số giờ làm việc bình thường và số giờ làm thêm",
            "Bảng thanh toán tiền lương tách rõ cột thu nhập chịu thuế và thu nhập miễn thuế",
        ],
        "accounting_entry": (
            "Hạch toán chung vào chi phí lương: Nợ TK 622/627/641/642 (TT 99) hoặc 154/642 (TT 133) / Có TK 334 → Khi trả: Nợ TK 334 / Có TK 112."
        ),
        "keywords": ["phu cap an ca", "dien thoai", "lam them gio", "mien thue tncn", "111/2013"],
    },
    {
        "id": "pb-tscd-30m",
        "domain": "TSCĐ & Dự phòng",
        "title": "Mua máy móc, laptop, thiết bị trên hay dưới 30 triệu đồng (Phân biệt TSCĐ và CCDC)",
        "verdict": "Nguyên giá ≥ 30 triệu & dùng > 1 năm → ghi nhận Tài sản cố định (trích khấu hao theo khung TT 45/2013). Dưới 30 triệu → CCDC phân bổ tối đa 3 năm.",
        "doc_code": "45/2013/TT-BTC",
        "legal_excerpt": (
            "Điều 3 Thông tư 45/2013/TT-BTC: Tư liệu lao động là tài sản cố định hữu hình phải đồng thời thỏa mãn 3 tiêu chuẩn: "
            "chắc chắn thu được lợi ích kinh tế trong tương lai, có thời gian sử dụng trên 1 năm và nguyên giá từ 30.000.000 đồng trở lên."
        ),
        "explanation_template": (
            "Căn cứ Điều 3 Thông tư 45/2013/TT-BTC, tài sản có nguyên giá từ 30.000.000 đồng trở lên và thời gian sử dụng trên 1 năm phải ghi nhận là Tài sản cố định "
            "và trích khấu hao theo khung thời gian tại Phụ lục I. Tài sản dưới 30.000.000 đồng hạch toán là Công cụ dụng cụ (TK 242) và phân bổ tối đa không quá 3 năm."
        ),
        "required_docs": [
            "Hóa đơn GTGT hợp pháp + Chứng từ thanh toán không dùng tiền mặt (vì ≥ 5 triệu)",
            "Biên bản giao nhận, lắp đặt, đưa TSCĐ/CCDC vào sử dụng",
            "Thẻ TSCĐ & Bảng đăng ký phương pháp khấu hao gửi cơ quan thuế",
        ],
        "accounting_entry": (
            "• Nếu là TSCĐ (≥ 30tr): Nợ TK 211, Nợ TK 1332 / Có TK 112/331 → Hàng tháng khấu hao: Nợ TK 627/641/642 / Có TK 214.\n"
            "• Nếu là CCDC (< 30tr): Nợ TK 242, Nợ TK 1331 / Có TK 112/331 → Phân bổ định kỳ: Nợ TK 627/641/642 / Có TK 242."
        ),
        "keywords": ["tscd", "ccdc", "30 trieu", "khau hao", "mua laptop", "may moc", "45/2013"],
    },
    {
        "id": "pb-bad-debt",
        "domain": "TSCĐ & Dự phòng",
        "title": "Công nợ khách hàng quá hạn khó đòi cuối năm — Điều kiện trích lập dự phòng được trừ thuế",
        "verdict": "ĐƯỢC TRÍCH LẬP theo 4 mức tuổi nợ (30% / 50% / 70% / 100%) tại thời điểm lập BCTC năm nếu có đủ hồ sơ chứng minh nợ quá hạn.",
        "doc_code": "48/2019/TT-BTC",
        "legal_excerpt": (
            "Điều 6 Thông tư 48/2019/TT-BTC: Mức trích lập dự phòng nợ phải thu quá hạn thanh toán gồm: "
            "30% (quá hạn từ 6 tháng đến dưới 1 năm), 50% (từ 1 năm đến dưới 2 năm), 70% (từ 2 năm đến dưới 3 năm), 100% (từ 3 năm trở lên)."
        ),
        "explanation_template": (
            "Căn cứ Điều 6 Thông tư 48/2019/TT-BTC, tại thời điểm lập Báo cáo tài chính năm, doanh nghiệp được trích lập dự phòng nợ phải thu khó đòi "
            "theo các mức 30%, 50%, 70%, 100% tương ứng tuổi nợ quá hạn nếu có đủ hợp đồng gốc, hóa đơn và biên bản đối chiếu công nợ hoặc chứng từ đòi nợ hợp pháp."
        ),
        "required_docs": [
            "Hợp đồng kinh tế gốc, Biên bản giao hàng & Hóa đơn bán hàng",
            "Biên bản đối chiếu công nợ định kỳ hoặc văn bản đôn đốc đòi nợ / đơn khởi kiện",
            "Bảng tính chi tiết tuổi nợ quá hạn & Biên bản họp Hội đồng xử lý dự phòng tại ngày 31/12",
        ],
        "accounting_entry": (
            "• Trích lập thêm cuối năm: Nợ TK 642 / Có TK 2293.\n"
            "• Hoàn nhập (nếu số phải trích năm nay nhỏ hơn số dư đã trích): Nợ TK 2293 / Có TK 642."
        ),
        "keywords": ["no kho doi", "du phong", "cong no qua han", "48/2019", "2293"],
    },
    {
        "id": "pb-fct-ads",
        "domain": "Vốn, Vay & Nước ngoài",
        "title": "Chạy quảng cáo Facebook, Google, TikTok hoặc mua phần mềm SaaS nước ngoài",
        "verdict": "PHẢI kiểm tra nhà cung cấp đã tự đăng ký thuế tại VN chưa; nếu chưa thì doanh nghiệp VN BẮT BUỘC khấu trừ & nộp thuế Nhà thầu (mẫu 01/NTNN).",
        "doc_code": "103/2014/TT-BTC",
        "legal_excerpt": (
            "Thông tư 103/2014/TT-BTC & TT 80/2021/TT-BTC: Doanh nghiệp Việt Nam mua dịch vụ quảng cáo trực tuyến, phần mềm, bản quyền từ tổ chức nước ngoài "
            "không tự khai nộp thuế tại Việt Nam phải thực hiện khấu trừ, khai và nộp thuế GTGT (thường 5%) và thuế TNDN (thường 5% hoặc 10% bản quyền) thay cho nhà thầu nước ngoài."
        ),
        "explanation_template": (
            "Căn cứ Thông tư 103/2014/TT-BTC, đối với khoản chi mua dịch vụ/phần mềm từ nhà cung cấp nước ngoài không tự kê khai thuế tại Việt Nam, "
            "doanh nghiệp cần quy đổi giá Net sang Gross, kê khai và nộp thuế nhà thầu (Mẫu 01/NTNN) trước khi tính vào chi phí được trừ TNDN và khấu trừ thuế GTGT đầu vào."
        ),
        "required_docs": [
            "Hợp đồng / Điều khoản dịch vụ & Invoice (hóa đơn thương mại) của nhà cung cấp nước ngoài",
            "Chứng từ thanh toán qua ngân hàng / thẻ doanh nghiệp (không dùng tiền mặt)",
            "Tờ khai thuế Nhà thầu Mẫu 01/NTNN & Giấy nộp tiền thuế GTGT + TNDN nhà thầu vào NSNN",
            "Bằng chứng chiến dịch quảng cáo / phần mềm phục vụ hoạt động SXKD của công ty",
        ],
        "accounting_entry": (
            "Ghi nhận chi phí + TNDN nhà thầu (giá Net): Nợ TK 641/642 / Có TK 331, Có TK 3338.\n"
            "Khi nộp thuế GTGT nhà thầu (được khấu trừ): Nợ TK 1331 / Có TK 33312 → Nộp tiền: Nợ TK 33312, 3338 / Có TK 112."
        ),
        "keywords": ["quang cao facebook", "google ads", "tiktok", "saas", "thue nha thau", "01/ntnn", "103/2014"],
    },
    {
        "id": "pb-bank-loan-nd20",
        "domain": "Vốn, Vay & Nước ngoài",
        "title": "Doanh nghiệp vay vốn ngân hàng thương mại có còn bị khống chế lãi vay 30% EBITDA không?",
        "verdict": "KHÔNG CÒN bị coi là quan hệ liên kết nếu ngân hàng cho vay không tham gia điều hành, kiểm soát hay góp vốn (áp dụng ngay từ kỳ TNDN 2024).",
        "doc_code": "20/2025/NĐ-CP",
        "legal_excerpt": (
            "Điểm d Khoản 2 Điều 5 Nghị định 132/2020/NĐ-CP (được sửa đổi bởi Nghị định 20/2025/NĐ-CP): "
            "Loại trừ quan hệ liên kết đối với trường hợp bên bảo lãnh hoặc cho vay là tổ chức kinh tế hoạt động theo Luật Các tổ chức tín dụng "
            "không tham gia trực tiếp, gián tiếp điều hành, kiểm soát, góp vốn, đầu tư vào doanh nghiệp đi vay."
        ),
        "explanation_template": (
            "Căn cứ Nghị định 20/2025/NĐ-CP sửa đổi Điểm d Khoản 2 Điều 5 Nghị định 132/2020/NĐ-CP (áp dụng từ kỳ tính thuế TNDN năm 2024), "
            "doanh nghiệp chỉ phát sinh vay vốn tại ngân hàng thương mại thông thường và không có giao dịch liên kết khác sẽ KHÔNG bị coi là có quan hệ liên kết "
            "và không bị áp trần khống chế chi phí lãi vay 30% EBITDA."
        ),
        "required_docs": [
            "Hợp đồng tín dụng với ngân hàng thương mại & Chứng từ giải ngân phục vụ SXKD",
            "Bảng rà soát xác nhận không có quan hệ liên kết khác (như vay giám đốc ≥ 10% vốn góp, công ty mẹ/con)",
            "Bảng theo dõi phần chi phí lãi vay chưa được trừ từ kỳ trước (nếu có) để xử lý phân bổ theo NĐ 20/2025",
        ],
        "accounting_entry": (
            "Hạch toán chi phí lãi vay hợp lệ: Nợ TK 635 / Có TK 112 / 335."
        ),
        "keywords": ["vay ngan hang", "giao dich lien ket", "ebitda", "30%", "20/2025", "lai vay"],
    },
    {
        "id": "pb-unpaid-capital",
        "domain": "Vốn, Vay & Nước ngoài",
        "title": "Công ty chưa góp đủ vốn điều lệ trong 90 ngày nhưng có phát sinh vay vốn & chi phí lãi vay",
        "verdict": "RỦI RO CAO: Phần chi phí lãi vay tương ứng với số vốn điều lệ còn thiếu sẽ BỊ LOẠI khỏi chi phí được trừ khi tính thuế TNDN.",
        "doc_code": "59/2020/QH15",
        "legal_excerpt": (
            "Luật Doanh nghiệp 59/2020/QH15 & Điểm 2.18 Điều 4 Thông tư 96/2015/TT-BTC: "
            "Thành viên/cổ đông phải góp đủ vốn điều lệ trong thời hạn 90 ngày kể từ ngày cấp ĐKDN. "
            "Chi trả lãi tiền vay tương ứng với phần vốn điều lệ đã đăng ký còn thiếu theo tiến độ góp vốn ghi trong Điều lệ không được tính vào chi phí được trừ."
        ),
        "explanation_template": (
            "Căn cứ Luật Doanh nghiệp 59/2020/QH15 và Thông tư 96/2015/TT-BTC, nếu doanh nghiệp chưa góp đủ vốn điều lệ theo hạn 90 ngày mà phát sinh đi vay, "
            "phần chi phí lãi vay tương ứng với số vốn góp thiếu sẽ bị loại khi quyết toán thuế TNDN. Đề nghị hoàn tất góp vốn (bằng chuyển khoản đối với tổ chức) hoặc làm thủ tục điều chỉnh giảm vốn điều lệ."
        ),
        "required_docs": [
            "Giấy chứng nhận đăng ký doanh nghiệp & Điều lệ công ty",
            "Chứng từ góp vốn (Ủy nhiệm chi ngân hàng đối với thành viên là tổ chức; Phiếu thu/Chuyển khoản với cá nhân)",
            "Giấy chứng nhận phần vốn góp / Sổ đăng ký thành viên hoặc cổ đông",
        ],
        "accounting_entry": (
            "Khi nhận góp vốn: Nợ TK 111 / 112 / Có TK 4111. Phần lãi vay tương ứng vốn góp thiếu vẫn ghi Nợ TK 635 nhưng phải loại ở chỉ tiêu B4 tờ khai 03/TNDN."
        ),
        "keywords": ["von dieu le", "gop von thieu", "90 ngay", "lai vay bi loai", "59/2020"],
    },
]


def search_playbooks(query: str, domain: str = "Tất cả phần hành") -> list[dict[str, Any]]:
    q_norm = strip_accents(query)
    tokens = tokenize_query(query)
    results = []
    for pb in DAILY_PLAYBOOKS:
        if domain != "Tất cả phần hành" and pb["domain"] != domain:
            continue
        if q_norm:
            blob = strip_accents(
                " ".join(
                    [
                        pb["title"],
                        pb["verdict"],
                        pb["doc_code"],
                        pb["legal_excerpt"],
                        pb["accounting_entry"],
                        *pb.get("required_docs", []),
                        *pb.get("keywords", []),
                    ]
                )
            )
            if q_norm not in blob and (tokens and not all(tok in blob for tok in tokens)):
                continue
        results.append(pb)
    return results


def match_playbooks_ranked(query: str, limit: int = 1, min_score: int = 8) -> list[dict[str, Any]]:
    """Xếp hạng tình huống trong DAILY_PLAYBOOKS cho câu hỏi ngôn ngữ tự nhiên (hỗ trợ không dấu, có dấu câu)."""
    q_norm = strip_accents(query)
    tokens = tokenize_query(query)
    if not tokens:
        return []

    scored: list[tuple[int, dict[str, Any]]] = []
    for pb in DAILY_PLAYBOOKS:
        score = 0
        code_norm = strip_accents(pb.get("doc_code", ""))
        title_norm = strip_accents(pb.get("title", ""))
        verdict_norm = strip_accents(pb.get("verdict", ""))
        excerpt_norm = strip_accents(pb.get("legal_excerpt", ""))
        entry_norm = strip_accents(pb.get("accounting_entry", ""))
        kw_norms = [strip_accents(k) for k in (pb.get("keywords") or []) if strip_accents(k)]

        if code_norm and code_norm in q_norm:
            score += 14
        for kw in kw_norms:
            if kw in q_norm:
                score += 6

        for tok in tokens:
            if tok in code_norm:
                score += 5
            if tok in title_norm:
                score += 3
            if tok in verdict_norm:
                score += 2
            if tok in excerpt_norm or tok in entry_norm:
                score += 1

        if score >= min_score:
            scored.append((score, pb))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [pb for _, pb in scored[:limit]]
