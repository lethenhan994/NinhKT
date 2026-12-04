# Kế toán Gil

Cổng theo dõi, đối chiếu và tra cứu văn bản pháp luật kế toán, thuế, hóa đơn và bảo hiểm xã hội Việt Nam.

## Khởi chạy trên máy cá nhân

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Triển khai trên Streamlit Community Cloud

1. Đẩy toàn bộ thư mục dự án (`app.py`, `requirements.txt`, `data/`, `services/`, `.streamlit/`) lên GitHub.
2. Tại [share.streamlit.io](https://share.streamlit.io), chọn kho mã nguồn và đặt `Main file path` là `app.py`.
3. (Tùy chọn) Thêm khóa API vào **Settings → Secrets** để kích hoạt tính năng tra cứu chuyên sâu và bóc tách PDF tự động:

```toml
GEMINI_API_KEY = "AIza..."
```
