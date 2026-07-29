from __future__ import annotations

import random
import shutil
import sqlite3
from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Iterator


class DatabaseManager:
    DEFAULT_SETTINGS = {
        "company_name": "TAM HOANG STORE",
        "email": "contact@tamhoangstore.vn",
        "phone": "0903 456 789",
        "address": "88 Nguyen Huu Tho, Quan 7, TP.HCM",
        "tax_code": "0314567890",
    }

    DEFAULT_PACKAGES = [
        {
            "name": "Gói cơ bản",
            "platform": "Facebook",
            "channels": "Facebook",
            "description": "Gói khởi động cho cá nhân hoặc doanh nghiệp nhỏ, ưu tiên tạo khách tiềm năng nhanh.",
            "price": 0,
            "duration_days": 30,
            "management_fee_percent": 15,
            "max_budget": 5_000_000,
            "weekly_report": 0,
            "kpi_commitment": "Tỷ lệ nhấp mục tiêu từ 1.8%, tối ưu chi phí mỗi khách tiềm năng trong 7 ngày đầu.",
        },
        {
            "name": "Gói chuyên nghiệp",
            "platform": "Đa kênh",
            "channels": "Facebook + Google",
            "description": "Vận hành đa kênh với lập lịch nội dung, thiết lập theo dõi và báo cáo tuần.",
            "price": 0,
            "duration_days": 45,
            "management_fee_percent": 10,
            "max_budget": 50_000_000,
            "weekly_report": 1,
            "kpi_commitment": "Tỷ lệ nhấp mục tiêu từ 2.4%, lợi tức mục tiêu 1.4 lần và báo cáo hằng tuần.",
        },
        {
            "name": "Gói tăng trưởng đa kênh",
            "platform": "Đa kênh",
            "channels": "Facebook + Google + TikTok",
            "description": "Tăng trưởng đa điểm chạm, phân bổ ngân sách theo hiệu suất từng nền tảng.",
            "price": 0,
            "duration_days": 60,
            "management_fee_percent": 8,
            "max_budget": 120_000_000,
            "weekly_report": 1,
            "kpi_commitment": "Tự động cảnh báo khi tỷ lệ nhấp thấp hơn 1.2% hoặc ngân sách còn dưới 15%.",
        },
    ]

    TABLE_COLUMNS = {
        "service_packages": {
            "channels": "TEXT DEFAULT ''",
            "management_fee_percent": "REAL NOT NULL DEFAULT 12",
            "max_budget": "REAL NOT NULL DEFAULT 0",
            "weekly_report": "INTEGER NOT NULL DEFAULT 0",
            "kpi_commitment": "TEXT DEFAULT ''",
        },
        "customers": {
            "internal_balance": "REAL NOT NULL DEFAULT 0",
            "avatar_color": "TEXT NOT NULL DEFAULT '#2563eb'",
        },
        "campaigns": {
            "workflow_step": "TEXT DEFAULT ''",
            "ctr": "REAL NOT NULL DEFAULT 0",
            "roi": "REAL NOT NULL DEFAULT 0",
            "cpc": "REAL NOT NULL DEFAULT 0",
            "clicks": "INTEGER NOT NULL DEFAULT 0",
            "impressions": "INTEGER NOT NULL DEFAULT 0",
            "conversions": "INTEGER NOT NULL DEFAULT 0",
            "alert_reason": "TEXT DEFAULT ''",
        },
    }

    AVATAR_COLORS = [
        "#2563eb",
        "#0f766e",
        "#b45309",
        "#7c3aed",
        "#be123c",
        "#047857",
        "#0369a1",
        "#9333ea",
    ]
    WORKFLOW_STATUS_MAP = {
        "Tiếp nhận": "Lên kế hoạch",
        "Lên chiến dịch": "Lên kế hoạch",
        "Đang chạy": "Đang chạy",
        "Cảnh báo": "Tạm dừng",
        "Nghiệm thu": "Hoàn thành",
    }
    WORKFLOW_STEPS = list(WORKFLOW_STATUS_MAP)
    MANAGERS = ["Nguyễn An", "Trần Bình", "Lê Chi", "Phạm Duy", "Hoàng Linh"]
    PACKAGE_NAME_FIXES = {
        "Facebook Lead Starter": "Gói tạo khách Facebook cơ bản",
        "Facebook Lead Pro": "Gói tạo khách Facebook nâng cao",
        "Google Search Growth": "Gói tìm kiếm Google tăng trưởng",
        "Google Performance Max": "Gói Google đa vị trí",
        "TikTok Branding Boost": "Gói tăng nhận diện TikTok",
        "Instagram Shop Conversion": "Gói chuyển đổi cửa hàng Instagram",
        "YouTube Video Awareness": "Gói nhận diện phim ngắn YouTube",
        "Zalo OA Local Reach": "Gói tiếp cận địa phương Zalo",
        "LinkedIn B2B Lead": "Gói khách doanh nghiệp LinkedIn",
        "Remarketing Omni Plus": "Gói tiếp thị lại đa kênh",
        "Starter": "Gói cơ bản",
        "Professional": "Gói chuyên nghiệp",
        "Omni Growth": "Gói tăng trưởng đa kênh",
    }

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    @contextmanager
    def session(self) -> Iterator[sqlite3.Connection]:
        connection = self.connect()
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def initialize(self) -> None:
        with self.session() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS settings (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    company_name TEXT NOT NULL,
                    email TEXT,
                    phone TEXT,
                    address TEXT,
                    tax_code TEXT,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS service_packages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    platform TEXT NOT NULL,
                    channels TEXT DEFAULT '',
                    description TEXT,
                    price REAL NOT NULL DEFAULT 0,
                    duration_days INTEGER NOT NULL DEFAULT 30,
                    management_fee_percent REAL NOT NULL DEFAULT 12,
                    max_budget REAL NOT NULL DEFAULT 0,
                    weekly_report INTEGER NOT NULL DEFAULT 0,
                    kpi_commitment TEXT DEFAULT '',
                    is_active INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS customers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    code TEXT NOT NULL UNIQUE,
                    name TEXT NOT NULL,
                    company TEXT,
                    phone TEXT,
                    email TEXT,
                    address TEXT,
                    status TEXT NOT NULL,
                    internal_balance REAL NOT NULL DEFAULT 0,
                    avatar_color TEXT NOT NULL DEFAULT '#2563eb',
                    note TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS campaigns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    code TEXT NOT NULL UNIQUE,
                    customer_id INTEGER NOT NULL,
                    package_id INTEGER,
                    name TEXT NOT NULL,
                    platform TEXT NOT NULL,
                    objective TEXT,
                    budget REAL NOT NULL DEFAULT 0,
                    spent REAL NOT NULL DEFAULT 0,
                    status TEXT NOT NULL,
                    workflow_step TEXT DEFAULT '',
                    start_date TEXT NOT NULL,
                    end_date TEXT NOT NULL,
                    manager TEXT,
                    ctr REAL NOT NULL DEFAULT 0,
                    roi REAL NOT NULL DEFAULT 0,
                    cpc REAL NOT NULL DEFAULT 0,
                    clicks INTEGER NOT NULL DEFAULT 0,
                    impressions INTEGER NOT NULL DEFAULT 0,
                    conversions INTEGER NOT NULL DEFAULT 0,
                    alert_reason TEXT DEFAULT '',
                    note TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE RESTRICT,
                    FOREIGN KEY (package_id) REFERENCES service_packages(id) ON DELETE SET NULL
                );

                CREATE TABLE IF NOT EXISTS earnings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    campaign_id INTEGER NOT NULL,
                    customer_id INTEGER NOT NULL,
                    amount REAL NOT NULL DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'pending',
                    created_at TEXT NOT NULL,
                    withdrawn_at TEXT,
                    FOREIGN KEY (campaign_id) REFERENCES campaigns(id) ON DELETE RESTRICT,
                    FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE RESTRICT
                );

                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    code TEXT NOT NULL UNIQUE,
                    customer_id INTEGER NOT NULL,
                    campaign_id INTEGER,
                    transaction_date TEXT NOT NULL,
                    type TEXT NOT NULL,
                    category TEXT NOT NULL,
                    amount REAL NOT NULL DEFAULT 0,
                    payment_method TEXT NOT NULL,
                    payment_status TEXT NOT NULL,
                    note TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE RESTRICT,
                    FOREIGN KEY (campaign_id) REFERENCES campaigns(id) ON DELETE SET NULL
                );

                CREATE INDEX IF NOT EXISTS idx_customers_code ON customers(code);
                CREATE INDEX IF NOT EXISTS idx_campaigns_customer ON campaigns(customer_id);
                CREATE INDEX IF NOT EXISTS idx_campaigns_code ON campaigns(code);
                CREATE INDEX IF NOT EXISTS idx_transactions_customer ON transactions(customer_id);
                CREATE INDEX IF NOT EXISTS idx_transactions_campaign ON transactions(campaign_id);
                CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(transaction_date);
                CREATE INDEX IF NOT EXISTS idx_earnings_campaign ON earnings(campaign_id);
                CREATE INDEX IF NOT EXISTS idx_earnings_customer ON earnings(customer_id);
                """
            )
            self._ensure_columns(connection)

        self.seed_default_data()

    def _ensure_columns(self, connection: sqlite3.Connection) -> None:
        for table, columns in self.TABLE_COLUMNS.items():
            existing = {row["name"] for row in connection.execute(f"PRAGMA table_info({table})")}
            for column_name, definition in columns.items():
                if column_name not in existing:
                    connection.execute(f"ALTER TABLE {table} ADD COLUMN {column_name} {definition}")

    def seed_default_data(self) -> None:
        with self.session() as connection:
            connection.execute(
                """
                INSERT OR IGNORE INTO settings (id, company_name, email, phone, address, tax_code, updated_at)
                VALUES (1, ?, ?, ?, ?, ?, datetime('now'))
                """,
                (
                    self.DEFAULT_SETTINGS["company_name"],
                    self.DEFAULT_SETTINGS["email"],
                    self.DEFAULT_SETTINGS["phone"],
                    self.DEFAULT_SETTINGS["address"],
                    self.DEFAULT_SETTINGS["tax_code"],
                ),
            )
            self._seed_default_packages(connection)
            self._hydrate_legacy_package_fields(connection)
            self._normalize_visible_vietnamese_text(connection)
            self._hydrate_legacy_customer_fields(connection)
            self._hydrate_legacy_campaign_metrics(connection)
            self._migrate_existing_earnings(connection)
            self._seed_client_service_portfolio(connection)

    def _seed_default_packages(self, connection: sqlite3.Connection) -> None:
        for package in self.DEFAULT_PACKAGES:
            exists = connection.execute(
                "SELECT 1 FROM service_packages WHERE lower(name) = lower(?) LIMIT 1",
                (package["name"],),
            ).fetchone()
            if exists:
                continue

            connection.execute(
                """
                INSERT INTO service_packages (
                    name, platform, channels, description, price, duration_days,
                    management_fee_percent, max_budget, weekly_report, kpi_commitment,
                    is_active, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, datetime('now'))
                """,
                (
                    package["name"],
                    package["platform"],
                    package["channels"],
                    package["description"],
                    package["price"],
                    package["duration_days"],
                    package["management_fee_percent"],
                    package["max_budget"],
                    package["weekly_report"],
                    package["kpi_commitment"],
                ),
            )

    def _hydrate_legacy_package_fields(self, connection: sqlite3.Connection) -> None:
        connection.execute(
            """
            UPDATE service_packages
            SET channels = platform
            WHERE trim(coalesce(channels, '')) = ''
            """
        )
        connection.execute(
            """
            UPDATE service_packages
            SET management_fee_percent = CASE
                    WHEN platform LIKE '%Google%' THEN 10
                    WHEN platform LIKE '%TikTok%' THEN 12
                    WHEN platform LIKE '%Da kenh%' THEN 10
                    ELSE 15
                END
            WHERE management_fee_percent IS NULL OR management_fee_percent <= 0
            """
        )
        connection.execute(
            """
            UPDATE service_packages
            SET max_budget = CASE
                    WHEN platform LIKE '%Facebook%' THEN 5000000
                    WHEN platform LIKE '%Google%' THEN 50000000
                    WHEN platform LIKE '%Da kenh%' THEN 50000000
                    ELSE 30000000
                END
            WHERE max_budget IS NULL OR max_budget <= 0
            """
        )
        connection.execute(
            """
            UPDATE service_packages
            SET kpi_commitment = 'Theo dõi tỷ lệ nhấp, lợi tức, giá mỗi nhấp và cảnh báo ngân sách theo từng khách hàng.'
            WHERE trim(coalesce(kpi_commitment, '')) = ''
            """
        )

    def _normalize_visible_vietnamese_text(self, connection: sqlite3.Connection) -> None:
        for old_name, new_name in self.PACKAGE_NAME_FIXES.items():
            connection.execute(
                """
                UPDATE service_packages
                SET name = ?
                WHERE name = ?
                """,
                (new_name, old_name),
            )
            connection.execute(
                """
                UPDATE campaigns
                SET name = replace(name, ?, ?)
                WHERE instr(name, ?) > 0
                """,
                (old_name, new_name, old_name),
            )

        connection.execute("UPDATE service_packages SET platform = 'Đa kênh' WHERE platform = 'Da kenh'")
        connection.execute(
            """
            UPDATE campaigns
            SET code = replace(code, 'AUTO-SVC-', 'DV-MAU-')
            WHERE code LIKE 'AUTO-SVC-%'
            """
        )
        connection.execute(
            """
            UPDATE service_packages
            SET kpi_commitment = 'Theo dõi tỷ lệ nhấp, lợi tức, giá mỗi nhấp và cảnh báo ngân sách theo từng khách hàng.'
            WHERE kpi_commitment IN (
                'Theo doi CTR, ROI, CPC va canh bao ngan sach theo tung khach hang.',
                'Theo dõi CTR, ROI, CPC và cảnh báo ngân sách theo từng khách hàng.'
            )
            """
        )
        connection.execute(
            """
            UPDATE service_packages
            SET kpi_commitment = 'Tỷ lệ nhấp mục tiêu từ 1.8%, tối ưu chi phí mỗi khách tiềm năng trong 7 ngày đầu.'
            WHERE kpi_commitment = 'CTR muc tieu 1.8%+, toi uu chi phi moi lead trong 7 ngay dau.'
            """
        )
        connection.execute(
            """
            UPDATE service_packages
            SET kpi_commitment = 'Tỷ lệ nhấp mục tiêu từ 2.4%, lợi tức mục tiêu 1.4 lần và báo cáo hằng tuần.'
            WHERE kpi_commitment = 'CTR muc tieu 2.4%+, ROI muc tieu 1.4x va bao cao hang tuan.'
            """
        )
        connection.execute(
            """
            UPDATE service_packages
            SET kpi_commitment = 'Tự động cảnh báo khi tỷ lệ nhấp thấp hơn 1.2% hoặc ngân sách còn dưới 15%.'
            WHERE kpi_commitment = 'Tu dong canh bao khi CTR thap hon 1.2% hoac ngan sach con duoi 15%.'
            """
        )
        connection.execute(
            """
            UPDATE campaigns
            SET objective = 'Theo dõi tỷ lệ nhấp, lợi tức, giá mỗi nhấp và cảnh báo ngân sách theo từng khách hàng.'
            WHERE objective IN (
                'Theo doi CTR, ROI, CPC va canh bao ngan sach theo tung khach hang.',
                'Theo dõi CTR, ROI, CPC theo từng nền tảng.'
            )
            """
        )
        connection.execute(
            """
            UPDATE campaigns
            SET objective = 'Tỷ lệ nhấp mục tiêu từ 2.4%, lợi tức mục tiêu 1.4 lần và báo cáo hằng tuần.'
            WHERE objective = 'CTR muc tieu 2.4%+, ROI muc tieu 1.4x va bao cao hang tuan.'
            """
        )
        connection.execute(
            """
            UPDATE campaigns
            SET objective = 'Tỷ lệ nhấp mục tiêu từ 1.8%, tối ưu chi phí mỗi khách tiềm năng trong 7 ngày đầu.'
            WHERE objective = 'CTR muc tieu 1.8%+, toi uu chi phi moi lead trong 7 ngay dau.'
            """
        )
        connection.execute(
            """
            UPDATE campaigns
            SET objective = 'Tự động cảnh báo khi tỷ lệ nhấp thấp hơn 1.2% hoặc ngân sách còn dưới 15%.'
            WHERE objective = 'Tu dong canh bao khi CTR thap hon 1.2% hoac ngan sach con duoi 15%.'
            """
        )
        connection.execute(
            """
            UPDATE campaigns
            SET alert_reason = 'Tỷ lệ nhấp thấp hơn ngưỡng 1.2%.'
            WHERE alert_reason IN ('CTR thấp hơn ngưỡng 1.2%.', 'CTR tháº¥p hÆ¡n ngÆ°á»¡ng 1.2%.')
            """
        )
        replacements = [
            ("Gói nhận diện video YouTube", "Gói nhận diện phim ngắn YouTube"),
            ("An Phúc Decor", "An Phúc Nội Thất"),
            ("Minh Phát Logistics", "Minh Phát Hậu Cần"),
            ("Trâm Beauty Clinic", "Thẩm Mỹ Viện Bảo Trâm"),
            ("Long Gia Foods", "Long Gia Thực Phẩm"),
            ("Huyền Fashion House", "Nhà May Thời Trang Huyền"),
            ("Hưng Tech Store", "Cửa Hàng Công Nghệ Hưng"),
            ("Linh Academy", "Học Viện Linh"),
            ("Khoa Fitness Center", "Trung Tâm Thể Hình Khoa"),
            ("Vy Jewelry", "Trang Sức Vy"),
            ("Nam Auto Care", "Chăm Sóc Xe Quốc Nam"),
            ("lead gen", "tạo khách tiềm năng"),
            ("Lead", "Khách tiềm năng"),
            ("lead", "khách tiềm năng"),
            ("B2B", "doanh nghiệp"),
            ("gaming", "chơi game"),
            ("e-commerce", "thương mại điện tử"),
            ("speaking", "giao tiếp"),
            ("membership", "hội viên"),
            ("inbox", "tin nhắn"),
            ("Form", "Biểu mẫu"),
            ("form", "biểu mẫu"),
            ("website", "trang web"),
            ("Campaign", "Dịch vụ"),
            ("campaign", "dịch vụ"),
            ("ads spend", "ngân sách quảng cáo"),
            ("Ads", "Quảng cáo"),
            ("ads", "quảng cáo"),
            ("shopping ads", "quảng cáo mua sắm"),
            ("video ads", "quảng cáo phim ngắn"),
            ("Video ads", "Quảng cáo phim ngắn"),
            ("Video", "Phim ngắn"),
            ("video", "phim ngắn"),
            ("Performance Max", "tối đa hiệu suất"),
            ("Branding", "Nhận diện thương hiệu"),
            ("branding", "nhận diện thương hiệu"),
            ("creator content", "nội dung nhà sáng tạo"),
            ("content", "nội dung"),
            ("Retarget", "Tiếp thị lại"),
            ("retarget", "tiếp thị lại"),
            ("Remarketing", "Tiếp thị lại"),
            ("remarketing", "tiếp thị lại"),
            ("Logistics", "Hậu cần"),
            ("logistics", "hậu cần"),
            ("SaaS", "phần mềm dịch vụ"),
            ("production", "sản xuất"),
            ("Booking", "Đặt lịch"),
            ("booking", "đặt lịch"),
            ("influencer", "người ảnh hưởng"),
            ("social seeding", "gieo mầm mạng xã hội"),
            ("Visual", "Hình ảnh"),
            ("visual", "hình ảnh"),
            ("review", "đánh giá"),
            ("online", "trực tuyến"),
            ("car care", "chăm sóc xe"),
            ("batch", "đợt"),
            ("Google Shopping", "Google mua sắm"),
            ("Facebook Ads", "ngân sách Facebook"),
            ("YouTube Ads", "quảng cáo YouTube"),
            ("Facebook Quảng cáo", "ngân sách Facebook"),
            ("YouTube Quảng cáo", "quảng cáo YouTube"),
            ("shopping quảng cáo", "quảng cáo mua sắm"),
            ("Phim ngắn ngắn", "Phim ngắn"),
            ("combo", "gói kết hợp"),
            ("laptop", "máy tính xách tay"),
            ("spa", "dịch vụ làm đẹp"),
            ("clinic", "thẩm mỹ"),
            ("media buying", "mua vị trí quảng cáo"),
            ("Google Quảng cáo", "quảng cáo Google"),
            ("Nạp ngân sách ngân sách Facebook", "Nạp ngân sách Facebook"),
            ("đặt lịch lịch hẹn", "đặt lịch hẹn"),
        ]
        text_columns = {
            "customers": ["company", "note"],
            "service_packages": ["name", "description", "kpi_commitment", "platform", "channels"],
            "campaigns": ["name", "objective", "platform", "alert_reason", "note"],
            "transactions": ["category", "note", "payment_method", "payment_status"],
        }
        for old_text, new_text in replacements:
            for table, columns in text_columns.items():
                for column in columns:
                    connection.execute(
                        f"""
                        UPDATE {table}
                        SET {column} = replace({column}, ?, ?)
                        WHERE {column} IS NOT NULL AND instr({column}, ?) > 0
                        """,
                        (old_text, new_text, old_text),
                    )

        package_descriptions = {
            "Gói tạo khách Facebook cơ bản": "Gói khởi động thu khách tiềm năng qua biểu mẫu Facebook cho doanh nghiệp vừa và nhỏ.",
            "Gói tạo khách Facebook nâng cao": "Tối ưu khách tiềm năng chất lượng cao với chiến lược tiếp thị lại nhiều lớp.",
            "Gói tìm kiếm Google tăng trưởng": "Tập trung từ khóa có nhu cầu mua cao để tăng chuyển đổi trực tiếp.",
            "Gói Google đa vị trí": "Phủ đa vị trí Google với mục tiêu tối đa hóa doanh thu và đơn hàng.",
            "Gói tăng nhận diện TikTok": "Tăng độ phủ thương hiệu với phim ngắn và nội dung nhà sáng tạo.",
            "Gói chuyển đổi cửa hàng Instagram": "Đẩy tương tác và chuyển đổi cho cửa hàng thời trang, mỹ phẩm, phong cách sống.",
            "Gói nhận diện phim ngắn YouTube": "Tăng nhận biết thương hiệu qua phim ngắn quảng cáo và phân phối theo tệp mục tiêu.",
            "Gói tiếp cận địa phương Zalo": "Tiếp cận khách hàng địa phương qua Zalo, biểu mẫu đăng ký và nhắn tin.",
            "Gói khách doanh nghiệp LinkedIn": "Tạo khách doanh nghiệp cho dịch vụ chuyên nghiệp, hậu cần, phần mềm dịch vụ và tuyển dụng.",
            "Gói tiếp thị lại đa kênh": "Tiếp thị lại đa điểm chạm cho trang web, tin nhắn và giỏ hàng bị quên.",
            "Gói cơ bản": "Gói khởi động cho cá nhân hoặc doanh nghiệp nhỏ, ưu tiên tạo khách tiềm năng nhanh.",
            "Gói chuyên nghiệp": "Vận hành đa kênh với lập lịch nội dung, thiết lập theo dõi và báo cáo tuần.",
            "Gói tăng trưởng đa kênh": "Tăng trưởng đa điểm chạm, phân bổ ngân sách theo hiệu suất từng nền tảng.",
        }
        for package_name, description in package_descriptions.items():
            connection.execute(
                "UPDATE service_packages SET description = ? WHERE name = ?",
                (description, package_name),
            )

        connection.execute(
            """
            DELETE FROM service_packages
            WHERE id NOT IN (SELECT MIN(id) FROM service_packages GROUP BY name)
              AND id NOT IN (SELECT package_id FROM campaigns WHERE package_id IS NOT NULL)
            """
        )
        connection.execute(
            """
            UPDATE transactions
            SET note = replace(note, ' VND', ' VNĐ')
            WHERE instr(note, ' VND') > 0
            """
        )

    def _hydrate_legacy_customer_fields(self, connection: sqlite3.Connection) -> None:
        customers = connection.execute("SELECT id, internal_balance FROM customers ORDER BY id").fetchall()
        for index, customer in enumerate(customers):
            color = self.AVATAR_COLORS[index % len(self.AVATAR_COLORS)]
            connection.execute(
                """
                UPDATE customers
                SET avatar_color = CASE
                        WHEN trim(coalesce(avatar_color, '')) = '' THEN ?
                        ELSE avatar_color
                    END
                WHERE id = ?
                """,
                (color, customer["id"]),
            )

            if float(customer["internal_balance"] or 0) != 0:
                continue

            balance_row = connection.execute(
                """
                SELECT
                    COALESCE(SUM(CASE WHEN type = 'Thu' THEN amount ELSE 0 END), 0)
                    - COALESCE(SUM(CASE WHEN type = 'Chi' THEN amount ELSE 0 END), 0) AS balance
                FROM transactions
                WHERE customer_id = ?
                """,
                (customer["id"],),
            ).fetchone()
            connection.execute(
                "UPDATE customers SET internal_balance = ? WHERE id = ?",
                (float(balance_row["balance"] or 0), customer["id"]),
            )

    def _hydrate_legacy_campaign_metrics(self, connection: sqlite3.Connection) -> None:
        platform_baselines = {
            "Facebook": (2.4, 5200, 1.25),
            "Google": (3.6, 6800, 1.55),
            "TikTok": (2.9, 3900, 1.38),
            "Instagram": (2.2, 4700, 1.2),
            "YouTube": (1.6, 6200, 1.05),
            "Zalo": (2.0, 4100, 1.18),
            "LinkedIn": (1.4, 14500, 1.65),
        }
        status_to_workflow = {
            "Lên kế hoạch": "Tiếp nhận",
            "Đang chạy": "Đang chạy",
            "Tạm dừng": "Cảnh báo",
            "Hoàn thành": "Nghiệm thu",
        }
        campaigns = connection.execute(
            """
            SELECT id, platform, budget, spent, status, workflow_step, ctr, roi, cpc
            FROM campaigns
            ORDER BY id
            """
        ).fetchall()
        for index, campaign in enumerate(campaigns):
            baseline = platform_baselines.get(campaign["platform"], (2.0, 5500, 1.2))
            ctr = float(campaign["ctr"] or 0) or round(baseline[0] + (index % 3) * 0.25, 2)
            cpc = float(campaign["cpc"] or 0) or round(baseline[1] + (index % 4) * 350, 0)
            roi = float(campaign["roi"] or 0) or round(baseline[2] + (index % 4) * 0.08, 2)
            spent = float(campaign["spent"] or 0)
            budget = float(campaign["budget"] or 0)
            clicks = max(int(spent / cpc), 0) if cpc else 0
            impressions = int(clicks / (ctr / 100)) if ctr else 0
            conversions = max(int(clicks * max(roi, 0.8) * 0.018), 0)
            workflow_step = campaign["workflow_step"] or status_to_workflow.get(campaign["status"], campaign["status"])
            alert_reason = ""
            if budget and spent / budget >= 0.85:
                workflow_step = "Cảnh báo"
                alert_reason = "Ngân sách đã sử dụng trên 85%."
            elif ctr < 1.2:
                workflow_step = "Cảnh báo"
                alert_reason = "Tỷ lệ nhấp thấp hơn ngưỡng 1.2%."

            connection.execute(
                """
                UPDATE campaigns
                SET workflow_step = ?, ctr = ?, roi = ?, cpc = ?, clicks = ?,
                    impressions = ?, conversions = ?, alert_reason = ?
                WHERE id = ?
                """,
                (
                    workflow_step,
                    ctr,
                    roi,
                    cpc,
                    clicks,
                    impressions,
                    conversions,
                    alert_reason,
                    campaign["id"],
                ),
            )

    def _seed_client_service_portfolio(self, connection: sqlite3.Connection) -> None:
        customers = connection.execute("SELECT id, name, company FROM customers ORDER BY id").fetchall()
        packages = connection.execute(
            """
            SELECT id, name, platform, channels, duration_days, max_budget, kpi_commitment
            FROM service_packages
            WHERE is_active = 1
            ORDER BY id
            """
        ).fetchall()
        if not customers or not packages:
            return

        today = date.today()
        for customer in customers:
            rng = random.Random(f"service-portfolio-{customer['id']}-{customer['name']}")
            target_seeded_services = 2 + rng.randint(0, 1)
            code_prefix = f"DV-MAU-{customer['id']:03d}-"
            seeded_count = connection.execute(
                "SELECT COUNT(*) AS total FROM campaigns WHERE customer_id = ? AND code LIKE ?",
                (customer["id"], f"{code_prefix}%"),
            ).fetchone()["total"]

            for slot in range(int(seeded_count) + 1, target_seeded_services + 1):
                package = packages[rng.randrange(len(packages))]
                workflow_step = rng.choice(self.WORKFLOW_STEPS)
                status = self.WORKFLOW_STATUS_MAP[workflow_step]
                budget = self._random_budget(rng, float(package["max_budget"] or 0), package["name"])
                spent = self._random_spent(rng, workflow_step, budget)
                start_date, end_date = self._random_service_dates(
                    rng,
                    workflow_step,
                    int(package["duration_days"] or 30),
                    today,
                )
                platform = package["channels"] or package["platform"]
                ctr, roi, cpc = self._random_service_metrics(rng, platform, workflow_step)
                clicks = int(spent / cpc) if cpc > 0 else 0
                impressions = int(clicks / (ctr / 100)) if ctr > 0 else 0
                conversions = max(int(clicks * max(roi, 0.8) * 0.018), 0)
                alert_reason = self._alert_reason(workflow_step, budget, spent, ctr)
                company_name = customer["company"] or customer["name"]

                connection.execute(
                    """
                    INSERT OR IGNORE INTO campaigns (
                        code, customer_id, package_id, name, platform, objective, budget, spent,
                        status, workflow_step, start_date, end_date, manager, ctr, roi, cpc,
                        clicks, impressions, conversions, alert_reason, note, created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
                    """,
                    (
                        f"{code_prefix}{slot:02d}",
                        customer["id"],
                        package["id"],
                        f"{package['name']} - {company_name}",
                        platform,
                        package["kpi_commitment"] or "Theo dõi tỷ lệ nhấp, lợi tức và giá mỗi nhấp theo từng nền tảng.",
                        budget,
                        spent,
                        status,
                        workflow_step,
                        start_date.isoformat(),
                        end_date.isoformat(),
                        rng.choice(self.MANAGERS),
                        ctr,
                        roi,
                        cpc,
                        clicks,
                        impressions,
                        conversions,
                        alert_reason,
                        "Dữ liệu mẫu tự động: mỗi khách được thêm 2-3 dịch vụ với trạng thái ngẫu nhiên.",
                    ),
                )

    def _random_budget(self, rng: random.Random, max_budget: float, package_name: str) -> float:
        if max_budget > 0:
            low = max(max_budget * 0.45, 3_000_000)
            high = max(max_budget, low)
            return round(rng.uniform(low, high) / 500_000) * 500_000
        if "Gói cơ bản" in package_name:
            return rng.choice([3_000_000, 4_000_000, 5_000_000])
        return rng.choice([8_000_000, 12_000_000, 18_000_000, 25_000_000, 36_000_000])

    def _random_spent(self, rng: random.Random, workflow_step: str, budget: float) -> float:
        usage_ranges = {
            "Tiếp nhận": (0.0, 0.03),
            "Lên chiến dịch": (0.02, 0.12),
            "Đang chạy": (0.25, 0.72),
            "Cảnh báo": (0.86, 0.98),
            "Nghiệm thu": (0.92, 1.0),
        }
        low, high = usage_ranges.get(workflow_step, (0.1, 0.5))
        return round((budget * rng.uniform(low, high)) / 100_000) * 100_000

    def _random_service_dates(
        self,
        rng: random.Random,
        workflow_step: str,
        duration_days: int,
        today: date,
    ) -> tuple[date, date]:
        if workflow_step == "Tiếp nhận":
            start_date = today + timedelta(days=rng.randint(1, 7))
        elif workflow_step == "Lên chiến dịch":
            start_date = today - timedelta(days=rng.randint(0, 5))
        elif workflow_step in {"Đang chạy", "Cảnh báo"}:
            start_date = today - timedelta(days=rng.randint(5, max(duration_days - 5, 6)))
        else:
            start_date = today - timedelta(days=duration_days + rng.randint(2, 18))
        return start_date, start_date + timedelta(days=duration_days)

    def _random_service_metrics(
        self,
        rng: random.Random,
        platform: str,
        workflow_step: str,
    ) -> tuple[float, float, float]:
        baseline = (2.0, 5500, 1.2)
        platform_baselines = {
            "Facebook": (2.4, 5200, 1.25),
            "Google": (3.6, 6800, 1.55),
            "TikTok": (2.9, 3900, 1.38),
            "Instagram": (2.2, 4700, 1.2),
            "YouTube": (1.6, 6200, 1.05),
            "Zalo": (2.0, 4100, 1.18),
            "LinkedIn": (1.4, 14500, 1.65),
        }
        for key, value in platform_baselines.items():
            if key in platform:
                baseline = value
                break

        if workflow_step == "Cảnh báo" and rng.random() < 0.45:
            ctr = round(rng.uniform(0.55, 1.15), 2)
        else:
            ctr = round(max(rng.uniform(baseline[0] - 0.55, baseline[0] + 0.75), 0.2), 2)
        roi = round(max(rng.uniform(baseline[2] - 0.25, baseline[2] + 0.45), 0.2), 2)
        cpc = round(max(rng.uniform(baseline[1] * 0.82, baseline[1] * 1.28), 500), 0)
        return ctr, roi, cpc

    def _migrate_existing_earnings(self, connection: sqlite3.Connection) -> None:
        campaigns = connection.execute(
            """
            SELECT cp.id, cp.customer_id, cp.spent, cp.roi
            FROM campaigns cp
            WHERE cp.workflow_step = 'Nghiệm thu'
              AND NOT EXISTS (SELECT 1 FROM earnings e WHERE e.campaign_id = cp.id)
            """
        ).fetchall()
        for campaign in campaigns:
            spent = float(campaign["spent"] or 0)
            roi = float(campaign["roi"] or 0)
            if spent > 0 and roi > 1:
                amount = round(spent * (roi - 1), 0)
                if amount > 0:
                    connection.execute(
                        """
                        INSERT INTO earnings (campaign_id, customer_id, amount, status, created_at)
                        VALUES (?, ?, ?, 'pending', datetime('now'))
                        """,
                        (campaign["id"], campaign["customer_id"], amount),
                    )

    def _alert_reason(self, workflow_step: str, budget: float, spent: float, ctr: float) -> str:
        if workflow_step != "Cảnh báo":
            return ""
        if budget and spent / budget >= 0.85:
            return "Ngân sách đã sử dụng trên 85%."
        if ctr < 1.2:
            return "Tỷ lệ nhấp thấp hơn ngưỡng 1.2%."
        return "Cần kiểm tra hiệu suất trước khi tiếp tục phân bổ ngân sách."

    def fetch_all(self, query: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        connection = self.connect()
        try:
            cursor = connection.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
        finally:
            connection.close()

    def fetch_one(self, query: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
        connection = self.connect()
        try:
            row = connection.execute(query, params).fetchone()
            return dict(row) if row else None
        finally:
            connection.close()

    def execute(self, query: str, params: tuple[Any, ...] = ()) -> int:
        with self.session() as connection:
            cursor = connection.execute(query, params)
            return cursor.lastrowid

    def backup(self, destination: Path) -> Path:
        destination = Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(self.db_path, destination)
        return destination
