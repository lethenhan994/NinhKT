# Kế toán Gil — Cổng Pháp chế Kế toán & Thuế

Ứng dụng tra cứu, đối chiếu văn bản quy phạm pháp luật, xử lý nghiệp vụ kế toán hằng ngày và quản trị lịch thuế / báo cáo cho **Công ty TNHH Khu công nghiệp Gilimex Bắc Ninh** (chủ đầu tư hạ tầng KCN Thuận Thành III – Phân khu C, tỉnh Bắc Ninh).

> Ứng dụng vận hành **đầy đủ 100% ở chế độ nội bộ** (tra cứu không dấu, đối chiếu Cũ ↔ Mới, định khoản Nợ/Có, quét hóa đơn, tính thuế đất KCN & trích xuất PDF) **không cần cấu hình API key trả phí**.

## Khởi chạy trên máy cá nhân

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Kiểm thử tự động

```bash
python3 -m unittest discover -s tests -v
```

## Triển khai trên Streamlit Community Cloud

1. Đẩy mã nguồn lên nhánh `main` của kho GitHub (`app.py`, `requirements.txt`, `data/`, `services/`, `.streamlit/`).
2. Tại [share.streamlit.io](https://share.streamlit.io), chọn kho mã nguồn và đặt `Main file path` là `app.py`.
3. Không cần cấu hình bất kỳ API key bắt buộc nào để vận hành đầy đủ toàn bộ tính năng nội bộ.
