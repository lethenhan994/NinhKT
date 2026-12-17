from datetime import date
import json
import re
from pathlib import Path
from typing import Any

from services.auto_sync import extract_doc_code, extract_effective_date, infer_category, infer_issuer
from services.daily_playbooks import match_playbooks_ranked
from services.search_utils import build_official_fulltext_links, strip_accents, tokenize_query


def _call_gemini(api_key: str, prompt: str, model: str = "gemini-2.5-flash") -> str:
    from google import genai

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=model,
        contents=prompt,
    )
    return (response.text or "").strip()


def answer_question_offline(question: str, regulations: list[dict[str, Any]]) -> tuple[str, list[str]]:
    """Tra cứu kho nội bộ không dấu, có trọng số theo số hiệu, từ khóa, điểm mới và đối chiếu."""
    q_norm = strip_accents(question)
    tokens = tokenize_query(question)

    scored: list[tuple[int, dict[str, Any]]] = []
    for reg in regulations:
        score = 0
        code_norm = strip_accents(reg.get("code", ""))
        title_norm = strip_accents(reg.get("title", ""))
        summary_norm = strip_accents(reg.get("summary", ""))
        tip_norm = strip_accents(reg.get("accountingTip", ""))
        highlights_norm = strip_accents(" ".join(reg.get("highlights") or []))
        diffs_norm = strip_accents(
            " ".join(
                f"{d.get('topic', '')} {d.get('citation', '')} {d.get('oldRule', '')} {d.get('newRule', '')}"
                for d in (reg.get("diffs") or [])
                if isinstance(d, dict)
            )
        )

        if code_norm and code_norm in q_norm:
            score += 14

        for kw in reg.get("keywords") or []:
            kw_norm = strip_accents(str(kw))
            if kw_norm and kw_norm in q_norm:
                score += 5

        for tok in tokens:
            if tok in code_norm:
                score += 6
            if tok in title_norm:
                score += 3
            if tok in summary_norm:
                score += 2
            if tok in highlights_norm:
                score += 2
            if tok in diffs_norm:
                score += 2
            if tok in tip_norm:
                score += 1

        if score > 0:
            scored.append((score, reg))

    scored.sort(key=lambda x: x[0], reverse=True)
    matched_playbooks = match_playbooks_ranked(question, limit=1) if tokens else []

    if scored or matched_playbooks:
        top_regs = [r for _, r in scored[:3]]
        lines: list[str] = []

        if matched_playbooks:
            pb = matched_playbooks[0]
            lines.append(
                f"### Hướng dẫn xử lý nhanh — {pb['domain']}\n"
                f"**Tình huống:** {pb['title']} (Căn cứ: `{pb['doc_code']}`)\n\n"
                f"**Kết luận áp dụng:** {pb['verdict']}\n\n"
                f"**Định khoản Nợ / Có tham khảo:**\n```text\n{pb['accounting_entry']}\n```\n"
            )

        for reg in top_regs:
            lines.append(
                f"### {reg['code']} — {reg['title']}\n"
                f"*{reg['categoryLabel']} · Cơ quan ban hành: {reg.get('issuer', '')} · Hiệu lực: **{reg['effectiveDate']}***\n\n"
                f"{reg['summary']}\n"
            )
            if reg.get("highlights"):
                lines.append("**Điểm trọng yếu:**\n" + "\n".join(f"- {h}" for h in reg["highlights"][:4]))
            if reg.get("diffs"):
                lines.append("\n**Đối chiếu Quy định Cũ ↔ Mới:**")
                for d in reg["diffs"][:2]:
                    cite = f" ({d['citation']})" if d.get("citation") else ""
                    lines.append(
                        f"- **{d.get('topic', 'Nội dung sửa đổi')}{cite}:**\n"
                        f"  - *Trước đây:* {d.get('oldRule', '')}\n"
                        f"  - *Mới áp dụng:* {d.get('newRule', '')}"
                    )
            if reg.get("accountingTip"):
                lines.append(f"\n> **Lưu ý thực hành:** {reg['accountingTip']}")
            ft_links = build_official_fulltext_links(reg["code"], reg["title"])
            if ft_links:
                link_md = " · ".join(f"[{lbl} ↗]({url})" for lbl, url in ft_links)
                lines.append(f"\n*Đối chiếu toàn văn gốc:* {link_md}")
            lines.append("\n---\n")

        return "\n".join(lines).strip().rstrip("-").strip(), [r["id"] for r in top_regs]

    return (
        "Không tìm thấy điều khoản khớp trực tiếp trong kho văn bản hiện hành. "
        "Vui lòng nhập từ khóa cụ thể hơn (ví dụ: `99/2025`, `181/2025`, `204/2025`, `67/2025`, `20/2025`, `41/2024`, `103/2024`, `3387`, `hoa don 5 trieu`, `lai vay`).",
        [],
    )


def answer_question_with_ai(
    question: str,
    regulations: list[dict[str, Any]],
    api_key: str | None = None,
) -> tuple[str, list[str], str]:
    """Returns (answer_markdown, cited_ids, mode_label)."""
    if not api_key or not api_key.strip():
        ans, cits = answer_question_offline(question, regulations)
        return ans, cits, "Tra cứu kho nội bộ"

    context_blocks = []
    for r in regulations:
        bullets = "; ".join(r.get("highlights", [])[:4])
        tip = r.get("accountingTip", "")
        context_blocks.append(
            f"[{r['id']}] {r['code']} | {r['title']} | Hiệu lực: {r['effectiveDate']} | "
            f"Tóm tắt: {r['summary']} | Điểm mới: {bullets} | Lưu ý: {tip}"
        )
    context_text = "\n".join(context_blocks)

    prompt = f"""Bạn là chuyên viên tư vấn pháp chế kế toán – thuế tại hệ thống Kế toán Gil.
Trả lời ngắn gọn, chuẩn mực, khách quan bằng tiếng Việt dựa trên kho văn bản pháp luật dưới đây.

KHO VĂN BẢN:
{context_text}

CÂU HỎI:
{question}

Yêu cầu:
- Trình bày trực diện: căn cứ pháp lý (số hiệu, điều, khoản, ngày hiệu lực) và kết luận áp dụng thực tế.
- Chỉ trả lời trong phạm vi căn cứ hiện có; nếu thiếu dữ liệu thì nêu rõ.
- Không dùng lời mở đầu xã giao.
- Nếu trích dẫn văn bản trong kho, thêm dòng cuối cùng: CITATIONS: id1, id2"""

    try:
        raw = _call_gemini(api_key.strip(), prompt)
        cited_ids = []
        match = re.search(r"CITATIONS:\s*([^\n]+)", raw, re.IGNORECASE)
        if match:
            raw_ids = [x.strip(" []") for x in match.group(1).split(",")]
            valid_ids = {r["id"] for r in regulations}
            cited_ids = [i for i in raw_ids if i in valid_ids]
            raw = raw[: match.start()].strip()
        return raw, cited_ids, "Phân tích chuyên sâu"
    except Exception as exc:
        ans, cits = answer_question_offline(question, regulations)
        return (
            f"*(Không kết nối được dịch vụ phân tích: {exc}. Chuyển sang chế độ tra cứu kho nội bộ.)*\n\n" + ans,
            cits,
            "Tra cứu kho nội bộ",
        )


def summarize_text_offline(raw_text: str, source_hint: str = "") -> dict[str, Any]:
    """Trích xuất tự động siêu dữ liệu văn bản QPPL hoàn toàn nội bộ (không cần API key)."""
    cleaned_lines = [ln.strip() for ln in (raw_text or "").splitlines() if ln.strip()]
    head_text = "\n".join(cleaned_lines[:40])
    code = extract_doc_code(head_text) or extract_doc_code(source_hint) or Path(source_hint or "VANBAN").stem[:32]
    title = next((ln for ln in cleaned_lines[:12] if len(ln) >= 20), source_hint or code)[:200]
    cat = infer_category(head_text)
    issuer = infer_issuer(code, head_text)
    eff_date = extract_effective_date(raw_text[:8000])
    summary = " ".join(cleaned_lines[:8])[:600]
    highlights = [ln[:180] for ln in cleaned_lines[:4] if len(ln) >= 15] or [title]
    return {
        "code": code,
        "title": title,
        "issuer": issuer,
        "category": cat,
        "issueDate": date.today().strftime("%d/%m/%Y"),
        "effectiveDate": eff_date,
        "impactLevel": "Cao",
        "replaces": "Quy định liên quan trước đây",
        "summary": summary,
        "highlights": highlights,
        "accountingTip": "Đối chiếu toàn văn bản PDF gốc đính kèm tại Lớp 3 trước khi hạch toán.",
        "checklist": [{"text": f"Rà soát điều khoản áp dụng của {code} cho đơn vị"}],
        "keywords": [code.lower(), cat],
    }


def summarize_text_to_regulation(
    raw_text: str,
    api_key: str,
    source_hint: str = "",
) -> dict[str, Any]:
    trimmed = raw_text[:18000]
    prompt = f"""Bạn là chuyên viên pháp chế kế toán – thuế Việt Nam.
Đọc văn bản dưới đây và trích xuất thành ĐÚNG 1 JSON object hợp lệ (không bọc ```json, không giải thích) gồm các trường:
{{
  "code": "Số hiệu văn bản",
  "title": "Tên đầy đủ của văn bản",
  "issuer": "Cơ quan ban hành",
  "category": "Một trong: ke-toan, hoa-don, thue-gtgt, thue-tndn, thue-tncn, quan-ly-thue, xu-phat, tmdt-nha-thau, lao-dong-bhxh",
  "issueDate": "DD/MM/YYYY hoặc Đang cập nhật",
  "effectiveDate": "DD/MM/YYYY hoặc Đang cập nhật",
  "impactLevel": "Rất cao hoặc Cao hoặc Trung bình",
  "replaces": "Văn bản bị thay thế/sửa đổi",
  "summary": "Tóm tắt súc tích 2-3 câu cho kế toán",
  "highlights": ["Điểm mới 1", "Điểm mới 2", "Điểm mới 3"],
  "accountingTip": "Lưu ý hạch toán và tuân thủ thực tế",
  "diffs": [
    {{"topic": "Nội dung thay đổi", "citation": "Điều/Khoản", "oldRule": "Quy định cũ", "newRule": "Quy định mới"}}
  ],
  "checklist": [
    {{"text": "Đầu việc cần thực hiện 1"}},
    {{"text": "Đầu việc cần thực hiện 2"}}
  ],
  "keywords": ["từ khóa 1", "từ khóa 2"]
}}

NGUỒN: {source_hint}
NỘI DUNG:
{trimmed}
"""
    raw = _call_gemini(api_key.strip(), prompt)
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.IGNORECASE)
    return json.loads(cleaned)
