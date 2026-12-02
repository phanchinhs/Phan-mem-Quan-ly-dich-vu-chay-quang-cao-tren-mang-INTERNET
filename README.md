# 📊 ADS Manager — Phần mềm Quản lý Dịch vụ Quảng cáo Đa nền tảng & Ví Nội bộ

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![PyQt6](https://img.shields.io/badge/PyQt6-Desktop%20UI-41CD52?style=for-the-badge&logo=qt&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Matplotlib](https://img.shields.io/badge/Matplotlib-Analytics-11557c?style=for-the-badge)
![Excel](https://img.shields.io/badge/OpenPyXL-Excel%20Export-217346?style=for-the-badge)

**ADS Manager** là phần mềm Desktop chuyển đổi số quy trình vận hành cho các Agency cung cấp dịch vụ quảng cáo trực tuyến đa kênh (**Facebook, Google, TikTok, Instagram, YouTube, Zalo, LinkedIn**). Hệ thống giải quyết bài toán quản lý tập trung **Ví nội bộ khách hàng (Internal Wallet)**, kiểm soát vòng đời hợp đồng – chiến dịch 5 bước, cảnh báo sớm vượt ngân sách/tụt KPI và tự động đối soát dòng tiền xuất báo cáo Excel (`.xlsx`).

---

## 1. Giao diện thực tế (Screenshots)

### 📈 Tổng quan Hồ sơ Khách hàng, Tiến độ Chi tiêu & Biểu đồ Phân bổ Ngân sách
![Tổng quan ADS Manager](docs/screenshots/01_dashboard_overview.png)

### 💰 Quản lý Ví Nội bộ Khách hàng (Nạp tiền, Khấu trừ, Đối soát giao dịch & Xuất Excel)
![Quản lý Ví nội bộ và Báo cáo](docs/screenshots/03_internal_wallet_reports.png)

### 🚀 Quản lý Hợp đồng Dịch vụ & Theo dõi Chỉ số Chiến dịch Đa kênh
![Quản lý Hợp đồng và Chiến dịch](docs/screenshots/02_campaigns_contracts.png)

---

## 2. Kiến trúc hệ thống & Thiết kế CSDL

### 2.1. Kiến trúc phân tầng (Layered Architecture)

```mermaid
flowchart LR
    UI["Presentation Layer\nPyQt6 MainWindow + QSS\nMatplotlib FigureCanvasQTAgg"]
    Svc["Service Layer\nAdsManagementService\n(Ví nội bộ, Quy trình 5 bước, Cảnh báo KPI)"]
    Rep["Reporting Utility\nPandas + OpenPyXL\n(Xuất đối soát tài chính .xlsx)"]
    Core["Data Access Layer\nDatabaseManager\n(Context-managed SQLite Transactions)"]
    DB[("SQLite3 Database\ndata/ads_service.db")]

    UI --> Svc
    UI --> Rep
    Svc --> Core --> DB
    Rep --> Svc
```

### 2.2. Quy trình vận hành chiến dịch 5 bước (Campaign Workflow)

```mermaid
stateDiagram-v2
    [*] --> TiepNhan : Đăng ký gói dịch vụ & Kiểm tra số dư Ví nội bộ
    TiepNhan --> LenChienDich : Khấu trừ ngân sách & Thiết lập mục tiêu KPI
    LenChienDich --> DangChay : Phân bổ đa kênh (Google, Facebook, TikTok...)
    DangChay --> CanhBao : CTR thấp dưới ngưỡng cam kết / Ngân sách < 15%
    CanhBao --> DangChay : Nạp thêm ví / Tối ưu lại phân bổ kênh
    DangChay --> NghiemThu : Hoàn tất thời lượng & Đối soát báo cáo tháng
```

### 2.3. Sơ đồ thực thể liên kết (ERD)

```mermaid
erDiagram
    CUSTOMERS ||--o{ CONTRACTS : signs
    SERVICE_PACKAGES ||--o{ CONTRACTS : defines
    CONTRACTS ||--o{ CAMPAIGNS : runs
    CUSTOMERS ||--o{ TRANSACTIONS : executes

    CUSTOMERS {
        integer id PK
        text code UK
        text name
        text company
        text tier "Đồng / Bạc / Vàng"
        real internal_balance "Số dư Ví nội bộ (VNĐ)"
    }
    SERVICE_PACKAGES {
        integer id PK
        text name
        text channels
        real management_fee_percent
        real max_budget
        text kpi_commitment
    }
    CONTRACTS {
        integer id PK
        integer customer_id FK
        integer package_id FK
        real total_budget
        date start_date
        date end_date
        text status
    }
    CAMPAIGNS {
        integer id PK
        integer contract_id FK
        text platform
        text workflow_step "5 bước vận hành"
        real budget
        real spent
        real ctr
        real roi
        integer conversions
        text alert_reason
    }
    TRANSACTIONS {
        integer id PK
        integer customer_id FK
        text tx_code UK
        text tx_type "Nạp ví / Thu / Chi / Rút"
        real amount
        text payment_method
        date tx_date
    }
```

---

## 3. Tính năng trọng tâm

1. **Quản lý Khách hàng & Ví nội bộ (`Internal Wallet`):**
   - Phân hạng khách hàng tự động, nạp tiền vào ví nội bộ, theo dõi số dư khả dụng, chi tiêu tích lũy và lịch sử dòng tiền minh bạch theo mã giao dịch.
2. **Quản lý Gói Dịch vụ & Hợp đồng:**
   - Cấu hình linh hoạt tỷ lệ phí quản lý (`%`), trần ngân sách tối đa, thời lượng chạy và điều khoản cam kết KPI cho từng gói (*Cơ bản, Chuyên nghiệp, Tăng trưởng đa kênh*).
3. **Giám sát Chiến dịch Thời gian thực & Cảnh báo Tự động:**
   - Theo dõi trực tiếp **CTR, ROI, CPC, Impressions, Clicks, Conversions** và tự động chuyển trạng thái sang **Cảnh báo** khi hiệu suất thấp hơn cam kết hoặc sắp cạn ngân sách.
4. **Trực quan hóa & Xuất báo cáo Đối soát Excel:**
   - Nhúng trực tiếp biểu đồ tròn phân bổ ngân sách và biểu đồ cột điểm hiệu quả (`Matplotlib`) trên giao diện PyQt6; xuất báo cáo doanh thu – chi phí – lợi nhuận hàng tháng ra file `.xlsx` chuẩn định dạng kế toán.

---

## 4. Cấu trúc thư mục

```text
Phan-mem-Quan-ly-dich-vu-chay-quang-cao-tren-mang-INTERNET/
├── app/
│   ├── core/database.py           # Quản lý kết nối SQLite, migration cột & dữ liệu mẫu
│   ├── services/ads_service.py    # Nghiệp vụ Ví nội bộ, Hợp đồng, Chiến dịch & Cảnh báo KPI
│   ├── ui/                        # Thiết kế Qt Designer (.ui), bảng mã màu QSS & logo
│   ├── utils/reporting.py         # Định dạng tiền tệ & xuất báo cáo đối soát Excel (.xlsx)
│   └── main_window.py             # Điều khiển giao diện chính & biểu đồ Matplotlib
├── docs/screenshots/              # Ảnh chụp màn hình thực tế của phần mềm
├── exports/                       # Thư mục lưu trữ báo cáo Excel xuất ra
├── main.py                        # Điểm khởi chạy ứng dụng (Entry point)
└── requirements.txt               # Danh sách thư viện Python cần thiết
```

---

## 5. Cài đặt & Khởi chạy

```powershell
# 1. Tạo và kích hoạt môi trường ảo
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Cài đặt thư viện phụ thuộc
pip install -r requirements.txt

# 3. Khởi chạy phần mềm (tự động khởi tạo SQLite mẫu tại data/ads_service.db)
python main.py
```
