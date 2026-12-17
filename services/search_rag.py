import os
import re
from typing import Any

from services.data_loader import strip_accents, tokenize_query

SAMPLE_QUESTIONS: list[str] = [
    "Hóa đơn 6 triệu thanh toán tiền mặt có được khấu trừ GTGT không?",
    "Chậm nộp tờ khai thuế 15 ngày bị phạt bao nhiêu?",
    "Lưu ý chuyển đổi số dư tài khoản sang TT 99/2025",
    "Vay ngân hàng thương mại có bị khống chế lãi vay 30% EBITDA không?",
    "Thuế suất TNDN 15% và 17% theo Luật 67/2025 áp dụng cho doanh nghiệp nào?",
    "Chủ đầu tư hạ tầng KCN Gilimex Bắc Ninh phải nộp những báo cáo định kỳ nào?",
]

SYSTEM_INSTRUCTION = """Bạn là chuyên viên pháp chế kế toán - thuế doanh nghiệp Việt Nam.
Quy tắc bắt buộc:
- Trả lời ngắn gọn, trực diện, không chào hỏi kiểu chatbot, không dùng emoji.
- Chỉ dựa trên NGỮ CẢNH PHÁP LÝ và BẢNG TÀI KHOẢN được cung cấp. Tuyệt đối không bịa số hiệu văn bản, điều hoặc khoản không có trong ngữ cảnh. Nếu ngữ cảnh chưa đủ thông tin, nêu rõ phạm vi chưa có dữ liệu.
- Bắt buộc trình bày đúng 3 mục sau theo định dạng Markdown:
### 1. Kết luận
(Trả lời thẳng câu hỏi trong 1-3 câu)

### 2. Căn cứ pháp lý
(Liệt kê số hiệu văn bản, điều/khoản, ngày hiệu lực có trong ngữ cảnh)

### 3. Hướng xử lý / Bút toán đề xuất
(Các bước thực hiện cụ thể cho kế toán và ví dụ định khoản Nợ/Có nếu liên quan)"""


def resolve_gemini_api_key(st_secrets: Any = None) -> str:
    """Đọc ngầm GEMINI_API_KEY từ st.secrets hoặc biến môi trường. Không bao giờ báo lỗi."""
    key = ""
    if st_secrets is not None:
        try:
            key = str(st_secrets.get("GEMINI_API_KEY", "") or "").strip()
        except Exception:
            key = ""
    if not key:
        key = os.environ.get("GEMINI_API_KEY", "").strip()
    return key


def normalize_question_key(question: str) -> str:
    """Chuẩn hóa câu hỏi để làm khóa cache @st.cache_data(ttl=3600)."""
    norm = strip_accents(question)
    norm = re.sub(r"[^a-z0-9/.\s-]+", " ", norm)
    return re.sub(r"\s+", " ", norm).strip()


def _score_regulation(q_norm: str, tokens: list[str], reg: dict[str, Any]) -> int:
    score = 0
    code_norm = strip_accents(reg.get("code", ""))
    title_norm = strip_accents(reg.get("title", ""))
    cat_norm = strip_accents(reg.get("categoryLabel", ""))
    summary_norm = strip_accents(reg.get("summary", ""))
    risk_norm = strip_accents(reg.get("riskAndPenalty", ""))
    tip_norm = strip_accents(reg.get("accountingTip", ""))
    highlights_norm = strip_accents(" ".join(reg.get("highlights") or []))
    diffs_norm = strip_accents(
        " ".join(
            f"{d.get('topic', '')} {d.get('citation', '')} {d.get('oldRule', '')} {d.get('newRule', '')} {d.get('action', '')}"
            for d in (reg.get("diffs") or [])
            if isinstance(d, dict)
        )
    )

    if code_norm and code_norm in q_norm:
        score += 18

    for kw in reg.get("keywords") or []:
        kw_norm = strip_accents(str(kw))
        if kw_norm and kw_norm in q_norm:
            score += 6

    for tok in tokens:
        if tok in code_norm:
            score += 8
        if tok in title_norm:
            score += 4
        if tok in cat_norm:
            score += 2
        if tok in summary_norm:
            score += 3
        if tok in highlights_norm:
            score += 3
        if tok in diffs_norm:
            score += 3
        if tok in risk_norm:
            score += 3
        if tok in tip_norm:
            score += 2

    # Tăng điểm theo ngữ cảnh nghiệp vụ phổ biến
    if any(k in q_norm for k in ("tien mat", "5 trieu", "6 trieu", "khau tru gtgt")) and reg.get("id") == "gtgt2025":
        score += 12
    if any(k in q_norm for k in ("cham nop", "phat", "to khai")) and reg.get("id") == "nd125":
        score += 12
    if any(k in q_norm for k in ("tt 99", "99/2025", "tai khoan", "so du")) and reg.get("id") == "tt99":
        score += 12
    if any(k in q_norm for k in ("ebitda", "lai vay", "lien ket", "20/2025")) and reg.get("id") == "nd20":
        score += 12
    if any(k in q_norm for k in ("15%", "17%", "67/2025", "thue suat tndn")) and reg.get("id") == "tndn2025":
        score += 12
    if any(k in q_norm for k in ("bao cao dinh ky", "kcn", "gilimex", "bql")) and reg.get("id") in (
        "dt61nd29",
        "nd35kcn",
        "bvmt2020",
        "nd94bds",
        "tt96cbtt",
    ):
        score += 8
    if any(k in q_norm for k in ("bat dong san", "94/2024", "so xay dung")) and reg.get("id") == "nd94bds":
        score += 12
    if any(k in q_norm for k in ("346/2025", "53/2020", "phi bvmt", "nuoc thai cong nghiep")) and reg.get("id") == "bvmt2020":
        score += 12
    if any(k in q_norm for k in ("pccc", "pc04", "tai nguyen nuoc", "54/2024", "55/2024", "105/2025")) and reg.get("id") == "nd54nuoc":
        score += 12
    if any(k in q_norm for k in ("hop nhat", "niem yet", "96/2020", "ban nien", "soat xet")) and reg.get("id") == "tt96cbtt":
        score += 12

    return score


def _score_account(q_norm: str, tokens: list[str], acc: dict[str, Any]) -> int:
    score = 0
    c200 = strip_accents(acc.get("tt200_code", ""))
    c99 = strip_accents(acc.get("tt99_code", ""))
    n200 = strip_accents(acc.get("tt200_name", ""))
    n99 = strip_accents(acc.get("tt99_name", ""))
    note = strip_accents(acc.get("change_note", ""))
    ex = strip_accents(acc.get("journal_example", ""))
    kws = [strip_accents(k) for k in (acc.get("keywords") or [])]

    for tok in tokens:
        if tok == c200 or tok == c99:
            score += 20
        elif len(tok) >= 3 and (tok in c200 or tok in c99):
            score += 10
        if tok in n200 or tok in n99:
            score += 4
        if tok in note or tok in ex:
            score += 2

    for kw in kws:
        if kw and kw in q_norm:
            score += 5

    if any(k in q_norm for k in ("chuyen doi", "so du", "tt 99", "99/2025")) and acc.get("change_type") != "Giữ nguyên mã":
        score += 4

    return score


def retrieve_top_context(
    question: str,
    regulations: list[dict[str, Any]],
    accounts: list[dict[str, Any]],
    top_regs: int = 4,
    top_accounts: int = 3,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Tìm top văn bản pháp luật và top tài khoản liên quan nhất từ kho JSON."""
    q_norm = strip_accents(question)
    tokens = tokenize_query(question)
    if not q_norm:
        return [], []

    reg_scored = []
    for r in regulations:
        s = _score_regulation(q_norm, tokens, r)
        if s > 0:
            reg_scored.append((s, r))
    reg_scored.sort(key=lambda x: x[0], reverse=True)

    acc_scored = []
    for a in accounts:
        s = _score_account(q_norm, tokens, a)
        if s > 0:
            acc_scored.append((s, a))
    acc_scored.sort(key=lambda x: x[0], reverse=True)

    return (
        [r for _, r in reg_scored[:top_regs]],
        [a for _, a in acc_scored[:top_accounts]],
    )


def _build_rag_prompt(
    question: str,
    matched_regs: list[dict[str, Any]],
    matched_accounts: list[dict[str, Any]],
) -> str:
    reg_blocks: list[str] = []
    for r in matched_regs:
        highlights = "; ".join((r.get("highlights") or [])[:4])
        diffs_text = "; ".join(
            f"{d.get('topic', '')} ({d.get('citation', '')}): Cũ: {d.get('oldRule', '')} | Mới: {d.get('newRule', '')} | Hành động: {d.get('action', '')}"
            for d in (r.get("diffs") or [])
            if isinstance(d, dict)
        )
        reg_blocks.append(
            f"- [{r.get('code', '')}] {r.get('title', '')} | Hiệu lực: {r.get('effectiveDate', '')}\n"
            f"  Tóm tắt: {r.get('summary', '')}\n"
            f"  Điểm chính: {highlights}\n"
            f"  Đối chiếu Cũ-Mới: {diffs_text}\n"
            f"  Rủi ro & Mức phạt: {r.get('riskAndPenalty', '')}"
        )

    acc_blocks: list[str] = []
    for a in matched_accounts:
        acc_blocks.append(
            f"- TK TT200 {a.get('tt200_code', '')} ({a.get('tt200_name', '')}) -> "
            f"TK TT99 {a.get('tt99_code', '')} ({a.get('tt99_name', '')}): {a.get('change_note', '')} | "
            f"Định khoản: {a.get('journal_example', '')}"
        )

    regs_section = "\n".join(reg_blocks) if reg_blocks else "Không có văn bản khớp trực tiếp."
    accs_section = "\n".join(acc_blocks) if acc_blocks else "Không có tài khoản khớp trực tiếp."

    return (
        f"NGỮ CẢNH PHÁP LÝ:\n{regs_section}\n\n"
        f"BẢNG ÁNH XẠ TÀI KHOẢN LIÊN QUAN:\n{accs_section}\n\n"
        f"TÌNH HUỐNG CẦN GIẢI ĐÁP:\n{question}"
    )


def _call_gemini(api_key: str, user_prompt: str, model: str = "gemini-2.5-flash") -> str:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=model,
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            temperature=0.2,
        ),
    )
    text = (response.text or "").strip()
    if not text:
        raise ValueError("Empty response from Gemini API")
    return text


def answer_offline(
    question: str,
    regulations: list[dict[str, Any]],
    accounts: list[dict[str, Any]],
    notice: str = "Đang hoạt động ở chế độ tra cứu nội bộ trên kho dữ liệu JSON.",
) -> dict[str, Any]:
    """Tra cứu cục bộ không dấu trên kho regulations.json và accounts_mapping.json."""
    matched_regs, matched_accs = retrieve_top_context(
        question, regulations, accounts, top_regs=3, top_accounts=2
    )

    if not matched_regs and not matched_accs:
        return {
            "mode": "local",
            "mode_label": "Tra cứu nội bộ",
            "notice": notice,
            "answer_md": (
                "### 1. Kết luận\n"
                "Không tìm thấy văn bản hoặc tài khoản khớp trực tiếp trong kho dữ liệu hiện có.\n\n"
                "### 2. Căn cứ pháp lý\n"
                "Chưa có căn cứ khớp trực tiếp với từ khóa vừa nhập.\n\n"
                "### 3. Hướng xử lý / Bút toán đề xuất\n"
                "Thử nhập lại bằng từ khóa cụ thể hơn như số hiệu văn bản (`99/2025`, `181/2025`, `70/2025`, `67/2025`, `125/2020`), "
                "số hiệu tài khoản (`131`, `215`, `3387`, `8211`) hoặc cụm từ nghiệp vụ (`5 triệu`, `chậm nộp`, `lãi vay`)."
            ),
            "cited_regs": [],
            "matched_accounts": [],
        }

    # Tạo câu trả lời cấu trúc đúng 3 mục từ dữ liệu thật trong kho JSON
    lead_reg = matched_regs[0] if matched_regs else None
    conclusions: list[str] = []
    if lead_reg:
        conclusions.append(lead_reg.get("summary", ""))
        if lead_reg.get("accountingTip"):
            conclusions.append(lead_reg["accountingTip"])
    elif matched_accs:
        a0 = matched_accs[0]
        conclusions.append(
            f"TK {a0['tt200_code']} ({a0['tt200_name']}) ánh xạ sang TK {a0['tt99_code']} ({a0['tt99_name']}): {a0['change_note']}"
        )

    legal_lines: list[str] = []
    for r in matched_regs:
        legal_lines.append(
            f"- **{r['code']}** — {r['title']} *(Hiệu lực: {r.get('effectiveDate', 'Đang cập nhật')})*"
        )
        for d in (r.get("diffs") or [])[:2]:
            cite = f" ({d['citation']})" if d.get("citation") else ""
            legal_lines.append(
                f"  - *{d.get('topic', 'Đối chiếu')}{cite}:* Cũ: {d.get('oldRule', '')} -> Mới: {d.get('newRule', '')}"
            )

    action_lines: list[str] = []
    for r in matched_regs[:2]:
        for d in (r.get("diffs") or [])[:2]:
            if d.get("action"):
                action_lines.append(f"- {d['action']}")
        if r.get("riskAndPenalty"):
            action_lines.append(f"- **Lưu ý rủi ro & mức phạt ({r['code']}):** {r['riskAndPenalty']}")

    for a in matched_accs:
        action_lines.append(
            f"- **Tài khoản TT 200 `{a['tt200_code']}` -> TT 99 `{a['tt99_code']}` ({a['tt99_name']}):** {a['change_note']}"
        )
        if a.get("journal_example"):
            action_lines.append(f"  - Định khoản tham khảo: `{a['journal_example'].replace(chr(10), ' | ')}`")

    answer_md = (
        "### 1. Kết luận\n"
        + "\n\n".join(c for c in conclusions if c)
        + "\n\n### 2. Căn cứ pháp lý\n"
        + ("\n".join(legal_lines) if legal_lines else "- Đối chiếu Phụ lục Hệ thống tài khoản Thông tư 99/2025/TT-BTC.")
        + "\n\n### 3. Hướng xử lý / Bút toán đề xuất\n"
        + "\n".join(action_lines)
    )

    return {
        "mode": "local",
        "mode_label": "Tra cứu nội bộ",
        "notice": notice,
        "answer_md": answer_md,
        "cited_regs": matched_regs,
        "matched_accounts": matched_accs,
    }


def answer_question_ai_strict(
    question: str,
    regulations: list[dict[str, Any]],
    accounts: list[dict[str, Any]],
    api_key: str,
) -> dict[str, Any]:
    """Gọi Gemini API (RAG top-k) và ném lỗi nếu kết nối thất bại để tầng cache không lưu kết quả lỗi tạm thời."""
    clean_q = str(question or "").strip()
    clean_key = str(api_key or "").strip()
    if not clean_q or not clean_key:
        raise ValueError("Missing question or API key for Gemini RAG")

    matched_regs, matched_accs = retrieve_top_context(
        clean_q, regulations, accounts, top_regs=4, top_accounts=3
    )
    user_prompt = _build_rag_prompt(clean_q, matched_regs, matched_accs)
    answer_md = _call_gemini(clean_key, user_prompt)
    return {
        "mode": "ai",
        "mode_label": "Phân tích pháp chế (Gemini RAG)",
        "notice": "",
        "answer_md": answer_md,
        "cited_regs": matched_regs,
        "matched_accounts": matched_accs,
    }


def answer_question(
    question: str,
    regulations: list[dict[str, Any]],
    accounts: list[dict[str, Any]],
    api_key: str | None = None,
) -> dict[str, Any]:
    """Cơ chế hỏi đáp 2 tầng: Gemini API (RAG top-k) nếu có key; tự động fallback tra cứu nội bộ nếu không có key hoặc lỗi."""
    clean_q = str(question or "").strip()
    if not clean_q:
        return answer_offline("", regulations, accounts)

    clean_key = str(api_key or "").strip()
    if not clean_key:
        return answer_offline(clean_q, regulations, accounts)

    try:
        return answer_question_ai_strict(clean_q, regulations, accounts, api_key=clean_key)
    except Exception:
        return answer_offline(
            clean_q,
            regulations,
            accounts,
            notice="Không thể kết nối dịch vụ phân tích trực tuyến. Đã tự động chuyển sang chế độ tra cứu nội bộ trên kho dữ liệu JSON.",
        )
