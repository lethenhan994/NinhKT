# Kế toán Gil (v3)

Ứng dụng web Streamlit tối giản, thực chiến cho đội ngũ kế toán doanh nghiệp Việt Nam dùng chung hằng ngày.

## Kiến trúc 4 Tab làm việc hằng ngày

1. **Lịch hạn & Điểm mới**:
   - Đếm ngược tự động lịch hạn nộp thuế (tháng, quý, quyết toán năm 31/03) và BHXH theo múi giờ `Asia/Ho_Chi_Minh`.
   - Tự động ghi chú ngày làm việc liền kề tiếp theo khi hạn nộp rơi vào Thứ 7, Chủ nhật hoặc ngày lễ cố định.
   - Tổng hợp 5 văn bản trọng yếu giai đoạn 2025–2026 (`TT 99/2025/TT-BTC`, `NĐ 70/2025/NĐ-CP`, `TT 32/2025/TT-BTC`, `Luật Thuế GTGT 48/2024 & NĐ 181/2025`, `Luật Thuế TNDN 67/2025/QH15`) kèm đối chiếu nhanh Cũ – Mới.
2. **Tra cứu Thông tư & Đối chiếu Cũ – Mới**:
   - Kho 36 văn bản pháp luật cốt lõi thuộc 9 nhóm luật quản lý tập trung tại `data/regulations.json`.
   - Tìm kiếm tiếng Việt có dấu và không dấu, lọc theo Nhóm luật và Trạng thái hiệu lực.
   - Hiển thị chuẩn hóa đúng 3 khối: Tóm tắt tác động, Bảng đối chiếu Cũ – Mới, Lưu ý rủi ro & Mức phạt liên quan.
3. **Công cụ nghiệp vụ hằng ngày** (chạy hoàn toàn cục bộ, không cần API):
   - Tra cứu chuyển đổi tài khoản `TT 200/2014 -> TT 99/2025/TT-BTC` (`data/accounts_mapping.json`) kèm ví dụ định khoản Nợ/Có.
   - Kiểm tra điều kiện khấu trừ thuế GTGT theo ngưỡng `5.000.000 đ` (Luật 48/2024 & NĐ 181/2025) kèm checklist chứng từ lưu hồ sơ.
   - Tính nhanh Thuế TNDN (15% / 17% / 20% theo Luật 67/2025) và Tiền chậm nộp thuế (`0,03%/ngày`).
   - Tính nhanh Thuế TNCN lũy tiến 7 bậc, hỗ trợ chọn mức giảm trừ gia cảnh hiện hành hoặc nhập mức cập nhật.
4. **Hỏi đáp tình huống pháp chế**:
   - Cơ chế 2 tầng (`services/search_rag.py`): tự động đọc `GEMINI_API_KEY` từ `st.secrets` (hoặc biến môi trường) để trả lời RAG ngắn gọn đúng 3 mục (`Kết luận`, `Căn cứ pháp lý`, `Hướng xử lý / Bút toán đề xuất`), có `@st.cache_data(ttl=3600)`.
   - Khi chưa có API key hoặc lỗi kết nối, tự động chuyển sang chế độ tra cứu cục bộ không dấu trên kho JSON mà không hiển thị lỗi.

## Cấu trúc thư mục

```text
ketoan_gil/
├── .streamlit/config.toml      # Khóa Light Mode (#FAF9F6 / #F3F2EE / #0F766E)
├── data/
│   ├── regulations.json        # Kho 36 văn bản thuộc 9 nhóm luật
│   └── accounts_mapping.json   # Bảng chuyển đổi tài khoản TT 200 -> TT 99/2025
├── services/
│   ├── data_loader.py          # Nạp JSON, chuẩn hóa không dấu, trạng thái hiệu lực
│   ├── tax_calendar.py         # Lịch hạn thuế & BHXH đếm ngược tự động
│   ├── calculators.py          # Logic 4 công cụ nghiệp vụ hằng ngày
│   ├── search_rag.py           # RAG Gemini + Fallback tìm kiếm cục bộ
│   └── notifier.py             # Thông báo truy cập Telegram đọc ngầm từ st.secrets
├── tests/test_core.py          # Bộ kiểm thử đơn vị và Streamlit AppTest
├── app.py                      # Giao diện 4 tab tối giản
└── requirements.txt            # Thư viện gọn nhẹ (streamlit, pandas, google-genai)
```

## Chạy cục bộ và kiểm thử

```bash
pip install -r requirements.txt
streamlit run app.py
```

Chạy kiểm thử:

```bash
python3 -m unittest discover -s tests -v
```

## Cấu hình Secrets (tùy chọn trên Streamlit Community Cloud)

```toml
GEMINI_API_KEY = "..."
TELEGRAM_BOT_TOKEN = "..."
TELEGRAM_CHAT_ID = "..."
```

Ứng dụng chạy hoàn toàn bình thường ngay cả khi không cấu hình bất kỳ secret nào.
