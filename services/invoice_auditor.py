import re
from typing import Any

import pandas as pd

from services.search_utils import strip_accents

CASH_METHODS = {
    "tien mat",
    "thanh toan tien mat",
    "tm",
    "cash",
}

CASH_DEPOSIT_METHODS = {
    "nop tien mat vao tai khoan",
    "nop tien mat vao tk",
    "nop tien mat vao tai khoan ben ban",
    "nop tm vao tk",
}


def build_sample_invoice_df() -> pd.DataFrame:
    """Tạo bảng kê mẫu 12 hóa đơn mua vào để minh họa khả năng quét rủi ro."""
    return pd.DataFrame(
        [
            {
                "so_hoa_don": "00001241",
                "ngay_hoa_don": "05/08/2025",
                "mst_nguoi_ban": "0101234567",
                "ten_nguoi_ban": "Công ty TNHH Thiết bị Văn phòng An Phát",
                "gia_tri_gom_vat": 6.8,
                "phuong_thuc_tt": "Tiền mặt",
            },
            {
                "so_hoa_don": "00001242",
                "ngay_hoa_don": "06/08/2025",
                "mst_nguoi_ban": "0309876543",
                "ten_nguoi_ban": "Công ty CP Logistics Sài Gòn",
                "gia_tri_gom_vat": 12.5,
                "phuong_thuc_tt": "Chuyển khoản ngân hàng",
            },
            {
                "so_hoa_don": "00001243",
                "ngay_hoa_don": "08/08/2025",
                "mst_nguoi_ban": "0105556667",
                "ten_nguoi_ban": "Công ty TNHH Vật tư Minh Đức",
                "gia_tri_gom_vat": 3.2,
                "phuong_thuc_tt": "Tiền mặt",
            },
            {
                "so_hoa_don": "00001244",
                "ngay_hoa_don": "08/08/2025",
                "mst_nguoi_ban": "0105556667",
                "ten_nguoi_ban": "Công ty TNHH Vật tư Minh Đức",
                "gia_tri_gom_vat": 2.9,
                "phuong_thuc_tt": "Tiền mặt",
            },
            {
                "so_hoa_don": "00001245",
                "ngay_hoa_don": "10/08/2025",
                "mst_nguoi_ban": "0108889990",
                "ten_nguoi_ban": "Công ty TNHH Thương mại Hoàng Gia",
                "gia_tri_gom_vat": 8.4,
                "phuong_thuc_tt": "Nộp tiền mặt vào tài khoản bên bán",
            },
            {
                "so_hoa_don": "00001246",
                "ngay_hoa_don": "12/08/2025",
                "mst_nguoi_ban": "0312345678",
                "ten_nguoi_ban": "Công ty TNHH Dịch vụ Cloud Việt",
                "gia_tri_gom_vat": 4.2,
                "phuong_thuc_tt": "Tiền mặt",
            },
            {
                "so_hoa_don": "00001247",
                "ngay_hoa_don": "14/08/2025",
                "mst_nguoi_ban": "010998877",
                "ten_nguoi_ban": "Công ty TNHH Bao bì Tân Tiến",
                "gia_tri_gom_vat": 5.5,
                "phuong_thuc_tt": "Chuyển khoản ngân hàng",
            },
            {
                "so_hoa_don": "00001242",
                "ngay_hoa_don": "06/08/2025",
                "mst_nguoi_ban": "0309876543",
                "ten_nguoi_ban": "Công ty CP Logistics Sài Gòn",
                "gia_tri_gom_vat": 12.5,
                "phuong_thuc_tt": "Chuyển khoản ngân hàng",
            },
            {
                "so_hoa_don": "00001249",
                "ngay_hoa_don": "18/08/2025",
                "mst_nguoi_ban": "0314445556-001",
                "ten_nguoi_ban": "Chi nhánh Công ty CP In ấn Phương Nam",
                "gia_tri_gom_vat": 9.1,
                "phuong_thuc_tt": "Thẻ ngân hàng / Ví điện tử",
            },
            {
                "so_hoa_don": "00001250",
                "ngay_hoa_don": "20/08/2025",
                "mst_nguoi_ban": "0103332221",
                "ten_nguoi_ban": "Công ty TNHH Vận tải Bắc Nam",
                "gia_tri_gom_vat": 15.0,
                "phuong_thuc_tt": "Bù trừ công nợ",
            },
            {
                "so_hoa_don": "00001251",
                "ngay_hoa_don": "22/08/2025",
                "mst_nguoi_ban": "0107778889",
                "ten_nguoi_ban": "Công ty TNHH Nội thất Hòa Bình",
                "gia_tri_gom_vat": 5.0,
                "phuong_thuc_tt": "Tiền mặt",
            },
            {
                "so_hoa_don": "00001252",
                "ngay_hoa_don": "25/08/2025",
                "mst_nguoi_ban": "0301112223",
                "ten_nguoi_ban": "Công ty CP Phần mềm Kế toán Việt",
                "gia_tri_gom_vat": 3.5,
                "phuong_thuc_tt": "Chuyển khoản ngân hàng",
            },
        ]
    )


def _is_valid_tax_code(mst: str) -> bool:
    cleaned = re.sub(r"\s+", "", str(mst or "").strip())
    return bool(re.fullmatch(r"\d{10}(?:-\d{3})?", cleaned))


def _classify_payment(method_raw: str) -> str:
    norm = strip_accents(str(method_raw or ""))
    if any(k in norm for k in CASH_DEPOSIT_METHODS):
        return "cash_deposit"
    if norm in CASH_METHODS or ("tien mat" in norm and "khong dung" not in norm):
        return "cash"
    return "non_cash"


def audit_invoice_dataframe(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Quét rủi ro bảng kê hóa đơn mua vào theo Điều 26 NĐ 181/2025 & TT 32/2025.

    Yêu cầu các cột tối thiểu: so_hoa_don, ngay_hoa_don, mst_nguoi_ban, gia_tri_gom_vat, phuong_thuc_tt.
    """
    work = df.copy()
    work.columns = [strip_accents(str(c)).replace(" ", "_") for c in work.columns]

    required = ["so_hoa_don", "ngay_hoa_don", "mst_nguoi_ban", "gia_tri_gom_vat", "phuong_thuc_tt"]
    missing = [c for c in required if c not in work.columns]
    if missing:
        raise ValueError(f"Thiếu cột bắt buộc trong bảng kê: {', '.join(missing)}")

    work["gia_tri_num"] = pd.to_numeric(work["gia_tri_gom_vat"], errors="coerce").fillna(0.0)
    work["mst_clean"] = work["mst_nguoi_ban"].fillna("").astype(str).str.strip()
    work["so_hd_clean"] = work["so_hoa_don"].fillna("").astype(str).str.strip()
    work["ngay_clean"] = work["ngay_hoa_don"].fillna("").astype(str).str.strip()
    work["pay_kind"] = work["phuong_thuc_tt"].apply(_classify_payment)

    # Tổng mua theo cùng ngày + cùng MST
    day_vendor_totals = work.groupby(["ngay_clean", "mst_clean"])["gia_tri_num"].transform("sum")
    day_vendor_counts = work.groupby(["ngay_clean", "mst_clean"])["gia_tri_num"].transform("count")

    # Đếm trùng số hóa đơn theo cùng MST
    dup_invoice_counts = work.groupby(["mst_clean", "so_hd_clean"])["so_hd_clean"].transform("count")

    risk_levels: list[str] = []
    risk_reasons: list[str] = []

    for idx, row in work.iterrows():
        reasons = []
        severity = "Hợp lệ"
        val = float(row["gia_tri_num"])
        pay_kind = row["pay_kind"]
        same_day_sum = float(day_vendor_totals.loc[idx])
        same_day_cnt = int(day_vendor_counts.loc[idx])

        if val >= 5.0 and pay_kind == "cash_deposit":
            severity = "Rủi ro cao"
            reasons.append("Nộp tiền mặt vào TK bên bán (bị loại trừ theo K1 Điều 26 NĐ 181/2025)")
        elif val >= 5.0 and pay_kind == "cash":
            severity = "Rủi ro cao"
            reasons.append("Hóa đơn ≥ 5 triệu thanh toán tiền mặt (không đủ điều kiện khấu trừ GTGT)")
        elif val < 5.0 and same_day_cnt > 1 and same_day_sum >= 5.0 and pay_kind in ("cash", "cash_deposit"):
            severity = "Rủi ro cao"
            reasons.append(
                f"Gộp {same_day_cnt} hóa đơn cùng ngày cùng NCC tổng {same_day_sum:,.1f} trđ ≥ 5 triệu nhưng trả tiền mặt"
            )

        if int(dup_invoice_counts.loc[idx]) > 1 and row["so_hd_clean"]:
            severity = "Rủi ro cao"
            reasons.append("Trùng số hóa đơn với cùng MST người bán")

        if not _is_valid_tax_code(row["mst_clean"]):
            if severity == "Hợp lệ":
                severity = "Cảnh báo"
            reasons.append("Định dạng MST chưa chuẩn (cần 10 số hoặc 10-3 số)")

        risk_levels.append(severity)
        risk_reasons.append("; ".join(reasons) if reasons else "Đáp ứng điều kiện cơ bản")

    result = pd.DataFrame(
        {
            "Số HĐ": work["so_hd_clean"],
            "Ngày HĐ": work["ngay_clean"],
            "MST người bán": work["mst_clean"],
            "Tên người bán": work["ten_nguoi_ban"].fillna("") if "ten_nguoi_ban" in work.columns else "",
            "Giá trị gồm VAT (trđ)": work["gia_tri_num"],
            "Phương thức TT": work["phuong_thuc_tt"].fillna(""),
            "Đánh giá": risk_levels,
            "Chi tiết rủi ro": risk_reasons,
        }
    )

    high_cnt = sum(1 for x in risk_levels if x == "Rủi ro cao")
    warn_cnt = sum(1 for x in risk_levels if x == "Cảnh báo")
    ok_cnt = sum(1 for x in risk_levels if x == "Hợp lệ")
    risk_value = float(result.loc[result["Đánh giá"] == "Rủi ro cao", "Giá trị gồm VAT (trđ)"].sum())

    summary = {
        "total": len(result),
        "high_risk": high_cnt,
        "warning": warn_cnt,
        "valid": ok_cnt,
        "risk_value_million": risk_value,
    }
    return result, summary
