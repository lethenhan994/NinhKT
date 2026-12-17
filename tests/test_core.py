import io
import tempfile
import unittest
import zipfile
from datetime import date
from pathlib import Path

import pandas as pd

from services.accounting_addons import (
    JOURNAL_ENTRIES,
    VAT_RATE_CHANGES_2025,
    calc_hkd_ecommerce_tax,
    check_vat_refund_eligibility,
    compute_text_diff_html,
    evaluate_compliance_health,
)
from services.ai_helper import answer_question_offline, summarize_text_offline
from unittest.mock import patch

from services.auto_sync import (
    article_to_regulation,
    extract_doc_code,
    is_relevant_policy_article,
    sync_all_feeds_into_regulations,
)
from services.calculators import (
    adjust_deadline_working_day,
    build_annual_reports_ics,
    build_tax_calendar_ics,
    calc_cit,
    calc_ebitda_interest_cap,
    calc_fct,
    calc_ip_land_rent_and_gpmb,
    calc_late_payment_and_penalty,
    calc_non_agri_land_tax,
    calc_pit_and_insurance,
    check_vat_deduction,
    generate_annual_company_reports,
    generate_tax_calendar,
)
from services.daily_playbooks import DAILY_PLAYBOOKS, search_playbooks
from services.decision_trees import (
    decide_expense_approval,
    decide_hr_payroll_tax,
    decide_invoice_error_handling,
    highlight_keyword_html,
    parse_fulltext_articles,
)
from services.invoice_auditor import audit_invoice_dataframe, build_sample_invoice_df
from services.notifier import build_visit_message, parse_device_info, send_telegram_visit_alert_async
from services.rss_fetcher import is_safe_public_url, sanitize_link
from services.search_utils import (
    build_official_fulltext_links,
    get_effective_status,
    regulation_matches_query,
    strip_accents,
    truncate_clean,
)
from services.storage import AppStorage, normalize_regulation
from services.templates_and_digest import (
    DOCUMENT_LINEAGES,
    build_docx_from_template,
    build_executive_digest_html,
    generate_internal_template,
)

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
            self.assertGreaterEqual(len(regs), 16)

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

        # Thuế TNCN & BHXH
        pit = calc_pit_and_insurance(25.0, dependents=1, exempt_allowance_million=1.0)
        self.assertGreater(pit["emp_insurance"], 0)
        self.assertGreater(pit["pit_tax"], 0)
        self.assertLess(pit["net_million"], 25.0)

        # Trần lãi vay 30% EBITDA (NĐ 20/2025 loại trừ vay ngân hàng thương mại)
        eb_bank = calc_ebitda_interest_cap(1000.0, 900.0, 100.0, only_commercial_bank_loan=True)
        self.assertFalse(eb_bank["subject_to_cap"])
        self.assertEqual(eb_bank["non_deductible"], 0.0)
        eb_rel = calc_ebitda_interest_cap(1000.0, 900.0, 100.0, only_commercial_bank_loan=False)
        self.assertTrue(eb_rel["subject_to_cap"])
        self.assertAlmostEqual(eb_rel["cap_30pct"], 600.0, places=2)
        self.assertAlmostEqual(eb_rel["non_deductible"], 300.0, places=2)

        # Thuế sử dụng đất phi nông nghiệp (0.03%) & Tiền thuê đất KCN khấu trừ GPMB
        land_tax = calc_non_agri_land_tax(100.0, 30.0, 1_000_000.0)
        self.assertAlmostEqual(land_tax["taxable_m2"], 700_000.0, places=1)
        self.assertAlmostEqual(land_tax["net_tax_million"], 210.0, places=2)
        rent = calc_ip_land_rent_and_gpmb(100.0, 20_000.0, gpmb_deductible_billion=100.0, in_construction_exemption=False)
        self.assertAlmostEqual(rent["annual_rent_billion"], 20.0, places=2)
        self.assertEqual(rent["payable_this_year_billion"], 0.0)
        self.assertAlmostEqual(rent["gpmb_equivalent_years"], 5.0, places=2)

    def test_tax_calendar_and_ics(self):
        events = generate_tax_calendar(ref_date=date(2026, 3, 1), revenue_tier="tren-50ty")
        self.assertGreater(len(events), 5)
        ics = build_tax_calendar_ics(events, company_name="Test Co").decode("utf-8")
        self.assertIn("BEGIN:VCALENDAR", ics)
        self.assertIn("BEGIN:VEVENT", ics)

        # Lịch báo cáo cả năm (12 tháng) theo 3 nhóm hồ sơ
        rep_q = generate_annual_company_reports(2026, {"regime": "tt99", "revenueTier": "3-50ty"})
        rep_m = generate_annual_company_reports(2026, {"regime": "tt99", "revenueTier": "tren-50ty"})
        rep_kcn = generate_annual_company_reports(2026, {"regime": "tt99", "revenueTier": "tren-50ty", "businessType": "kcn-ha-tang"})
        rep_hkd = generate_annual_company_reports(2026, {"regime": "hkd", "revenueTier": "duoi-3ty"})
        self.assertGreaterEqual(len(rep_q), 25)
        self.assertGreater(len(rep_m), len(rep_q))
        self.assertGreater(len(rep_kcn), len(rep_m))
        self.assertTrue(any("A.I.11g" in r["form_code"] for r in rep_kcn))
        self.assertTrue(any("01/GSĐGĐT" in r["form_code"] for r in rep_kcn))
        self.assertTrue(any("02/TK-SDDPNN" in r["form_code"] for r in rep_kcn))
        self.assertTrue(any("05/QTT-TNCN" in r["form_code"] for r in rep_q))
        self.assertTrue(any("01/PLI" in r["form_code"] for r in rep_q))
        self.assertTrue(all(r.get("department") for r in rep_q))
        self.assertTrue(any("01/CNKD" in r["form_code"] for r in rep_hkd))
        annual_ics = build_annual_reports_ics(rep_q, "Test Co").decode("utf-8")
        self.assertIn("BEGIN:VCALENDAR", annual_ics)

    def test_auto_sync_helpers(self):
        self.assertEqual(extract_doc_code("Thông tư số 38/2025/TT-NHNN về kiểm soát nội bộ"), "38/2025/TT-NHNN")
        self.assertFalse(is_relevant_policy_article("Khởi tố bị can vụ án", "Chi tiết vụ án"))
        self.assertTrue(is_relevant_policy_article("Chính sách thuế GTGT mới", "Hướng dẫn khấu trừ"))
        reg = article_to_regulation(
            {
                "title": "Ban hành Thông tư 38/2025/TT-NHNN quy chế kiểm soát nội bộ",
                "summary": "Áp dụng từ ngày 01/01/2026 cho các tổ chức.",
                "link": "https://congbao.chinhphu.vn/test",
                "published": "Thu, 04 Dec 2026 08:00:00 +0700",
            }
        )
        self.assertEqual(reg["code"], "38/2025/TT-NHNN")
        self.assertEqual(reg["effectiveDate"], "01/01/2026")
        self.assertTrue(reg["isAutoSynced"])

    def test_invoice_auditor_detects_all_risk_types(self):
        sample_df = build_sample_invoice_df()
        res_df, summary = audit_invoice_dataframe(sample_df)
        self.assertEqual(summary["total"], 12)
        self.assertGreaterEqual(summary["high_risk"], 6)
        self.assertGreaterEqual(summary["warning"], 1)
        reasons_blob = " | ".join(res_df["Chi tiết rủi ro"].tolist())
        self.assertIn("Nộp tiền mặt vào TK bên bán", reasons_blob)
        self.assertIn("Gộp 2 hóa đơn cùng ngày cùng NCC", reasons_blob)
        self.assertIn("Trùng số hóa đơn", reasons_blob)
        self.assertIn("Định dạng MST chưa chuẩn", reasons_blob)

    def test_templates_lineage_and_multi_company_isolation(self):
        self.assertGreaterEqual(len(DOCUMENT_LINEAGES), 5)
        profile = {"id": "co-a", "companyName": "Công ty ABC", "revenueTier": "3-50ty"}
        fname, text = generate_internal_template("vat_5m_notice", profile)
        self.assertTrue(fname.endswith(".md"))
        self.assertIn("Công ty ABC", text)

        digest = build_executive_digest_html(profile, [], [], 3, 10).decode("utf-8")
        self.assertIn("Công ty ABC", digest)
        self.assertIn("30%", digest)

        with tempfile.TemporaryDirectory() as tmp:
            store = AppStorage(db_path=Path(tmp) / "mc.db", seed_json_path=SEED_PATH)
            companies = store.load_companies()
            self.assertGreaterEqual(len(companies), 3)
            store.save_company_state("co-a", "bookmarks", ["tt99"])
            store.save_company_state("co-b", "bookmarks", ["tt133"])
            self.assertEqual(store.load_company_state("co-a", "bookmarks", []), ["tt99"])
            self.assertEqual(store.load_company_state("co-b", "bookmarks", []), ["tt133"])

    def test_six_new_accounting_addons_and_docx_export(self):
        # 1. Compliance health score
        h = evaluate_compliance_health(["q_vat5m", "q_fct", "q_bhxh_dir"])
        self.assertEqual(h["score"], 100 - (15 + 14 + 12))
        self.assertEqual(len(h["actions"]), 3)

        # 2. Journal cookbook
        self.assertGreaterEqual(len(JOURNAL_ENTRIES), 6)

        # 3. Text diff viewer
        diff_html, stats = compute_text_diff_html("Dòng 1\nNgưỡng 20 triệu", "Dòng 1\nNgưỡng 5 triệu\nDòng mới")
        self.assertIn("Ngưỡng 5 triệu", diff_html)
        self.assertEqual(stats["equal"], 1)
        self.assertGreaterEqual(stats["changed"] + stats["added"], 1)

        # 4. HKD & Sàn TMĐT
        hkd = calc_hkd_ecommerce_tax(800.0, 300.0, "Phân phối, cung cấp hàng hóa (Bán lẻ / TMĐT)", platform_withheld=True)
        self.assertTrue(hkd["need_pos_invoice"])
        self.assertAlmostEqual(hkd["tax_withheld_by_platform"], 800.0 * 0.015, places=4)
        self.assertAlmostEqual(hkd["tax_self_payable"], 300.0 * 0.015, places=4)

        # 5. Biến động thuế suất & Hoàn thuế GTGT
        self.assertGreaterEqual(len(VAT_RATE_CHANGES_2025), 4)
        ref_ok = check_vat_refund_eligibility("Chỉ sản xuất/cung cấp HHDV chịu thuế suất 5%", 350.0, 12, True)
        self.assertTrue(ref_ok["eligible"])
        ref_fail = check_vat_refund_eligibility("Chỉ sản xuất/cung cấp HHDV chịu thuế suất 5%", 350.0, 6, True)
        self.assertFalse(ref_fail["eligible"])

        # 6. Xuất Word (.docx) chuẩn OOXML
        profile = {"companyName": "Công ty TNHH Kiểm Thử"}
        docx_name, docx_bytes = build_docx_from_template("vat_5m_notice", profile)
        self.assertTrue(docx_name.endswith(".docx"))
        with zipfile.ZipFile(io.BytesIO(docx_bytes)) as zf:
            self.assertIn("word/document.xml", zf.namelist())
            xml_text = zf.read("word/document.xml").decode("utf-8")
            self.assertIn("CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM", xml_text)
            self.assertIn("CÔNG TY TNHH KIỂM THỬ", xml_text)

    def test_daily_playbooks_and_fulltext_links(self):
        self.assertGreaterEqual(len(DAILY_PLAYBOOKS), 15)
        res_rent = search_playbooks("thue nha ca nhan")
        self.assertTrue(any(p["id"] == "pb-rent-individual" for p in res_rent))
        res_fb = search_playbooks("quang cao facebook")
        self.assertTrue(any(p["id"] == "pb-fct-ads" for p in res_fb))

        links = build_official_fulltext_links("181/2025/NĐ-CP", "Nghị định 181")
        self.assertEqual(len(links), 3)
        self.assertTrue(all(url.startswith("https://") for _, url in links))
        self.assertEqual(truncate_clean("Nghị định quy định chi tiết Luật Kế toán", 22), "Nghị định quy định...")

    def test_decision_trees_and_fulltext_parser(self):
        # Cây 1: hóa đơn 6.2tr tiền mặt -> rủi ro cao
        d1 = decide_expense_approval("Mua hàng hóa / dịch vụ thông thường", 6.2, "Tiền mặt")
        self.assertEqual(d1["risk_level"], "high")
        self.assertIn("181/2025", d1["zalo_message"])

        # Cây 2: sai MST -> cần biên bản thỏa thuận
        d2 = decide_invoice_error_handling("Sai Mã số thuế (MST) người mua", sent_to_buyer=True)
        self.assertTrue(d2["need_minutes"])
        d2_name = decide_invoice_error_handling("Chỉ sai Tên hoặc Địa chỉ người mua (ĐÚNG MST và số tiền)", sent_to_buyer=True)
        self.assertFalse(d2_name["need_minutes"])

        # Cây 3: Giám đốc không hưởng lương -> bắt buộc BHXH 25%
        d3 = decide_hr_payroll_tax("Giám đốc / Người quản lý KHÔNG hưởng lương", 0.0)
        self.assertIn("25%", d3["bhxh_status"])

        # Tách mục lục Điều & tô vàng
        sample_ft = "Căn cứ Luật...\nĐiều 1. Phạm vi\nNội dung điều 1.\nĐiều 26. Chứng từ\nHóa đơn 5 triệu đồng."
        arts = parse_fulltext_articles(sample_ft)
        self.assertEqual(len(arts), 3)
        self.assertIn("Điều 26", arts[2]["header"])
        hl = highlight_keyword_html("Hóa đơn 5 triệu đồng", "5 triệu")
        self.assertIn("<mark", hl)

        # Lưu toàn văn vào SQLite
        with tempfile.TemporaryDirectory() as tmp:
            store = AppStorage(db_path=Path(tmp) / "ft.db", seed_json_path=SEED_PATH)
            store.save_fulltext("gtgt2025", sample_ft)
            self.assertEqual(store.load_fulltext("gtgt2025"), sample_ft)

    def test_telegram_notifier_helpers(self):
        self.assertIn("iPhone", parse_device_info("Mozilla/5.0 (iPhone; CPU iPhone OS 18_0) Safari/604.1"))
        self.assertIn("Windows", parse_device_info("Mozilla/5.0 (Windows NT 10.0) Chrome/130.0 Safari/537.36"))
        msg = build_visit_message(visit_number=7, user_agent="Mozilla/5.0 (iPhone) Safari/604.1", referer="https://zalo.me")
        self.assertIn("#7", msg)
        self.assertIn("iPhone", msg)
        self.assertIn("https://zalo.me", msg)
        # Khi không có token -> trả về False an toàn, không lỗi
        self.assertFalse(send_telegram_visit_alert_async("", "", 1))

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

    def test_regulations_seed_clean_and_kcn_ready(self):
        import json

        data = json.loads(SEED_PATH.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(data), 35)
        for r in data:
            self.assertFalse(r.get("isAutoSynced"), f"Junk RSS item left in seed: {r.get('code')}")
            self.assertFalse(str(r.get("code", "")).upper().startswith("TIN-"))
            self.assertNotIn("tmdt-hkd", r.get("affectedTypes") or [])
            self.assertNotIn("hkd", r.get("affectedRegimes") or [])
        self.assertTrue(any(r["id"] == "nq204gtgt" for r in data))

    def test_working_day_shift_and_kcn_calendar_accuracy(self):
        # 30/04/2026 là Thứ Năm (Lễ 30/4), 01/05 Thứ Sáu (Lễ 1/5), 02/05 Thứ Bảy, 03/05 Chủ Nhật -> dời sang Thứ Hai 04/05/2026
        eff, note = adjust_deadline_working_day(date(2026, 4, 30))
        self.assertEqual(eff, date(2026, 5, 4))
        self.assertIn("04/05/2026", note)

        # DN > 50 tỷ (KCN Gilimex Bắc Ninh) không được ghi nhầm "Khai thuế Quý" và phải có lịch KCN
        kcn_events = generate_tax_calendar(
            ref_date=date(2026, 4, 1),
            revenue_tier="tren-50ty",
            business_type="kcn-ha-tang",
        )
        self.assertFalse(any("Khai thuế Quý" in e["title"] for e in kcn_events))
        self.assertTrue(any("tiền thuê đất KCN Kỳ 1" in e["title"] for e in kcn_events))
        self.assertTrue(any("A.I.11g" in e["title"] for e in kcn_events))

        # Vùng II (Thuận Thành, Bắc Ninh) trần BHTN 88.2 triệu
        pit_v2 = calc_pit_and_insurance(120.0, dependents=0, bhtn_cap_million=88.2)
        pit_v1 = calc_pit_and_insurance(120.0, dependents=0, bhtn_cap_million=99.2)
        self.assertLess(pit_v2["emp_insurance"], pit_v1["emp_insurance"])

    def test_offline_rich_qa_and_pdf_summarizer(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = AppStorage(db_path=Path(tmp) / "qa.db", seed_json_path=SEED_PATH)
            regs = store.load_regulations()
            ans, cits = answer_question_offline("cho thue lai dat kcn 3387 tt99", regs)
            self.assertIn("Định khoản Nợ / Có", ans)
            self.assertIn("Đối chiếu Quy định Cũ", ans)
            self.assertIn("vbpl.vn", ans)
            self.assertTrue(len(cits) >= 1)

        raw_pdf = (
            "BỘ TÀI CHÍNH\nThông tư số 99/2025/TT-BTC\n"
            "Hướng dẫn Chế độ kế toán doanh nghiệp áp dụng từ ngày 01/01/2026.\n"
            "Điều 1. Phạm vi điều chỉnh đối với doanh nghiệp thuộc mọi lĩnh vực."
        )
        parsed = summarize_text_offline(raw_pdf, source_hint="tt99.pdf")
        self.assertEqual(parsed["code"], "99/2025/TT-BTC")
        self.assertEqual(parsed["effectiveDate"], "01/01/2026")
        self.assertEqual(parsed["category"], "ke-toan")

    def test_noise_filter_and_kcn_docx_template(self):
        self.assertFalse(is_relevant_policy_article("Vietjet tung vé 0 đồng dịp 12-12", "Khuyến mãi vé máy bay"))
        self.assertFalse(is_relevant_policy_article("Bộ Tài chính không đồng ý tăng giá vé số lên 50.000 đồng", "Xổ số kiến thiết"))
        self.assertTrue(is_relevant_policy_article("Hướng dẫn giảm thuế GTGT 2% theo Nghị định 174/2025/NĐ-CP", "Áp dụng thuế suất 8%"))

        profile = {"companyName": "Công ty TNHH Khu công nghiệp Gilimex Bắc Ninh"}
        docx_name, docx_bytes = build_docx_from_template("kcn_3387_memo", profile)
        self.assertTrue(docx_name.endswith(".docx"))
        with zipfile.ZipFile(io.BytesIO(docx_bytes)) as zf:
            xml_text = zf.read("word/document.xml").decode("utf-8")
            self.assertIn("TK 3387", xml_text)
            self.assertIn("GILIMEX BẮC NINH", xml_text)

    def test_storage_purges_legacy_tin_noise_on_reinit(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "purge.db"
            store = AppStorage(db_path=db_path, seed_json_path=SEED_PATH)
            store.upsert_regulation(
                {"code": "TIN-12122026-999", "title": "Tin rác cũ", "isAutoSynced": True},
                insert_first=True,
            )
            self.assertTrue(store.code_exists("TIN-12122026-999"))
            # Khởi tạo lại AppStorage phải tự động dọn sạch bản ghi TIN-... rác
            store2 = AppStorage(db_path=db_path, seed_json_path=SEED_PATH)
            self.assertFalse(store2.code_exists("TIN-12122026-999"))

    def test_offline_qa_natural_language_quick_questions_match_playbooks(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = AppStorage(db_path=Path(tmp) / "qa_nl.db", seed_json_path=SEED_PATH)
            regs = store.load_regulations()
            quick_questions = [
                ("Tiền cho thuê lại đất KCN nhận trước nhiều năm hạch toán TK 3387 theo TT 99/2025 thế nào?", "dtkcn99"),
                ("Cho thuê lại đất KCN có được giảm thuế GTGT xuống 8% theo NQ 204/2025 & NĐ 174/2025 không?", "nq204gtgt"),
                ("Hóa đơn 6 triệu trả tiền mặt có được khấu trừ thuế GTGT không?", "gtgt2025"),
                ("Vay ngân hàng có còn bị coi là giao dịch liên kết theo NĐ 20/2025 không?", "nd20"),
            ]
            for q, expected_cit in quick_questions:
                ans, cits = answer_question_offline(q, regs)
                self.assertIn(expected_cit, cits, f"Missing expected citation for: {q}")
                self.assertIn("Hướng dẫn xử lý nhanh", ans, f"Missing playbook quick guide for: {q}")
                self.assertIn("Định khoản Nợ / Có", ans, f"Missing journal entry for: {q}")

        # Tìm kiếm playbook chịu được dấu câu cuối chuỗi
        self.assertTrue(len(search_playbooks("hóa đơn 5 triệu?")) >= 1)

    def test_ics_uses_shifted_working_day_and_year_boundary_calendar(self):
        kcn_events = generate_tax_calendar(
            ref_date=date(2026, 4, 1),
            revenue_tier="tren-50ty",
            business_type="kcn-ha-tang",
        )
        ics_str = build_tax_calendar_ics(kcn_events, company_name="KCN Gilimex").decode("utf-8")
        # 30/04/2026 -> 04/05/2026; 31/05/2026 (Chủ nhật) -> 01/06/2026
        self.assertIn("DTSTART;VALUE=DATE:20260504", ics_str)
        self.assertIn("DTSTART;VALUE=DATE:20260601", ics_str)
        self.assertNotIn("DTSTART;VALUE=DATE:20260430", ics_str)
        self.assertNotIn("DTSTART;VALUE=DATE:20260531", ics_str)

        rep_kcn = generate_annual_company_reports(
            2026,
            {"regime": "tt99", "revenueTier": "tren-50ty", "businessType": "kcn-ha-tang"},
        )
        annual_ics = build_annual_reports_ics(rep_kcn, "KCN Gilimex").decode("utf-8")
        self.assertIn("DTSTART;VALUE=DATE:20260504", annual_ics)
        self.assertIn("DTSTART;VALUE=DATE:20260601", annual_ics)

        # Biên năm mới: 31/12/2028 là Chủ nhật -> dời sang 02/01/2029 (vì 01/01/2029 là Tết Dương lịch)
        boundary_events = generate_tax_calendar(ref_date=date(2029, 1, 1), revenue_tier="tren-50ty")
        self.assertTrue(
            any(e["date"] == date(2028, 12, 31) and e["effective_date"] == date(2029, 1, 2) for e in boundary_events)
        )

    def test_rss_sync_deduplicates_compound_codes_and_accent_variants(self):
        existing = [
            normalize_regulation(
                {
                    "id": "nq204gtgt",
                    "code": "204/2025/QH15 & NĐ 174/2025",
                    "title": "Nghị quyết 204 & Nghị định 174 giảm thuế GTGT 2%",
                }
            ),
            normalize_regulation(
                {
                    "id": "nd70",
                    "code": "70/2025/NĐ-CP",
                    "title": "Nghị định 70 về hóa đơn điện tử",
                }
            ),
        ]
        mock_articles = [
            {
                "title": "Hướng dẫn giảm thuế GTGT theo Nghị định 174/2025/NĐ-CP",
                "summary": "Áp dụng thuế suất 8% từ 01/07/2025.",
                "link": "https://congbao.chinhphu.vn/dup1",
                "published": "Thu, 04 Dec 2026 08:00:00 +0700",
            },
            {
                "title": "Triển khai hóa đơn điện tử theo Nghị định 70/2025/ND-CP",
                "summary": "Hóa đơn điện tử áp dụng từ 01/06/2025.",
                "link": "https://congbao.chinhphu.vn/dup2",
                "published": "Thu, 04 Dec 2026 08:00:00 +0700",
            },
            {
                "title": "Ban hành Thông tư 999/2026/TT-BTC về thuế TNDN",
                "summary": "Hướng dẫn quyết toán thuế TNDN áp dụng từ 01/01/2027.",
                "link": "https://congbao.chinhphu.vn/new1",
                "published": "Thu, 04 Dec 2026 08:00:00 +0700",
            },
        ]
        with patch("services.auto_sync.fetch_rss_articles", return_value=(mock_articles, None)):
            updated, added, errors = sync_all_feeds_into_regulations(
                existing,
                feeds=[{"name": "Mock Feed", "url": "https://example.com/rss"}],
            )
        self.assertEqual(errors, [])
        self.assertEqual(added, 1)
        self.assertEqual(len(updated), 3)
        self.assertEqual(updated[0]["code"], "999/2026/TT-BTC")


if __name__ == "__main__":
    unittest.main()
