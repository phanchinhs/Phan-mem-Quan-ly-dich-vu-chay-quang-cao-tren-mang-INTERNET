# 📊 ADS Manager — Phần mềm Quản lý Dịch vụ Chạy Quảng cáo trên Internet

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![PyQt6](https://img.shields.io/badge/PyQt6-Desktop%20UI-41CD52?style=for-the-badge&logo=qt&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Matplotlib](https://img.shields.io/badge/Matplotlib-Charts-11557c?style=for-the-badge)

Ứng dụng Desktop hỗ trợ quản lý toàn diện dịch vụ chạy quảng cáo đa nền tảng (**Facebook, Google, TikTok, Instagram, YouTube, Zalo, LinkedIn**), được xây dựng bằng **PyQt6** kết hợp cơ sở dữ liệu **SQLite**, trực quan hóa dữ liệu với **Matplotlib** và xuất báo cáo Excel qua **Pandas & OpenPyXL**.

---

## ✨ Tính năng chính

### 1. 👥 Quản lý Khách hàng & Ví nội bộ
- Thêm mới, cập nhật, xóa và tìm kiếm hồ sơ khách hàng nhanh chóng.
- Theo dõi số dư ví nội bộ, tổng ngân sách đã chi tiêu, số lượng chiến dịch và lịch sử hợp đồng của từng khách hàng.

### 2. 📦 Quản lý Gói Dịch vụ Quảng cáo
- Thiết lập danh mục gói dịch vụ đa kênh (*Gói cơ bản, Gói chuyên nghiệp, Gói tăng trưởng đa kênh...*).
- Cấu hình chi tiết nền tảng, tỷ lệ phí quản lý (%), hạn mức ngân sách tối đa, thời lượng chạy và cam kết KPI.

### 3. 🚀 Quản lý Chiến dịch & Quy trình Vận hành (Workflow)
- Theo dõi chiến dịch theo 5 bước quy trình trực quan: **Tiếp nhận ➔ Lên chiến dịch ➔ Đang chạy ➔ Cảnh báo ➔ Nghiệm thu**.
- Giám sát các chỉ số hiệu suất quảng cáo theo thời gian thực: **CTR, ROI, CPC, lượt hiển thị (Impressions), lượt nhấp (Clicks) và chuyển đổi (Conversions)**.
- Tự động cảnh báo khi hiệu suất hoặc ngân sách vượt ngưỡng an toàn.

### 4. 💰 Quản lý Tài chính & Thanh toán
- Ghi nhận và đối soát các giao dịch thu/chi, nạp tiền ví nội bộ và thanh toán hợp đồng.
- Quản lý phương thức thanh toán, trạng thái giao dịch và lịch sử dòng tiền minh bạch.

### 5. 📈 Báo cáo Thống kê & Xuất dữ liệu
- Biểu đồ trực quan phân bổ ngân sách và điểm số hiệu suất ngay trên giao diện chính (`Matplotlib`).
- Tổng hợp báo cáo doanh thu, chi phí, lợi nhuận theo tháng và xuất file báo cáo chi tiết định dạng `.xlsx` (`pandas` + `openpyxl`).
- Hỗ trợ cấu hình thông tin doanh nghiệp và sao lưu an toàn cơ sở dữ liệu SQLite.

---

## 🗂️ Cấu trúc thư mục

```text
BaiTapLon/
├── app/
│   ├── core/
│   │   └── database.py          # Quản lý kết nối SQLite, khởi tạo bảng & dữ liệu mẫu
│   ├── services/
│   │   └── ads_service.py       # Nghiệp vụ xử lý khách hàng, chiến dịch, tài chính
│   ├── ui/
│   │   ├── assets/              # Icon và logo giao diện
│   │   ├── main_window.ui       # Thiết kế giao diện Qt Designer
│   │   └── styles.qss           # Bảng mã định dạng giao diện (Qt Style Sheets)
│   ├── utils/
│   │   └── reporting.py         # Tiện ích định dạng tiền tệ & xuất báo cáo Excel
│   └── main_window.py           # Cửa sổ chính và điều khiển sự kiện giao diện
├── data/
│   └── ads_service.db           # Cơ sở dữ liệu SQLite (tự động khởi tạo khi chạy)
├── exports/                     # Thư mục lưu trữ các file báo cáo Excel xuất ra
├── main.py                      # Điểm khởi chạy ứng dụng (Entry point)
├── requirements.txt             # Danh sách các thư viện Python cần thiết
└── README.md                    # Tài liệu hướng dẫn sử dụng dự án
```

---

## ⚙️ Cài đặt & Khởi chạy

### 1. Yêu cầu hệ thống
- **Python**: Phiên bản `3.10` trở lên.
- **Hệ điều hành**: Windows / macOS / Linux.

### 2. Cài đặt thư viện
Tạo môi trường ảo (khuyến nghị) và cài đặt các gói phụ thuộc từ `requirements.txt`:

```powershell
# Tạo và kích hoạt môi trường ảo (Windows PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Cài đặt thư viện
pip install -r requirements.txt
```

### 3. Chạy ứng dụng

```powershell
python main.py
```
*(Hoặc chạy trực tiếp bằng môi trường ảo: `.venv\Scripts\python.exe main.py`)*

> **Lưu ý:** Trong lần chạy đầu tiên, hệ thống sẽ tự động khởi tạo cơ sở dữ liệu mẫu tại `data/ads_service.db` và thư mục xuất báo cáo `exports/`.

---

## 🛠️ Công nghệ sử dụng

| Thành phần | Công nghệ / Thư viện |
| :--- | :--- |
| **Ngôn ngữ lập trình** | Python 3 |
| **Giao diện người dùng (GUI)** | PyQt6, Qt Designer, QSS (Qt Style Sheets) |
| **Cơ sở dữ liệu** | SQLite3 |
| **Biểu đồ & Trực quan hóa** | Matplotlib (`FigureCanvasQTAgg`) |
| **Xử lý dữ liệu & Xuất Excel** | Pandas, OpenPyXL |
