import html
import io
import zipfile
from datetime import date
from typing import Any

DOCUMENT_LINEAGES: list[dict[str, Any]] = [
    {
        "domain": "Đầu tư & Kinh doanh Hạ tầng KCN (Gilimex Bắc Ninh)",
        "chain": [
            {"level": "Đất đai & Tiền thuê đất", "code": "31/2024/QH15 & NĐ 103/2024", "note": "Thuê đất trả 1 lần/hàng năm, khấu trừ GPMB, miễn tiền thuê đất XDCB"},
            {"level": "Quản lý KCN", "code": "35/2022/NĐ-CP", "note": "Nghĩa vụ hạ tầng kỹ thuật & báo cáo Ban Quản lý các KCN tỉnh Bắc Ninh"},
            {"level": "Đầu tư & Môi trường", "code": "61/2020, NĐ 29/2021 & Luật 72/2020", "note": "Báo cáo dự án hàng quý (A.I.11g), GSĐGĐT (10/02, 10/07) & BVMT (15/01)"},
            {"level": "Kế toán Doanh thu KCN", "code": "99/2025/TT-BTC (TK 3387 & TK 243)", "note": "Phân bổ dần tiền thuê đất nhận trước & ghi nhận thuế TNDN hoãn lại"},
        ],
    },
    {
        "domain": "Chế độ kế toán doanh nghiệp",
        "chain": [
            {"level": "Luật gốc", "code": "88/2015/QH13 & 56/2024/QH15", "note": "Luật Kế toán (sửa đổi bởi Luật 56/2024)"},
            {"level": "Thông tư cũ", "code": "200/2014/TT-BTC", "note": "Hết hiệu lực cho năm tài chính từ 01/01/2026"},
            {"level": "Thông tư thay thế", "code": "99/2025/TT-BTC", "note": "Áp dụng từ 01/01/2026 (bổ sung TK 215, 82112, Quy chế nội bộ)"},
        ],
    },
    {
        "domain": "Thuế Giá trị gia tăng (GTGT)",
        "chain": [
            {"level": "Luật gốc", "code": "48/2024/QH15", "note": "Luật Thuế GTGT 2024 (hiệu lực 01/07/2025)"},
            {"level": "Nghị định hướng dẫn", "code": "181/2025/NĐ-CP", "note": "Điều 26 hạ ngưỡng không dùng tiền mặt xuống 5 triệu đồng"},
            {"level": "Thông tư hướng dẫn", "code": "69/2025/TT-BTC", "note": "Phụ lục III hướng dẫn hồ sơ hoàn thuế suất 5%"},
        ],
    },
    {
        "domain": "Hóa đơn & Chứng từ điện tử",
        "chain": [
            {"level": "Nghị định nền", "code": "123/2020/NĐ-CP", "note": "Khung pháp lý hóa đơn điện tử"},
            {"level": "Nghị định sửa đổi", "code": "70/2025/NĐ-CP", "note": "Sửa 40/61 điều NĐ 123 (hiệu lực 01/06/2025)"},
            {"level": "Thông tư thay thế", "code": "32/2025/TT-BTC", "note": "Thay thế TT 78/2021; cập nhật ký hiệu mẫu biểu HĐĐT & chứng từ khấu trừ TNCN mới"},
        ],
    },
    {
        "domain": "Thuế TNDN & Giao dịch liên kết",
        "chain": [
            {"level": "Luật gốc", "code": "67/2025/QH15", "note": "Luật Thuế TNDN 2025 (thuế suất SME 15% / 17% / 20%)"},
            {"level": "Nghị định GDLK", "code": "132/2020/NĐ-CP", "note": "Quản lý thuế đối với doanh nghiệp có giao dịch liên kết"},
            {"level": "Nghị định sửa đổi", "code": "20/2025/NĐ-CP", "note": "Loại trừ vay ngân hàng thương mại khỏi quan hệ liên kết (áp dụng từ kỳ 2024)"},
        ],
    },
    {
        "domain": "Quản lý thuế & Đăng ký thuế",
        "chain": [
            {"level": "Luật sửa đổi", "code": "56/2024/QH15", "note": "Sửa đổi Luật Quản lý thuế 38/2019 và 8 luật tài chính"},
            {"level": "Hướng dẫn QLT", "code": "80/2021/TT-BTC", "note": "Hệ thống mẫu biểu tờ khai thuế, phân bổ thuế khác tỉnh & hoàn thuế"},
            {"level": "Đăng ký thuế", "code": "86/2024/TT-BTC", "note": "Dùng số định danh cá nhân 12 số thay MST cá nhân từ 01/07/2025"},
        ],
    },
    {
        "domain": "Bảo hiểm xã hội & Tiền lương",
        "chain": [
            {"level": "Bộ luật nền", "code": "45/2019/QH14 & NĐ 145/2020", "note": "HĐLĐ, làm thêm giờ, báo cáo lao động 05/06 & 05/12"},
            {"level": "Lương tối thiểu", "code": "74/2024/NĐ-CP", "note": "Sàn đóng BHXH & trần đóng BHTN theo 4 vùng"},
            {"level": "Luật BHXH mới", "code": "41/2024/QH15", "note": "Mở rộng BHXH bắt buộc (Giám đốc không hưởng lương, chủ hộ KD, part-time)"},
            {"level": "Công đoàn", "code": "50/2024/QH15 & NĐ 191/2013", "note": "Kinh phí Công đoàn 2% quỹ lương đóng BHXH"},
        ],
    },
    {
        "domain": "Khấu hao TSCĐ, Dự phòng & Xử phạt Kế toán",
        "chain": [
            {"level": "Khấu hao TSCĐ", "code": "45/2013/TT-BTC", "note": "Nguyên giá ≥ 30 triệu & khung thời gian khấu hao Phụ lục I"},
            {"level": "Dự phòng", "code": "48/2019 & TT 24/2022/TT-BTC", "note": "Trích lập dự phòng hàng tồn kho, nợ khó đòi, bảo hành"},
            {"level": "Xử phạt kế toán", "code": "41/2018/NĐ-CP", "note": "Phạt chậm nộp BCTC, không kiểm toán bắt buộc (khác NĐ 125 về thuế)"},
        ],
    },
    {
        "domain": "Chính sách SME, Doanh nghiệp & Miễn giảm 2025–2026",
        "chain": [
            {"level": "Luật Doanh nghiệp", "code": "59/2020/QH15", "note": "Góp đủ vốn điều lệ trong 90 ngày, điều kiện chia lợi nhuận"},
            {"level": "Quản lý thuế", "code": "126/2020 & NĐ 91/2022/NĐ-CP", "note": "Tạm nộp TNDN 4 quý ≥ 80%, tiêu chí khai tháng/quý mốc 50 tỷ"},
            {"level": "Chính sách mới", "code": "198/2025/QH15", "note": "Miễn TNDN 3 năm cho SME mới thành lập & chấm dứt thu, nộp lệ phí môn bài từ 01/01/2026"},
        ],
    },
]


def generate_internal_template(template_key: str, profile: dict[str, Any]) -> tuple[str, str]:
    """Sinh văn bản/biểu mẫu nội bộ tự điền thông tin doanh nghiệp. Trả về (filename, markdown_text)."""
    company = profile.get("companyName", "CÔNG TY")
    today_str = date.today().strftime("%d/%m/%Y")

    if template_key == "vat_5m_notice":
        filename = "ThongBao_ChuyenKhoan_5Trieu_ND181.md"
        content = f"""# THÔNG BÁO NỘI BỘ
**Về việc áp dụng điều kiện thanh toán không dùng tiền mặt đối với hóa đơn mua vào từ 5 triệu đồng trở lên**

- **Đơn vị ban hành:** {company}
- **Ngày ban hành:** {today_str}
- **Căn cứ pháp lý:** Luật Thuế GTGT số 48/2024/QH15 và Điều 26 Nghị định số 181/2025/NĐ-CP (hiệu lực từ 01/07/2025).

---

## 1. Phạm vi áp dụng
Áp dụng đối với toàn bộ các phòng ban, bộ phận mua hàng, hành chính và cán bộ nhân viên có phát sinh đề nghị thanh toán/tạm ứng chi phí mua hàng hóa, dịch vụ cho {company}.

## 2. Quy định bắt buộc về chứng từ thanh toán
1. Mọi hóa đơn mua hàng hóa, dịch vụ có tổng giá trị thanh toán **từ 5.000.000 đồng trở lên (đã bao gồm thuế GTGT)** bắt buộc phải thanh toán **không dùng tiền mặt** (chuyển khoản từ tài khoản công ty, thẻ doanh nghiệp hoặc phương thức bù trừ công nợ có biên bản xác nhận).
2. Trường hợp mua hàng hóa, dịch vụ **nhiều lần trong cùng một ngày của cùng một nhà cung cấp** có tổng giá trị cộng gộp **từ 5.000.000 đồng trở lên** cũng bắt buộc thực hiện thanh toán không dùng tiền mặt.
3. **Nghiêm cấm** việc nhân viên mang tiền mặt ra ngân hàng nộp trực tiếp vào tài khoản của bên bán (chứng từ nộp tiền mặt vào tài khoản bên bán không được chấp nhận theo Khoản 1 Điều 26 NĐ 181/2025/NĐ-CP).

## 3. Trách nhiệm thực hiện
- Bộ phận Mua hàng thông báo trước quy định này tới nhà cung cấp khi đặt hàng.
- Phòng Kế toán có quyền từ chối thanh toán hoặc yêu cầu hoàn thiện chứng từ nếu hồ sơ không đáp ứng điều kiện trên.

**ĐẠI DIỆN BAN GIÁM ĐỐC**  
*(Ký, ghi rõ họ tên và đóng dấu)*
"""
        return filename, content

    if template_key == "tt99_policy":
        filename = "Khung_QuyChe_HachToan_KSNB_TT99.md"
        content = f"""# KHUNG QUY CHẾ QUẢN TRỊ NỘI BỘ & HẠCH TOÁN KẾ TOÁN
- **Đơn vị:** {company}
- **Ngày lập dự thảo:** {today_str}
- **Căn cứ:** Khoản 2 Điều 3 Thông tư 99/2025/TT-BTC hướng dẫn Chế độ kế toán doanh nghiệp (áp dụng từ năm tài chính 01/01/2026).

---

## Điều 1. Mục tiêu và Phạm vi
Quy chế này phân định rõ quyền hạn, nghĩa vụ và trách nhiệm của từng bộ phận trong việc lập, luân chuyển, phê duyệt chứng từ và ghi nhận nghiệp vụ kinh tế phát sinh tại {company}.

## Điều 2. Hệ thống tài khoản và chứng từ áp dụng
1. Đơn vị áp dụng hệ thống tài khoản theo Thông tư 99/2025/TT-BTC (cập nhật TK 215 — Tài sản sinh học nếu có, TK chi tiết 82112 và các chỉ tiêu BCTC mới mã số 124, 125, 126, 134).
2. Mọi trường hợp mở thêm tài khoản cấp 2/3 hoặc tùy chỉnh biểu mẫu chứng từ nội bộ phải được Kế toán trưởng trình Giám đốc phê duyệt bằng văn bản đính kèm Phụ lục của Quy chế này.

## Điều 3. Quy trình Kiểm soát nội bộ trọng yếu
- **Chu trình Mua hàng – Thanh toán:** Đề nghị mua hàng → Phê duyệt → Hóa đơn hợp lệ → Kiểm tra điều kiện thanh toán không dùng tiền mặt (≥ 5 triệu đồng) → Kế toán trưởng kiểm soát → Giám đốc duyệt chi.
- **Chu trình Bán hàng – Doanh thu:** Hợp đồng/Đơn hàng → Biên bản bàn giao/nghiệm thu → Xuất HĐĐT đúng thời điểm theo NĐ 70/2025/NĐ-CP → Đối chiếu công nợ định kỳ cuối tháng.
- **Chu trình Tiền lương – BHXH:** Bảng chấm công → Bảng lương (đồng bộ CCCD 12 số theo TT 86/2024) → Kiểm tra đối tượng đóng BHXH bắt buộc theo Luật 41/2024/QH15.

## Điều 4. Hiệu lực thi hành
Quy chế có hiệu lực kể từ ngày 01/01/2026.

**KẾ TOÁN TRƯỞNG** &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; **GIÁM ĐỐC**
"""
        return filename, content

    if template_key == "kcn_3387_memo":
        filename = "ThuyetMinh_PhanBo_TK3387_KCN_TT99.md"
        content = f"""# THUYẾT MINH NGUYÊN TẮC HẠCH TOÁN DOANH THU CHO THUÊ LẠI ĐẤT KCN (TK 3387)
- **Đơn vị lập:** {company}
- **Ngày lập:** {today_str}
- **Căn cứ pháp lý:** Thông tư 99/2025/TT-BTC (hiệu lực từ 01/01/2026), Chuẩn mực Kế toán VAS 14 (Doanh thu), VAS 16 (Chi phí đi vay) và VAS 17 (Thuế TNDN hoãn lại).

---

## 1. Nguyên tắc ghi nhận Doanh thu chưa thực hiện (TK 3387)
1. Khoản tiền khách hàng thứ cấp trả trước một lần cho nhiều năm thuê lại đất gắn với cơ sở hạ tầng KCN được ghi nhận vào **TK 3387 — Doanh thu chưa thực hiện** (giá trị chưa bao gồm thuế GTGT).
2. Định kỳ hàng năm (và kỳ bán niên phục vụ soát xét hợp nhất Công ty mẹ GIL), Phòng Kế toán thực hiện phân bổ đều từ **TK 3387 sang TK 5113/5117** tương ứng với thời hạn thuê lại đất ghi trên Hợp đồng và Biên bản bàn giao đất thực địa.

## 2. Nguyên tắc tập hợp và phân bổ Giá vốn hạ tầng KCN
1. Toàn bộ chi phí đầu tư xây dựng cơ sở hạ tầng kỹ thuật KCN (bồi thường GPMB không được khấu trừ, san nền, đường giao thông nội bộ, cấp thoát nước, trạm XLNT tập trung và chi phí lãi vay đủ điều kiện vốn hóa theo VAS 16) được tập hợp chi tiết trên **TK 2412**.
2. Giá vốn hạ tầng được phân bổ trên diện tích **đất thương phẩm thực tế cho thuê lại** theo Quy hoạch chi tiết 1/500 đã phê duyệt (không tính diện tích cây xanh, hạ tầng công cộng dùng chung vào mẫu số phân bổ).

## 3. Theo dõi chênh lệch Thuế TNDN hoãn lại (TK 243)
- Trường hợp đơn vị lựa chọn kê khai, nộp thuế TNDN 01 lần trên toàn bộ số tiền thuê đất nhận trước trong năm phát sinh, phần chênh lệch tạm thời được khấu trừ giữa lợi nhuận kế toán và thu nhập tính thuế được ghi nhận vào **TK 243 — Tài sản thuế thu nhập hoãn lại** và hoàn nhập dần tương ứng với tiến độ phân bổ TK 3387.

**NGƯỜI LẬP BIỂU** &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; **KẾ TOÁN TRƯỞNG** &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; **GIÁM ĐỐC**
"""
        return filename, content

    filename = "BienBan_DieuChinh_HoaDon_ND70.md"
    content = f"""# BIÊN BẢN THỎA THUẬN XỬ LÝ HÓA ĐƠN ĐIỆN TỬ CÓ SAI SÓT
- **Căn cứ:** Điều 19 Nghị định 123/2020/NĐ-CP (được sửa đổi, bổ sung bởi Nghị định 70/2025/NĐ-CP) và Thông tư 32/2025/TT-BTC.
- **Ngày lập biên bản:** {today_str}

---

## Bên A (Bên bán):
- Tên đơn vị: ........................................................................
- Mã số thuế: ........................................................................

## Bên B (Bên mua):
- Tên đơn vị: **{company}**
- Mã số thuế: ........................................................................

## Nội dung thỏa thuận
Hai bên thống nhất xác nhận hóa đơn điện tử ký hiệu `............`, số `............`, lập ngày `..../..../202...` có nội dung sai sót như sau:
- **Nội dung đã ghi sai:** ........................................................................
- **Nội dung điều chỉnh đúng:** ........................................................................

Hai bên đồng ý lập hóa đơn điều chỉnh / thay thế theo đúng quy định tại Điều 19 Nghị định 70/2025/NĐ-CP và kê khai thuế theo quy định hiện hành.

**ĐẠI DIỆN BÊN A** &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; **ĐẠI DIỆN BÊN B ({company})**
"""
    return filename, content


def build_executive_digest_html(
    profile: dict[str, Any],
    regs: list[dict[str, Any]],
    tax_events: list[dict[str, Any]],
    done_tasks: int,
    total_tasks: int,
) -> bytes:
    """Xuất Bản tin Pháp chế & Tuân thủ định dạng HTML sạch đẹp, mở trình duyệt in thẳng ra PDF."""
    company = html.escape(str(profile.get("companyName", "")))
    today_str = date.today().strftime("%d/%m/%Y")
    pct = round(done_tasks / total_tasks * 100) if total_tasks else 0

    qppl_only = [r for r in regs if not r.get("isAutoSynced")]
    recent_rows = []
    for r in qppl_only[:10]:
        recent_rows.append(
            f"<tr><td><code>{html.escape(r['code'])}</code></td>"
            f"<td>{html.escape(r['title'])}</td>"
            f"<td>{html.escape(r['categoryLabel'])}</td>"
            f"<td>{html.escape(r['effectiveDate'])}</td></tr>"
        )

    event_rows = []
    for ev in tax_events[:10]:
        eff_d = ev.get("effective_date") or ev["date"]
        note_str = f"<br/><small>{html.escape(ev['deadline_note'])}</small>" if ev.get("deadline_note") else ""
        event_rows.append(
            f"<tr><td><code>{eff_d.strftime('%d/%m/%Y')}</code></td>"
            f"<td>{html.escape(ev['title'])}{note_str}</td>"
            f"<td>{html.escape(ev['category'])}</td>"
            f"<td>Còn {ev['days_left']} ngày</td></tr>"
        )

    doc_html = f"""<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="utf-8" />
  <title>Bản tin Pháp chế & Tuân thủ — {company}</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; color: #111827; max-width: 900px; margin: 32px auto; padding: 0 24px; line-height: 1.55; }}
    h1 {{ font-size: 24px; margin: 0 0 6px; color: #0F172A; }}
    .sub {{ color: #64748B; font-size: 13px; margin-bottom: 24px; border-bottom: 1px solid #E5E7EB; padding-bottom: 12px; }}
    .kpi {{ display: flex; gap: 16px; margin-bottom: 24px; }}
    .kpi div {{ flex: 1; border: 1px solid #E5E7EB; border-radius: 6px; padding: 12px 16px; background: #FBFBF9; }}
    .kpi strong {{ display: block; font-size: 20px; margin-top: 4px; color: #0F766E; }}
    h2 {{ font-size: 16px; margin: 24px 0 10px; color: #0F172A; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    th, td {{ border: 1px solid #E5E7EB; padding: 8px 10px; text-align: left; vertical-align: top; }}
    th {{ background: #F8F7F4; font-weight: 600; }}
    code {{ font-family: ui-monospace, monospace; font-size: 12px; background: #F1F5F9; padding: 1px 5px; border-radius: 3px; }}
    .foot {{ margin-top: 28px; font-size: 11.5px; color: #64748B; border-top: 1px solid #E5E7EB; padding-top: 10px; }}
  </style>
</head>
<body>
  <h1>Bản tin Pháp chế Kế toán &amp; Tuân thủ Thuế</h1>
  <div class="sub">Đơn vị: <strong>{company}</strong> · Ngày tổng hợp: <strong>{today_str}</strong> · Nguồn: Hệ thống Kế toán Gil</div>
  <div class="kpi">
    <div>Tổng văn bản theo dõi<strong>{len(qppl_only)} hồ sơ</strong></div>
    <div>Tiến độ kiểm soát tuân thủ<strong>{pct}% ({done_tasks}/{total_tasks})</strong></div>
    <div>Mốc thuế sắp tới (120 ngày)<strong>{len(tax_events)} mốc</strong></div>
  </div>
  <h2>1. Văn bản &amp; Chính sách mới cập nhật</h2>
  <table>
    <thead><tr><th>Số hiệu</th><th>Trích yếu</th><th>Lĩnh vực</th><th>Hiệu lực</th></tr></thead>
    <tbody>{''.join(recent_rows)}</tbody>
  </table>
  <h2>2. Lịch nghĩa vụ thuế &amp; BHXH sắp đến hạn</h2>
  <table>
    <thead><tr><th>Hạn chót</th><th>Nghĩa vụ</th><th>Nhóm</th><th>Thời hạn</th></tr></thead>
    <tbody>{''.join(event_rows)}</tbody>
  </table>
  <div class="foot">Tài liệu tổng hợp tự động phục vụ báo cáo quản trị nội bộ. Vui lòng đối chiếu toàn văn bản gốc khi quyết toán thuế.</div>
</body>
</html>"""
    return doc_html.encode("utf-8")


def _clean_md_line(line: str) -> str:
    return line.replace("**", "").replace("`", "").replace("&nbsp;", " ").strip()


def build_docx_from_template(template_key: str, profile: dict[str, Any]) -> tuple[str, bytes]:
    """Xuất biểu mẫu nội bộ sang file Word (.docx) chuẩn hành chính Việt Nam.

    Ưu tiên python-docx nếu có cài đặt; tự động dùng fallback OOXML chuẩn (zipfile) để chạy mọi môi trường.
    """
    md_name, md_text = generate_internal_template(template_key, profile)
    docx_name = md_name.rsplit(".", 1)[0] + ".docx"
    company = str(profile.get("companyName", "CÔNG TY")).upper()
    today_str = date.today().strftime("ngày %d tháng %m năm %Y")

    try:
        from docx import Document
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.shared import Pt

        doc = Document()
        style = doc.styles["Normal"]
        style.font.name = "Times New Roman"
        style.font.size = Pt(12)

        # Quốc hiệu & Tiêu ngữ
        p_qh = doc.add_paragraph()
        p_qh.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r1 = p_qh.add_run("CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM\n")
        r1.bold = True
        r2 = p_qh.add_run("Độc lập - Tự do - Hạnh phúc\n")
        r2.bold = True
        p_qh.add_run("───────────────")

        p_co = doc.add_paragraph()
        r_co = p_co.add_run(f"{company}  |  Ban hành {today_str}")
        r_co.italic = True

        for raw_ln in md_text.splitlines():
            ln = _clean_md_line(raw_ln)
            if not ln or ln == "---":
                continue
            if raw_ln.startswith("# "):
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = p.add_run(ln.lstrip("# ").strip())
                run.bold = True
                run.font.size = Pt(14)
            elif raw_ln.startswith("## "):
                p = doc.add_paragraph()
                run = p.add_run(ln.lstrip("# ").strip())
                run.bold = True
                run.font.size = Pt(12.5)
            else:
                doc.add_paragraph(ln)

        buf = io.BytesIO()
        doc.save(buf)
        return docx_name, buf.getvalue()
    except ImportError:
        # Fallback tạo file .docx chuẩn OOXML bằng Python stdlib (không cần thư viện ngoài)
        paragraphs = [
            "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM",
            "Độc lập - Tự do - Hạnh phúc",
            f"{company} — Ban hành {today_str}",
            "",
        ]
        for raw_ln in md_text.splitlines():
            ln = _clean_md_line(raw_ln).lstrip("# ").strip()
            if ln and ln != "---":
                paragraphs.append(ln)

        body_xml = "".join(
            f"<w:p><w:r><w:t xml:space=\"preserve\">{html.escape(p)}</w:t></w:r></w:p>"
            for p in paragraphs
        )
        document_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            f"<w:body>{body_xml}<w:sectPr/></w:body></w:document>"
        )
        content_types = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            "</Types>"
        )
        rels_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
            "</Relationships>"
        )
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("[Content_Types].xml", content_types)
            zf.writestr("_rels/.rels", rels_xml)
            zf.writestr("word/document.xml", document_xml)
        return docx_name, buf.getvalue()
