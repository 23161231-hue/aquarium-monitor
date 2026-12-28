# Hệ thống điều khiển và giám sát bể cá thủy sinh

Mô phỏng bể cá thủy sinh bằng Python và PyQt6.

- `giam_sat_be_ca.py` (Code 1): bảng điều khiển, số liệu cảm biến giả lập và biểu đồ.
- `be_ca.py` (Code 2): mô phỏng đồ họa bể cá, dùng làm module cho Code 1.

## Cài đặt và chạy

```sh
python -m pip install -r requirements.txt
python giam_sat_be_ca.py
```

Hai file Python phải nằm cùng thư mục. Các giá trị cảm biến và dự đoán hiện tại là dữ liệu mô phỏng, chưa kết nối phần cứng.
