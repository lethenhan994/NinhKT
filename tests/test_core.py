import re
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from services.calculators import (
    INVOICE_STATUSES,
    calc_cit_v3,
    calc_late_payment_v3,
    calc_pit_v3,
    check_vat_deduction_v3,
    search_accounts_mapping,
)
from services.data_loader import (
    FEATURED_REG_IDS,
    LAW_GROUPS,
    format_vnd,
    get_effective_status,
    load_accounts_mapping,
    load_regulations,
    regulation_matches_query,
    search_and_rank_regulations,
    strip_accents,
    tokenize_query,
)
from services.notifier import build_visit_message, parse_device_info, send_telegram_visit_alert_async
from services.search_rag import (
    SAMPLE_QUESTIONS,
    answer_question,
    normalize_question_key,
    resolve_gemini_api_key,
)
from services.tax_calendar import (
    REPORT_CATEGORIES,
    adjust_deadline_working_day,
    classify_deadline_severity,
    get_kcn_periodic_report_catalog,
    get_next_key_milestones,
    get_upcoming_deadlines,
)

ROOT_DIR = Path(__file__).resolve().parent.parent

EMOJI_PATTERN = re.compile(
    "["
    "\U0001F300-\U0001FAFF"
    "\U00002600-\U000027BF"
    "]+",
    flags=re.UNICODE,
)


class TestKeToanGilV3(unittest.TestCase):
    def test_data_files_integrity(self):
        regs = load_regulations()
        self.assertGreaterEqual(len(regs), 16)

        found_groups = {r.get("categoryLabel") for r in regs}
        self.assertEqual(found_groups, set(LAW_GROUPS))

        reg_ids = {r["id"] for r in regs}
        for fid in FEATURED_REG_IDS:
            self.assertIn(fid, reg_ids)

        for r in regs:
            self.assertTrue(r.get("highlights"), f"Missing highlights in {r['id']}")
            self.assertTrue(r.get("diffs"), f"Missing diffs in {r['id']}")
            self.assertTrue(r.get("riskAndPenalty"), f"Missing riskAndPenalty in {r['id']}")
            for d in r["diffs"]:
                self.assertTrue(d.get("action"), f"Missing diff action in {r['id']}")

        accounts = load_accounts_mapping()
        self.assertGreaterEqual(len(accounts), 25)
        codes_99 = {a["tt99_code"] for a in accounts}
        for required_code in ("111", "112", "131", "156", "215", "242", "331", "3387", "511", "642"):
            self.assertIn(required_code, codes_99)

    def test_search_and_effective_status(self):
        self.assertEqual(strip_accents("Hóa đơn điện tử 5 triệu đồng"), "hoa don dien tu 5 trieu dong")
        regs = load_regulations()
        gtgt = next(r for r in regs if r["id"] == "gtgt2025")
        self.assertTrue(regulation_matches_query(gtgt, "5 trieu"))
        self.assertTrue(regulation_matches_query(gtgt, "181/2025"))
        self.assertFalse(regulation_matches_query(gtgt, "giao dich lien ket"))
        self.assertIn("5", tokenize_query("5 trieu"))
        self.assertIn("tu", tokenize_query("hoa don dien tu"))

        # Kiểm tra xếp hạng liên quan ở Tab 2
        self.assertEqual(search_and_rank_regulations(regs, "5 trieu")[0]["id"], "gtgt2025")
        self.assertEqual(search_and_rank_regulations(regs, "cham nop")[0]["id"], "nd125")
        self.assertEqual(search_and_rank_regulations(regs, "tt 99")[0]["id"], "tt99")
        self.assertEqual(search_and_rank_regulations(regs, "hoa don sai sot")[0]["id"], "nd70")

        st_up, lbl_up = get_effective_status("01/01/2026", as_of=date(2025, 12, 1))
        self.assertEqual(st_up, "upcoming")
        self.assertIn("31 ngày", lbl_up)

        st_act, lbl_act = get_effective_status("01/01/2026", as_of=date(2026, 2, 1))
        self.assertEqual(st_act, "active")
        self.assertEqual(lbl_act, "Đang có hiệu lực")

    def test_tax_calendar_working_day_and_severity(self):
        # 30/04/2026 (Lễ) -> 01/05 (Lễ) -> 02/05 (T7) -> 03/05 (CN) -> 04/05/2026 (Thứ 2)
        eff, note = adjust_deadline_working_day(date(2026, 4, 30))
        self.assertEqual(eff, date(2026, 5, 4))
        self.assertIn("04/05/2026", note)

        # 31/05/2026 (Chủ nhật) -> 01/06/2026
        eff2, note2 = adjust_deadline_working_day(date(2026, 5, 31))
        self.assertEqual(eff2, date(2026, 6, 1))
        self.assertIn("Chủ nhật", note2)

        self.assertEqual(classify_deadline_severity(0)[2], "#B91C1C")
        self.assertEqual(classify_deadline_severity(5)[2], "#B91C1C")
        self.assertEqual(classify_deadline_severity(6)[2], "#B45309")
        self.assertEqual(classify_deadline_severity(15)[2], "#B45309")
        self.assertEqual(classify_deadline_severity(16)[2], "#0F766E")

        milestones = get_next_key_milestones(ref_date=date(2026, 5, 10))
        self.assertEqual(len(milestones), 4)
        self.assertEqual(
            {m["type"] for m in milestones},
            {"monthly_tax", "quarterly_tax", "monthly_bhxh", "annual_settlement"},
        )

        upcoming = get_upcoming_deadlines(ref_date=date(2026, 5, 10), horizon_days=120)
        self.assertGreaterEqual(len(upcoming), 6)
        self.assertTrue(any(u["type"] == "annual_settlement" for u in upcoming))

    def test_kcn_gilimex_periodic_reports_calendar_and_catalog(self):
        full_year = get_upcoming_deadlines(ref_date=date(2026, 1, 1), horizon_days=365)
        found_cats = {ev["category"] for ev in full_year}
        self.assertEqual(found_cats, set(REPORT_CATEGORIES.keys()))

        # Kiểm tra lọc theo từng nhóm
        for cat_key in REPORT_CATEGORIES:
            filtered = get_upcoming_deadlines(ref_date=date(2026, 1, 1), horizon_days=365, category=cat_key)
            self.assertTrue(filtered, f"Expected events for category {cat_key}")
            self.assertTrue(all(ev["category"] == cat_key for ev in filtered))

        # Kiểm tra các mốc pháp định đặc thù KCN Gilimex Bắc Ninh trong năm 2026
        by_type: dict[str, list[dict]] = {}
        for ev in full_year:
            by_type.setdefault(ev["type"], []).append(ev)

        # Báo cáo BVMT Chủ đầu tư KCN: hạn gốc 20/01/2026 & Phí BVMT nước thải công nghiệp 4 quý (NĐ 346/2025)
        self.assertEqual(by_type["env_annual_kcn"][0]["nominal_date"], date(2026, 1, 20))
        self.assertEqual(
            {e["nominal_date"] for e in by_type["env_wastewater_fee"]},
            {date(2026, 1, 20), date(2026, 4, 20), date(2026, 7, 20), date(2026, 10, 20)},
        )
        self.assertIn("346/2025", by_type["env_wastewater_fee"][0]["legal_basis"])
        # Báo cáo tài nguyên nước: 30/01/2026
        self.assertEqual(by_type["water_resource_y"][0]["nominal_date"], date(2026, 1, 30))
        # Báo cáo BĐS năm: 15/01/2026; Báo cáo giám sát đầu tư năm: 10/02/2026; 6 tháng: 10/07/2026
        self.assertEqual(by_type["re_market_y"][0]["nominal_date"], date(2026, 1, 15))
        self.assertEqual(by_type["kcn_supervision_y"][0]["nominal_date"], date(2026, 2, 10))
        self.assertEqual(by_type["kcn_supervision_6m"][0]["nominal_date"], date(2026, 7, 10))
        # Tiền thuê đất kỳ 1 (31/05/2026 -> CN -> dời sang 01/06/2026) & kỳ 2 (31/10/2026 -> T7 -> 02/11/2026)
        self.assertEqual(by_type["land_rent_p1"][0]["nominal_date"], date(2026, 5, 31))
        self.assertEqual(by_type["land_rent_p1"][0]["effective_date"], date(2026, 6, 1))
        self.assertEqual(by_type["land_rent_p2"][0]["nominal_date"], date(2026, 10, 31))
        self.assertEqual(by_type["land_rent_p2"][0]["effective_date"], date(2026, 11, 2))
        # Thuế SDĐPNN: 31/10/2026
        self.assertEqual(by_type["land_non_agri_tax"][0]["nominal_date"], date(2026, 10, 31))
        # Báo cáo sử dụng lao động 6 tháng (05/06 & 05/12) và PCCC 6 tháng (15/06 & 15/12, NĐ 105/2025)
        self.assertEqual({e["nominal_date"] for e in by_type["labor_usage_6m"]}, {date(2026, 6, 5), date(2026, 12, 5)})
        self.assertEqual({e["nominal_date"] for e in by_type["pccc_6m"]}, {date(2026, 6, 15), date(2026, 12, 15)})
        self.assertIn("105/2025", by_type["pccc_6m"][0]["legal_basis"])
        # Hợp nhất BCTC 4 quý (gồm cả Quý IV ngày 20/01) & bán niên Tập đoàn GIL: 14/08/2026
        self.assertEqual(
            {e["nominal_date"] for e in by_type["group_consol_q"]},
            {date(2026, 1, 20), date(2026, 4, 20), date(2026, 7, 20), date(2026, 10, 20)},
        )
        self.assertEqual(by_type["group_consol_6m"][0]["nominal_date"], date(2026, 8, 14))

        # Kiểm tra danh mục tổng hợp báo cáo định kỳ KCN
        catalog = get_kcn_periodic_report_catalog()
        self.assertGreaterEqual(len(catalog), 16)
        for item in catalog:
            for k in ("category_label", "name", "frequency", "deadline", "recipient", "legal_basis", "note"):
                self.assertTrue(item.get(k), f"Missing {k} in catalog item {item}")
                self.assertIsNone(EMOJI_PATTERN.search(str(item[k])))

        # Kiểm tra category không hợp lệ trả về tất cả (safe fallback)
        fallback_events = get_upcoming_deadlines(ref_date=date(2026, 1, 1), horizon_days=30, category="invalid_cat")
        self.assertTrue(fallback_events)

        # Kiểm tra 3 văn bản mới & RAG cho câu hỏi báo cáo định kỳ KCN
        regs = load_regulations()
        reg_ids = {r["id"] for r in regs}
        for rid in ("nd94bds", "nd54nuoc", "tt96cbtt"):
            self.assertIn(rid, reg_ids)
        accs = load_accounts_mapping()
        res_kcn = answer_question(SAMPLE_QUESTIONS[-1], regs, accs, api_key="")
        self.assertEqual(res_kcn["mode"], "local")
        self.assertTrue(
            any(r["id"] in {"dt61nd29", "nd35kcn", "bvmt2020", "nd94bds", "tt96cbtt"} for r in res_kcn["cited_regs"])
        )

    def test_tool1_accounts_mapping_search(self):
        accounts = load_accounts_mapping()
        res_215 = search_accounts_mapping("215", accounts)
        self.assertEqual(res_215[0]["tt99_code"], "215")

        res_text = search_accounts_mapping("tai san sinh hoc", accounts)
        self.assertEqual(res_text[0]["tt99_code"], "215")

        res_242 = search_accounts_mapping("chi phi tra truoc", accounts)
        self.assertEqual(res_242[0]["tt99_code"], "242")

        res_new = search_accounts_mapping("", accounts, change_filter="Bổ sung mới")
        self.assertTrue(all(a["change_type"] == "Bổ sung mới" for a in res_new))
        self.assertEqual(search_accounts_mapping("khong ton tai xyz123", accounts), [])

    def test_tool2_vat_deduction_boundary_cases(self):
        valid_inv = INVOICE_STATUSES[0]
        err_inv = INVOICE_STATUSES[1]
        missing_inv = INVOICE_STATUSES[2]

        # Biên 4.999.000 đ tiền mặt -> ĐỦ điều kiện
        r_below = check_vat_deduction_v3(4_999_000, "Tiền mặt", valid_inv)
        self.assertTrue(r_below["eligible"])
        self.assertEqual(r_below["status_level"], "ok")

        # Biên đúng 5.000.000 đ tiền mặt -> KHÔNG đủ điều kiện
        r_exact = check_vat_deduction_v3(5_000_000, "Tiền mặt", valid_inv)
        self.assertFalse(r_exact["eligible"])
        self.assertEqual(r_exact["status_level"], "fail")

        # Đúng 5.000.000 đ chuyển khoản -> ĐỦ điều kiện
        r_bank = check_vat_deduction_v3(5_000_000, "Chuyển khoản ngân hàng", valid_inv)
        self.assertTrue(r_bank["eligible"])

        # Đúng 5.000.000 đ bù trừ công nợ -> ĐỦ điều kiện (kèm checklist biên bản)
        r_offset = check_vat_deduction_v3(5_000_000, "Bù trừ công nợ", valid_inv)
        self.assertTrue(r_offset["eligible"])
        self.assertTrue(any("Biên bản đối chiếu" in x for x in r_offset["document_checklist"]))

        # Nộp tiền mặt trực tiếp vào TK bên bán >= 5tr -> KHÔNG đủ điều kiện
        r_cash_bank = check_vat_deduction_v3(6_000_000, "Nộp tiền mặt vào tài khoản bên bán", valid_inv)
        self.assertFalse(r_cash_bank["eligible"])

        # Gộp cùng ngày cùng NCC >= 5tr trả tiền mặt -> KHÔNG đủ điều kiện
        r_bundled = check_vat_deduction_v3(3_000_000, "Tiền mặt", valid_inv, same_day_total_vnd=5_000_000)
        self.assertFalse(r_bundled["eligible"])

        # Hóa đơn sai sót chưa xử lý -> CHƯA đủ điều kiện kể cả dưới 5 triệu
        r_err = check_vat_deduction_v3(2_000_000, "Chuyển khoản ngân hàng", err_inv)
        self.assertFalse(r_err["eligible"])
        self.assertEqual(r_err["status_level"], "warn")

        # Giá trị 0 đ -> cảnh báo chưa đủ dữ liệu
        r_zero = check_vat_deduction_v3(0, "Tiền mặt", valid_inv)
        self.assertFalse(r_zero["eligible"])
        self.assertEqual(r_zero["status_level"], "warn")

        # Hóa đơn sai sót + tiền mặt >= 5 triệu -> fail (vi phạm đồng thời 2 điều kiện)
        r_err_cash = check_vat_deduction_v3(6_000_000, "Tiền mặt", err_inv)
        self.assertFalse(r_err_cash["eligible"])
        self.assertEqual(r_err_cash["status_level"], "fail")

        # Không có hóa đơn -> KHÔNG đủ điều kiện
        r_missing = check_vat_deduction_v3(2_000_000, "Chuyển khoản ngân hàng", missing_inv)
        self.assertFalse(r_missing["eligible"])
        self.assertEqual(r_missing["status_level"], "fail")

    def test_tool3_cit_and_late_payment_boundaries(self):
        self.assertEqual(calc_cit_v3(3_000_000_000, 100_000_000)["rate_pct"], 15)
        self.assertAlmostEqual(calc_cit_v3(3_000_000_000, 100_000_000)["estimated_tax_vnd"], 15_000_000.0)
        self.assertEqual(calc_cit_v3(3_000_000_001, 100_000_000)["rate_pct"], 17)
        self.assertEqual(calc_cit_v3(50_000_000_000, 100_000_000)["rate_pct"], 17)
        self.assertEqual(calc_cit_v3(50_000_000_001, 100_000_000)["rate_pct"], 20)
        self.assertEqual(calc_cit_v3(2_000_000_000, 100_000_000, has_disqualifying_related_party=True)["rate_pct"], 20)
        self.assertEqual(calc_cit_v3(2_000_000_000, 0)["estimated_tax_vnd"], 0.0)

        # Nộp đúng hạn (ngày chậm = 0) & nộp sớm
        lp_zero = calc_late_payment_v3(100_000_000, date(2026, 4, 30), date(2026, 4, 30))
        self.assertEqual(lp_zero["days_late"], 0)
        self.assertEqual(lp_zero["late_interest_vnd"], 0.0)

        lp_early = calc_late_payment_v3(100_000_000, date(2026, 4, 30), date(2026, 4, 25))
        self.assertEqual(lp_early["days_late"], 0)
        self.assertEqual(lp_early["late_interest_vnd"], 0.0)

        # Chậm 10 ngày trên 100 triệu -> 100tr * 0.03% * 10 = 300.000 đ
        lp_10 = calc_late_payment_v3(100_000_000, date(2026, 4, 20), date(2026, 4, 30))
        self.assertEqual(lp_10["days_late"], 10)
        self.assertAlmostEqual(lp_10["late_interest_vnd"], 300_000.0, places=2)

    def test_tool4_pit_progressive_and_below_deduction(self):
        # Thu nhập dưới mức giảm trừ gia cảnh -> thuế = 0
        p_zero = calc_pit_v3(10_000_000, 1_050_000, dependents=0)
        self.assertEqual(p_zero["assessable_income_vnd"], 0.0)
        self.assertEqual(p_zero["total_pit_vnd"], 0.0)
        self.assertTrue(all(b["tax_vnd"] == 0.0 for b in p_zero["breakdown"]))

        # 25tr - 2.625tr BH - 11tr bản thân - 4.4tr NPT = 6.975tr tính thuế
        # Bậc 1: 5tr * 5% = 250k; Bậc 2: 1.975tr * 10% = 197.5k -> 447.500 đ
        p_mid = calc_pit_v3(25_000_000, 2_625_000, dependents=1)
        self.assertAlmostEqual(p_mid["assessable_income_vnd"], 6_975_000.0, places=2)
        self.assertAlmostEqual(p_mid["total_pit_vnd"], 447_500.0, places=2)
        self.assertEqual(len(p_mid["breakdown"]), 7)

        # Mức giảm trừ tùy chỉnh 15.5tr / 6.2tr
        p_custom = calc_pit_v3(25_000_000, 2_625_000, dependents=1, personal_deduction_vnd=15_500_000, dependent_deduction_vnd=6_200_000)
        self.assertAlmostEqual(p_custom["assessable_income_vnd"], 675_000.0, places=2)
        self.assertAlmostEqual(p_custom["total_pit_vnd"], 33_750.0, places=2)

    def test_tab4_rag_offline_and_fallback(self):
        regs = load_regulations()
        accs = load_accounts_mapping()

        self.assertEqual(
            normalize_question_key("Hóa đơn 6 triệu trả tiền mặt?"),
            normalize_question_key("hoa don 6 trieu tra tien mat"),
        )
        self.assertEqual(resolve_gemini_api_key(None), "")

        # Không có API key -> fallback tra cứu nội bộ mượt, đúng 3 mục
        res1 = answer_question(SAMPLE_QUESTIONS[0], regs, accs, api_key="")
        self.assertEqual(res1["mode"], "local")
        self.assertIn("### 1. Kết luận", res1["answer_md"])
        self.assertIn("### 2. Căn cứ pháp lý", res1["answer_md"])
        self.assertIn("### 3. Hướng xử lý / Bút toán đề xuất", res1["answer_md"])
        self.assertIn("gtgt2025", [r["id"] for r in res1["cited_regs"]])

        res2 = answer_question(SAMPLE_QUESTIONS[1], regs, accs, api_key="")
        self.assertIn("nd125", [r["id"] for r in res2["cited_regs"]])

        res3 = answer_question(SAMPLE_QUESTIONS[2], regs, accs, api_key="")
        self.assertIn("tt99", [r["id"] for r in res3["cited_regs"]])

        # Lỗi Gemini API -> fallback mượt không raise exception
        with patch("services.search_rag._call_gemini", side_effect=RuntimeError("Network error")):
            res_err = answer_question(SAMPLE_QUESTIONS[0], regs, accs, api_key="fake-key")
        self.assertEqual(res_err["mode"], "local")
        self.assertIn("chế độ tra cứu nội bộ", res_err["notice"])

        # Gemini API thành công -> mode == "ai"
        mock_reply = "### 1. Kết luận\nKhông được khấu trừ.\n\n### 2. Căn cứ pháp lý\nĐiều 26 NĐ 181/2025.\n\n### 3. Hướng xử lý / Bút toán đề xuất\nChuyển khoản."
        with patch("services.search_rag._call_gemini", return_value=mock_reply):
            res_ai = answer_question(SAMPLE_QUESTIONS[0], regs, accs, api_key="fake-key")
        self.assertEqual(res_ai["mode"], "ai")
        self.assertEqual(res_ai["answer_md"], mock_reply)

    def test_notifier_no_emoji_and_safe_empty(self):
        self.assertIn("iPhone", parse_device_info("Mozilla/5.0 (iPhone) Safari/604.1"))
        msg = build_visit_message(visit_number=3, user_agent="Mozilla/5.0 (Windows NT 10.0) Chrome/130.0 Safari/537.36")
        self.assertIn("#3", msg)
        self.assertIsNone(EMOJI_PATTERN.search(msg))
        self.assertFalse(send_telegram_visit_alert_async("", "", 1))

    def test_ui_compliance_zero_emoji_and_no_forbidden_controls(self):
        files_to_scan = [
            ROOT_DIR / "app.py",
            ROOT_DIR / "services" / "data_loader.py",
            ROOT_DIR / "services" / "tax_calendar.py",
            ROOT_DIR / "services" / "calculators.py",
            ROOT_DIR / "services" / "search_rag.py",
            ROOT_DIR / "services" / "notifier.py",
        ]
        for fpath in files_to_scan:
            text = fpath.read_text(encoding="utf-8")
            match = EMOJI_PATTERN.search(text)
            self.assertIsNone(match, f"Found emoji in {fpath.name}: {match.group(0) if match else ''}")

        app_code = (ROOT_DIR / "app.py").read_text(encoding="utf-8")
        self.assertNotIn("file_uploader", app_code)
        self.assertNotIn("st.sidebar", app_code)
        self.assertNotIn("feedparser", app_code)
        self.assertNotIn("Nhập GEMINI_API_KEY", app_code)
        self.assertNotIn("use_container_width", app_code)
        self.assertEqual(format_vnd(5_000_000), "5.000.000 đ")

    def test_streamlit_apptest_all_4_tabs(self):
        try:
            from streamlit.testing.v1 import AppTest
        except ImportError:
            self.skipTest("streamlit not installed in this Python interpreter")

        at = AppTest.from_file(str(ROOT_DIR / "app.py"), default_timeout=15)
        at.run()
        self.assertFalse(at.exception)
        self.assertFalse(at.error)

        # Tab 1: tương tác bộ lọc nhóm báo cáo định kỳ & phạm vi theo dõi
        for cat in ("env_safety", "labor_group", "land", "all"):
            at.selectbox(key="cal_category_filter").set_value(cat)
            at.selectbox(key="cal_horizon_filter").set_value(365).run()
            self.assertFalse(at.exception)
            self.assertFalse(at.error)

        # Tab 1 -> Tab 2 jump
        at.button(key="open_reg_tt99").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["nav_tab"], "Tra cứu Thông tư")
        self.assertEqual(at.session_state["selected_reg_id"], "tt99")

        # Tab 2 search + auto-select top ranked result
        at.text_input(key="reg_search_query").set_value("5 trieu").run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["selected_reg_id"], "gtgt2025")

        at.text_input(key="reg_search_query").set_value("cham nop").run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["selected_reg_id"], "nd125")

        # Tab 3 all 4 tools
        at.radio(key="nav_tab").set_value("Công cụ nghiệp vụ").run()
        self.assertFalse(at.exception)
        for tool_name in (
            "Kiểm tra khấu trừ GTGT (5 triệu)",
            "Thuế TNDN & Tiền chậm nộp",
            "Tính nhanh Thuế TNCN",
        ):
            at.radio(key="tool_selector").set_value(tool_name).run()
            self.assertFalse(at.exception)

        # Tab 4 Q&A offline fallback (no GEMINI_API_KEY)
        at.radio(key="nav_tab").set_value("Hỏi đáp pháp chế").run()
        self.assertFalse(at.exception)
        at.button(key="sample_q_0").click().run()
        self.assertFalse(at.exception)
        self.assertFalse(at.error)
        at.button(key="sample_q_5").click().run()
        self.assertFalse(at.exception)
        self.assertFalse(at.error)


if __name__ == "__main__":
    unittest.main()
