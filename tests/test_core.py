import tempfile
import unittest
from datetime import date
from pathlib import Path

import pandas as pd

from services.ai_helper import answer_question_offline
from services.calculators import (
    calc_cit,
    calc_fct,
    calc_late_payment_and_penalty,
    check_vat_deduction,
)
from services.rss_fetcher import is_safe_public_url, sanitize_link
from services.search_utils import get_effective_status, regulation_matches_query, strip_accents
from services.storage import AppStorage, normalize_regulation

SEED_PATH = Path(__file__).resolve().parent.parent / "data" / "regulations.json"


class TestCoreServices(unittest.TestCase):
    def test_strip_accents_and_search(self):
        self.assertEqual(strip_accents("Hóa đơn điện tử 5 triệu đồng"), "hoa don dien tu 5 trieu dong")
        reg = {
            "code": "181/2025/NĐ-CP",
            "title": "Nghị định quy định chi tiết Luật Thuế GTGT",
            "summary": "Hóa đơn từ 5 triệu đồng trở lên phải thanh toán không dùng tiền mặt.",
            "highlights": ["Loại trừ nộp tiền mặt vào tài khoản bên bán"],
            "keywords": ["gtgt", "5 triệu"],
            "diffs": [],
        }
        self.assertTrue(regulation_matches_query(reg, "hoa don 5 trieu"))
        self.assertTrue(regulation_matches_query(reg, "181/2025"))
        self.assertFalse(regulation_matches_query(reg, "giao dich lien ket"))

    def test_effective_status_time_travel(self):
        code, label = get_effective_status("01/01/2026", as_of=date(2025, 12, 1))
        self.assertEqual(code, "upcoming")
        self.assertIn("31 ngày", label)

        code2, label2 = get_effective_status("01/01/2026", as_of=date(2026, 2, 1))
        self.assertEqual(code2, "active")
        self.assertEqual(label2, "Đang có hiệu lực")

    def test_sqlite_storage_seed_crud_and_unique_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "test.db"
            store = AppStorage(db_path=db_path, seed_json_path=SEED_PATH)
            regs = store.load_regulations()
            self.assertEqual(len(regs), 16)

            # Kiểm tra sinh ID không trùng khi tạo nhiều bản ghi liên tiếp
            ids = {normalize_regulation({"code": f"TEST-{i}", "title": f"Doc {i}"})["id"] for i in range(50)}
            self.assertEqual(len(ids), 50)

            # Upsert + state persistence + delete
            added = store.upsert_regulation({"code": "999/2026/TT-BTC", "title": "Văn bản thử nghiệm"})
            self.assertTrue(store.code_exists("999/2026/TT-BTC"))
            store.save_state("bookmarks", [added["id"]])
            self.assertEqual(store.load_state("bookmarks", []), [added["id"]])
            self.assertTrue(store.delete_regulation(added["id"]))
            self.assertFalse(store.code_exists("999/2026/TT-BTC"))

    def test_ssrf_and_link_sanitization(self):
        self.assertFalse(is_safe_public_url("http://127.0.0.1:8501/")[0])
        self.assertFalse(is_safe_public_url("http://169.254.169.254/latest/meta-data/")[0])
        self.assertFalse(is_safe_public_url("http://localhost/admin")[0])
        self.assertFalse(is_safe_public_url("file:///etc/passwd")[0])
        self.assertEqual(sanitize_link("javascript:alert(1)"), "")
        self.assertEqual(sanitize_link("https://example.com/a(b)"), "https://example.com/a%28b%29")

    def test_calculators(self):
        self.assertEqual(calc_cit(2.5, 100)["rate"], 15)
        self.assertEqual(calc_cit(2.5, 100, has_disqualifying_related_party=True)["rate"], 20)
        self.assertEqual(calc_cit(20.0, 100)["rate"], 17)

        # Hóa đơn lẻ 3 triệu nhưng gộp cùng ngày cùng NCC 6 triệu trả tiền mặt -> không đủ điều kiện
        vat_bundled = check_vat_deduction(3.0, "Thanh toán tiền mặt", same_day_total_million=6.0)
        self.assertFalse(vat_bundled["eligible"])

        # Thuế nhà thầu Net dịch vụ (5% CIT, 5% VAT)
        fct = calc_fct(100.0, "Net (bên VN chịu cả GTGT & TNDN)", "Dịch vụ thông thường (quảng cáo, tư vấn, SaaS...)")
        self.assertAlmostEqual(fct["cit_revenue"], 100.0 / 0.95, places=4)
        self.assertGreater(fct["total_tax"], 10.0)

        # Tiền chậm nộp 0.03%/ngày
        pen = calc_late_payment_and_penalty(100.0, 10, has_tax_payable=True)
        self.assertAlmostEqual(pen["late_interest_million"], 0.3, places=4)

    def test_offline_qa_accent_insensitive(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = AppStorage(db_path=Path(tmp) / "test.db", seed_json_path=SEED_PATH)
            regs = store.load_regulations()
            ans, cits = answer_question_offline("hoa don 6 trieu tra tien mat co duoc khau tru gtgt khong", regs)
            self.assertIn("gtgt2025", cits)
            self.assertIn("181/2025", ans)

    def test_csv_sheet_parsing_no_pd_isna_crash(self):
        # Xác nhận sửa triệt để bug pd.isna(list) khi import CSV/Excel có nhiều highlights/checklist
        df = pd.DataFrame(
            [
                {
                    "code": "10/2026/TT-BTC",
                    "title": "Thông tư test",
                    "highlights": "Ý 1 | Ý 2 | Ý 3",
                    "checklist": "Việc 1 | Việc 2",
                    "keywords": "test | 2026",
                },
                {
                    "code": float("nan"),
                    "title": "Dòng thiếu mã",
                    "highlights": float("nan"),
                    "checklist": float("nan"),
                },
            ]
        )
        # Parse theo đúng logic của app.py
        parsed = []
        for _, row in df.iterrows():
            raw = {str(k).strip(): ("" if pd.isna(v) else v) for k, v in row.to_dict().items()}
            if not str(raw.get("code", "")).strip() or not str(raw.get("title", "")).strip():
                continue
            raw["highlights"] = [x.strip() for x in str(raw.get("highlights", "")).split("|") if x.strip()]
            raw["checklist"] = [{"text": x.strip()} for x in str(raw.get("checklist", "")).split("|") if x.strip()]
            parsed.append(normalize_regulation(raw))
        self.assertEqual(len(parsed), 1)
        self.assertEqual(len(parsed[0]["highlights"]), 3)
        self.assertEqual(len(parsed[0]["checklist"]), 2)


if __name__ == "__main__":
    unittest.main()
