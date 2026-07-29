from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd

from app.core.database import DatabaseManager
from app.utils.reporting import export_report_bundle


@dataclass(slots=True)
class ReportPayload:
    detail: pd.DataFrame
    summary: pd.DataFrame
    transactions: pd.DataFrame


class AdsManagementService:
    PLATFORMS = ["Facebook", "Google", "TikTok", "Instagram", "YouTube", "Zalo", "LinkedIn", "Đa kênh"]
    CUSTOMER_STATUSES = ["Tiềm năng", "Đang hợp tác", "Tạm ngưng"]
    WORKFLOW_STEPS = ["Tiếp nhận", "Lên chiến dịch", "Đang chạy", "Cảnh báo", "Nghiệm thu"]
    TRANSACTION_TYPES = ["Thu", "Chi"]
    PAYMENT_METHODS = ["Chuyển khoản", "Tiền mặt", "Thẻ quốc tế", "Ví điện tử"]
    PAYMENT_STATUSES = ["Đã thanh toán", "Chờ xử lý", "Công nợ"]
    EARNING_STATUSES = ["pending", "withdrawn"]

    TIER_RULES = [
        ("Vàng", 100_000_000, 10),
        ("Bạc", 50_000_000, 5),
        ("Đồng", 0, 0),
    ]

    STATUS_BY_WORKFLOW = {
        "Tiếp nhận": "Lên kế hoạch",
        "Lên chiến dịch": "Lên kế hoạch",
        "Đang chạy": "Đang chạy",
        "Cảnh báo": "Tạm dừng",
        "Nghiệm thu": "Hoàn thành",
    }

    def __init__(self, database: DatabaseManager) -> None:
        self.database = database

    def generate_code(self, prefix: str) -> str:
        return f"{prefix}-{datetime.now():%Y%m%d%H%M%S%f}"[:-3]

    def get_reference_data(self) -> dict[str, list[str]]:
        return {
            "platforms": self.PLATFORMS,
            "customer_statuses": self.CUSTOMER_STATUSES,
            "workflow_steps": self.WORKFLOW_STEPS,
            "transaction_types": self.TRANSACTION_TYPES,
            "payment_methods": self.PAYMENT_METHODS,
            "payment_statuses": self.PAYMENT_STATUSES,
        }

    def get_settings(self) -> dict[str, Any]:
        return self.database.fetch_one("SELECT * FROM settings WHERE id = 1") or {}

    def save_settings(self, payload: dict[str, Any]) -> None:
        self.database.execute(
            """
            UPDATE settings
            SET company_name = ?, email = ?, phone = ?, address = ?, tax_code = ?, updated_at = datetime('now')
            WHERE id = 1
            """,
            (
                payload["company_name"],
                payload.get("email", ""),
                payload.get("phone", ""),
                payload.get("address", ""),
                payload.get("tax_code", ""),
            ),
        )

    def tier_for_revenue(self, total_revenue: float | int | None) -> dict[str, Any]:
        revenue = float(total_revenue or 0)
        for tier, threshold, discount in self.TIER_RULES:
            if revenue >= threshold:
                return {"name": tier, "threshold": threshold, "discount_percent": discount}
        return {"name": "Đồng", "threshold": 0, "discount_percent": 0}

    def efficiency_score(self, ctr: float | int | None, roi: float | int | None, cpc: float | int | None) -> float:
        cpc_in_thousand = float(cpc or 0) / 1000
        score = (0.4 * float(ctr or 0)) + (0.4 * float(roi or 0)) - (0.2 * cpc_in_thousand)
        return round(score, 2)

    def list_service_packages(self) -> list[dict[str, Any]]:
        rows = self.database.fetch_all(
            """
            SELECT id, name, platform, channels, description, price, duration_days,
                   management_fee_percent, max_budget, weekly_report, kpi_commitment,
                   is_active, created_at
            FROM service_packages
            ORDER BY is_active DESC, name COLLATE NOCASE
            """
        )
        return [self._normalize_package(row) for row in rows]

    def active_service_packages(self) -> list[dict[str, Any]]:
        return [package for package in self.list_service_packages() if package["is_active"]]

    def get_service_package(self, package_id: int) -> dict[str, Any] | None:
        row = self.database.fetch_one(
            """
            SELECT id, name, platform, channels, description, price, duration_days,
                   management_fee_percent, max_budget, weekly_report, kpi_commitment,
                   is_active, created_at
            FROM service_packages
            WHERE id = ?
            """,
            (package_id,),
        )
        return self._normalize_package(row) if row else None

    def save_service_package(self, payload: dict[str, Any]) -> int | None:
        if not payload.get("name", "").strip():
            raise ValueError("Tên gói dịch vụ không được để trống.")
        if float(payload.get("management_fee_percent", 0)) < 0:
            raise ValueError("Phí quản lý không được âm.")

        params = (
            payload["name"].strip(),
            payload["platform"],
            payload.get("channels", payload["platform"]),
            payload.get("description", ""),
            float(payload.get("price", 0)),
            int(payload.get("duration_days", 30)),
            float(payload.get("management_fee_percent", 12)),
            float(payload.get("max_budget", 0)),
            1 if payload.get("weekly_report", False) else 0,
            payload.get("kpi_commitment", ""),
            1 if payload.get("is_active", True) else 0,
        )
        if payload.get("id"):
            self.database.execute(
                """
                UPDATE service_packages
                SET name = ?, platform = ?, channels = ?, description = ?, price = ?,
                    duration_days = ?, management_fee_percent = ?, max_budget = ?,
                    weekly_report = ?, kpi_commitment = ?, is_active = ?
                WHERE id = ?
                """,
                params + (payload["id"],),
            )
            return int(payload["id"])

        return self.database.execute(
            """
            INSERT INTO service_packages (
                name, platform, channels, description, price, duration_days,
                management_fee_percent, max_budget, weekly_report, kpi_commitment,
                is_active, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
            """,
            params,
        )

    def delete_service_package(self, package_id: int) -> None:
        usage = self.database.fetch_one(
            "SELECT COUNT(*) AS total FROM campaigns WHERE package_id = ?",
            (package_id,),
        )
        if usage and int(usage["total"] or 0) > 0:
            raise ValueError("Gói này đã có hợp đồng sử dụng. Hãy bỏ kích hoạt thay vì xóa để giữ lịch sử.")
        try:
            self.database.execute("DELETE FROM service_packages WHERE id = ?", (package_id,))
        except sqlite3.IntegrityError as error:
            raise ValueError("Không thể xóa gói dịch vụ đang gắn với hợp đồng/chiến dịch.") from error

    def list_client_profiles(self, search: str = "", status: str = "Tất cả") -> list[dict[str, Any]]:
        conditions = []
        params: list[Any] = []
        if search:
            keyword = f"%{search.strip()}%"
            conditions.append(
                "(c.code LIKE ? OR c.name LIKE ? OR IFNULL(c.company, '') LIKE ? OR IFNULL(c.phone, '') LIKE ?)"
            )
            params.extend([keyword, keyword, keyword, keyword])
        if status and status != "Tất cả":
            conditions.append("c.status = ?")
            params.append(status)

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        rows = self.database.fetch_all(
            f"""
            SELECT
                c.*,
                (SELECT COUNT(*) FROM campaigns cp WHERE cp.customer_id = c.id) AS campaign_count,
                (SELECT COUNT(*) FROM campaigns cp
                    WHERE cp.customer_id = c.id
                      AND COALESCE(cp.workflow_step, cp.status) IN ('Đang chạy', 'Cảnh báo')) AS active_campaigns,
                (SELECT COALESCE(SUM(cp.budget), 0) FROM campaigns cp WHERE cp.customer_id = c.id) AS total_budget,
                (SELECT COALESCE(SUM(cp.spent), 0) FROM campaigns cp WHERE cp.customer_id = c.id) AS total_spent,
                (SELECT COALESCE(SUM(t.amount), 0) FROM transactions t
                    WHERE t.customer_id = c.id AND t.type = 'Thu') AS total_revenue
            FROM customers c
            {where_clause}
            ORDER BY active_campaigns DESC, total_revenue DESC, c.name COLLATE NOCASE
            """,
            tuple(params),
        )
        return [self._decorate_client(row) for row in rows]

    def get_client_profile(self, customer_id: int) -> dict[str, Any]:
        customer = self.database.fetch_one(
            """
            SELECT
                c.*,
                (SELECT COUNT(*) FROM campaigns cp WHERE cp.customer_id = c.id) AS campaign_count,
                (SELECT COUNT(*) FROM campaigns cp
                    WHERE cp.customer_id = c.id
                      AND COALESCE(cp.workflow_step, cp.status) IN ('Đang chạy', 'Cảnh báo')) AS active_campaigns,
                (SELECT COALESCE(SUM(cp.budget), 0) FROM campaigns cp WHERE cp.customer_id = c.id) AS total_budget,
                (SELECT COALESCE(SUM(cp.spent), 0) FROM campaigns cp WHERE cp.customer_id = c.id) AS total_spent,
                (SELECT COALESCE(SUM(t.amount), 0) FROM transactions t
                    WHERE t.customer_id = c.id AND t.type = 'Thu') AS total_revenue
            FROM customers c
            WHERE c.id = ?
            """,
            (customer_id,),
        )
        if not customer:
            raise ValueError("Không tìm thấy khách hàng.")

        client = self._decorate_client(customer)
        campaigns = [self._decorate_campaign(row) for row in self._client_campaign_rows(customer_id)]
        platform_distribution = self._platform_distribution(customer_id)
        wallet_history = self._wallet_history(customer_id)
        suggestions = self._client_suggestions(client, campaigns)
        earnings = self._earnings_summary(customer_id)
        return {
            "client": client,
            "campaigns": campaigns,
            "platform_distribution": platform_distribution,
            "wallet_history": wallet_history,
            "suggestions": suggestions,
            "earnings": earnings,
        }

    def save_customer(self, payload: dict[str, Any]) -> int | None:
        params = (
            payload["code"],
            payload["name"],
            payload.get("company", ""),
            payload.get("phone", ""),
            payload.get("email", ""),
            payload.get("address", ""),
            payload["status"],
            float(payload.get("internal_balance", 0)),
            payload.get("avatar_color", "#2563eb"),
            payload.get("note", ""),
        )
        try:
            if payload.get("id"):
                self.database.execute(
                    """
                    UPDATE customers
                    SET code = ?, name = ?, company = ?, phone = ?, email = ?, address = ?,
                        status = ?, internal_balance = ?, avatar_color = ?, note = ?
                    WHERE id = ?
                    """,
                    params + (payload["id"],),
                )
                return payload["id"]

            return self.database.execute(
                """
                INSERT INTO customers (
                    code, name, company, phone, email, address, status,
                    internal_balance, avatar_color, note, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
                """,
                params,
            )
        except sqlite3.IntegrityError as error:
            raise ValueError("Mã khách hàng đã tồn tại. Vui lòng dùng mã khác.") from error

    def delete_customer(self, customer_id: int) -> None:
        customer = self.database.fetch_one("SELECT id FROM customers WHERE id = ?", (customer_id,))
        if not customer:
            raise ValueError("Không tìm thấy khách hàng.")
        try:
            with self.database.session() as connection:
                connection.execute("DELETE FROM earnings WHERE customer_id = ?", (customer_id,))
                connection.execute("DELETE FROM transactions WHERE customer_id = ?", (customer_id,))
                connection.execute("DELETE FROM campaigns WHERE customer_id = ?", (customer_id,))
                connection.execute("DELETE FROM customers WHERE id = ?", (customer_id,))
        except sqlite3.IntegrityError as error:
            raise ValueError("Không thể xóa khách hàng đang có dữ liệu liên quan.") from error

    def deposit_wallet(self, customer_id: int, amount: float, note: str = "") -> None:
        amount = float(amount)
        if amount <= 0:
            raise ValueError("Số tiền nạp phải lớn hơn 0.")

        with self.database.session() as connection:
            customer = connection.execute(
                "SELECT id FROM customers WHERE id = ?",
                (customer_id,),
            ).fetchone()
            if not customer:
                raise ValueError("Không tìm thấy khách hàng.")

            connection.execute(
                "UPDATE customers SET internal_balance = internal_balance + ? WHERE id = ?",
                (amount, customer_id),
            )
            connection.execute(
                """
                INSERT INTO transactions (
                    code, customer_id, campaign_id, transaction_date, type, category, amount,
                    payment_method, payment_status, note, created_at
                )
                VALUES (?, ?, NULL, ?, 'Thu', 'Nạp ví nội bộ', ?, 'Ví điện tử', 'Đã thanh toán', ?, datetime('now'))
                """,
                (self.generate_code("TX"), customer_id, date.today().isoformat(), amount, note),
            )

    def calculate_service_quote(
        self,
        package_id: int,
        budget: float,
        client_total_revenue: float | int | None = 0,
    ) -> dict[str, Any]:
        package = self.get_service_package(package_id)
        if not package:
            raise ValueError("Vui lòng chọn gói dịch vụ.")

        budget = float(budget)
        if budget <= 0:
            raise ValueError("Ngân sách phải lớn hơn 0.")
        if package["max_budget"] and budget > package["max_budget"]:
            raise ValueError(
                f"Ngân sách vượt giới hạn của gói {package['name']} "
                f"({package['max_budget']:,.0f} VNĐ)."
            )

        tier = self.tier_for_revenue(client_total_revenue)
        fee_percent = max(float(package["management_fee_percent"]) - float(tier["discount_percent"]), 0)
        management_fee = round(budget * fee_percent / 100, 0)
        total_required = budget + management_fee + float(package.get("price") or 0)
        return {
            "package": package,
            "tier": tier,
            "budget": budget,
            "fee_percent": fee_percent,
            "management_fee": management_fee,
            "base_price": float(package.get("price") or 0),
            "total_required": total_required,
            "kpi_commitment": package.get("kpi_commitment", ""),
        }

    def create_service_contract(self, payload: dict[str, Any]) -> int:
        customer_id = int(payload["customer_id"])
        budget = float(payload["budget"])
        client = self.get_client_profile(customer_id)["client"]
        quote = self.calculate_service_quote(payload["package_id"], budget, client["total_revenue"])
        package = quote["package"]

        if client["internal_balance"] < quote["total_required"]:
            missing = quote["total_required"] - client["internal_balance"]
            raise ValueError(f"Số dư ví chưa đủ. Cần nạp thêm {missing:,.0f} VNĐ.")

        start_date = payload.get("start_date") or date.today()
        if isinstance(start_date, str):
            start_date_obj = date.fromisoformat(start_date)
        else:
            start_date_obj = start_date
        raw_end = payload.get("end_date")
        if raw_end:
            end_date = raw_end if isinstance(raw_end, date) else date.fromisoformat(str(raw_end))
        else:
            end_date = start_date_obj + timedelta(days=int(package["duration_days"]))

        code = self.generate_code("HD")
        campaign_name = payload.get("name") or f"{package['name']} - {client['name']}"
        platform = package["channels"] or package["platform"]
        objective = payload.get("objective") or package["kpi_commitment"]
        with self.database.session() as connection:
            cursor = connection.execute(
                """
                INSERT INTO campaigns (
                    code, customer_id, package_id, name, platform, objective, budget, spent,
                    status, workflow_step, start_date, end_date, manager, ctr, roi, cpc,
                    clicks, impressions, conversions, alert_reason, note, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, 0, 'Lên kế hoạch', 'Tiếp nhận', ?, ?, ?,
                        0, 0, 0, 0, 0, 0, '', ?, datetime('now'))
                """,
                (
                    code,
                    customer_id,
                    package["id"],
                    campaign_name,
                    platform,
                    objective,
                    budget,
                    start_date_obj.isoformat(),
                    end_date.isoformat(),
                    payload.get("manager", ""),
                    payload.get("note", ""),
                ),
            )
            campaign_id = cursor.lastrowid
            connection.execute(
                "UPDATE customers SET internal_balance = internal_balance - ? WHERE id = ?",
                (quote["total_required"], customer_id),
            )
            connection.execute(
                """
                INSERT INTO transactions (
                    code, customer_id, campaign_id, transaction_date, type, category, amount,
                    payment_method, payment_status, note, created_at
                )
                VALUES (?, ?, ?, ?, 'Chi', ?, ?, 'Ví điện tử', 'Đã thanh toán', ?, datetime('now'))
                """,
                (
                    self.generate_code("TX"),
                    customer_id,
                    campaign_id,
                    start_date_obj.isoformat(),
                    f"Trừ ví hợp đồng {package['name']}",
                    quote["total_required"],
                    f"Ngân sách {budget:,.0f} VNĐ, phí quản lý {quote['fee_percent']}%.",
                ),
            )
        return int(campaign_id)

    def _old_contract_value(self, package_id: int | None, budget: float, total_revenue: float) -> float:
        if package_id:
            quote = self.calculate_service_quote(package_id, budget, total_revenue)
            return quote["total_required"]
        return budget

    def update_service_contract(self, campaign_id: int, payload: dict[str, Any]) -> None:
        campaign = self.database.fetch_one(
            "SELECT package_id, budget, customer_id FROM campaigns WHERE id = ?",
            (campaign_id,),
        )
        if not campaign:
            raise ValueError("Không tìm thấy hợp đồng.")

        old_budget = float(campaign["budget"] or 0)
        new_budget = float(payload["budget"])
        customer_id = int(campaign["customer_id"])
        old_package_id = campaign["package_id"]

        start_date = payload.get("start_date") or date.today()
        if isinstance(start_date, str):
            start_date_obj = date.fromisoformat(start_date)
        else:
            start_date_obj = start_date
        raw_end = payload.get("end_date")
        end_date_obj = raw_end if isinstance(raw_end, date) else date.fromisoformat(str(raw_end))

        new_package_id = int(payload["package_id"])

        if new_package_id != old_package_id or new_budget != old_budget:
            client = self.get_client_profile(customer_id)["client"]
            new_value = self.calculate_service_quote(new_package_id, new_budget, client["total_revenue"])["total_required"]
            old_value = self._old_contract_value(old_package_id, old_budget, client["total_revenue"])
            diff = new_value - old_value
            if diff > 0 and client["internal_balance"] < diff:
                raise ValueError(f"Số dư ví không đủ để cập nhật. Cần thêm {diff:,.0f} VNĐ.")

        self.database.execute(
            """
            UPDATE campaigns
            SET package_id = ?, budget = ?, start_date = ?, end_date = ?,
                manager = ?, objective = ?
            WHERE id = ?
            """,
            (
                new_package_id,
                new_budget,
                start_date_obj.isoformat(),
                end_date_obj.isoformat(),
                payload.get("manager", ""),
                payload.get("objective", ""),
                campaign_id,
            ),
        )

        if new_package_id != old_package_id or new_budget != old_budget:
            client = self.get_client_profile(customer_id)["client"]
            old_value = self._old_contract_value(old_package_id, old_budget, client["total_revenue"])
            new_value = self.calculate_service_quote(new_package_id, new_budget, client["total_revenue"])["total_required"]
            diff = new_value - old_value

            if diff > 0:
                with self.database.session() as connection:
                    connection.execute(
                        "UPDATE customers SET internal_balance = internal_balance - ? WHERE id = ?",
                        (diff, customer_id),
                    )
                    connection.execute(
                        """
                        INSERT INTO transactions (
                            code, customer_id, campaign_id, transaction_date, type, category, amount,
                            payment_method, payment_status, note, created_at
                        )
                        VALUES (?, ?, ?, ?, 'Chi', ?, ?, 'Ví điện tử', 'Đã thanh toán', ?, datetime('now'))
                        """,
                        (
                            self.generate_code("TX"),
                            customer_id,
                            campaign_id,
                            date.today().isoformat(),
                            f"Trừ ví điều chỉnh hợp đồng #{campaign_id}",
                            diff,
                            f"Thay đổi gói/ngân sách: chênh lệch {diff:,.0f} VNĐ",
                        ),
                    )
            elif diff < 0:
                refund = abs(diff)
                with self.database.session() as connection:
                    connection.execute(
                        "UPDATE customers SET internal_balance = internal_balance + ? WHERE id = ?",
                        (refund, customer_id),
                    )
                    connection.execute(
                        """
                        INSERT INTO transactions (
                            code, customer_id, campaign_id, transaction_date, type, category, amount,
                            payment_method, payment_status, note, created_at
                        )
                        VALUES (?, ?, ?, ?, 'Thu', ?, ?, 'Ví điện tử', 'Đã thanh toán', ?, datetime('now'))
                        """,
                        (
                            self.generate_code("TX"),
                            customer_id,
                            campaign_id,
                            date.today().isoformat(),
                            f"Hoàn tiền điều chỉnh hợp đồng #{campaign_id}",
                            refund,
                            f"Thay đổi gói/ngân sách: hoàn {refund:,.0f} VNĐ",
                        ),
                    )

    def update_campaign_workflow(self, campaign_id: int, workflow_step: str) -> None:
        if workflow_step not in self.WORKFLOW_STEPS:
            raise ValueError("Trạng thái workflow không hợp lệ.")
        status = self.STATUS_BY_WORKFLOW.get(workflow_step, workflow_step)
        self.database.execute(
            "UPDATE campaigns SET workflow_step = ?, status = ? WHERE id = ?",
            (workflow_step, status, campaign_id),
        )

    def update_campaign_performance(self, payload: dict[str, Any]) -> None:
        spent = float(payload.get("spent", 0))
        ctr = float(payload.get("ctr", 0))
        roi = float(payload.get("roi", 0))
        cpc = float(payload.get("cpc", 0))
        clicks = int(spent / cpc) if cpc > 0 else int(payload.get("clicks", 0) or 0)
        impressions = int(clicks / (ctr / 100)) if ctr > 0 else int(payload.get("impressions", 0) or 0)
        conversions = int(payload.get("conversions", 0) or 0)
        campaign = self.database.fetch_one(
            "SELECT budget, workflow_step, customer_id, end_date FROM campaigns WHERE id = ?",
            (payload["id"],),
        )
        if not campaign:
            raise ValueError("Không tìm thấy chiến dịch.")

        current_workflow = campaign["workflow_step"] or ""
        customer_id = campaign["customer_id"]

        workflow_step = payload.get("workflow_step", "")
        alert_reason = ""
        budget = float(campaign["budget"] or 0)
        if budget and spent / budget >= 0.85:
            workflow_step = "Cảnh báo"
            alert_reason = "Ngân sách đã sử dụng trên 85%."
        elif ctr and ctr < 1.2:
            workflow_step = "Cảnh báo"
            alert_reason = "Tỷ lệ nhấp thấp hơn ngưỡng 1.2%."
        elif not workflow_step:
            workflow_step = "Đang chạy"

        if workflow_step == "Nghiệm thu" and current_workflow != "Nghiệm thu":
            existing = self.database.fetch_one(
                "SELECT id FROM earnings WHERE campaign_id = ?",
                (payload["id"],),
            )
            if not existing:
                earnings_amount = self._calculate_earnings(spent, roi)
                if earnings_amount > 0:
                    self._create_earnings(payload["id"], customer_id, earnings_amount)

        status = self.STATUS_BY_WORKFLOW.get(workflow_step, "Đang chạy")
        end_date = payload.get("end_date")
        if end_date is not None:
            end_date_str = end_date.isoformat() if isinstance(end_date, date) else str(end_date)
        else:
            end_date_str = campaign.get("end_date", "")
        self.database.execute(
            """
            UPDATE campaigns
            SET spent = ?, ctr = ?, roi = ?, cpc = ?, clicks = ?, impressions = ?,
                conversions = ?, workflow_step = ?, status = ?, alert_reason = ?,
                end_date = ?
            WHERE id = ?
            """,
            (
                spent,
                ctr,
                roi,
                cpc,
                clicks,
                impressions,
                conversions,
                workflow_step,
                status,
                alert_reason,
                end_date_str,
                payload["id"],
            ),
        )

    def delete_campaign(self, campaign_id: int) -> None:
        campaign = self.database.fetch_one("SELECT id, customer_id FROM campaigns WHERE id = ?", (campaign_id,))
        if not campaign:
            raise ValueError("Không tìm thấy hợp đồng.")
        try:
            with self.database.session() as connection:
                connection.execute("DELETE FROM earnings WHERE campaign_id = ?", (campaign_id,))
                connection.execute("DELETE FROM transactions WHERE campaign_id = ?", (campaign_id,))
                connection.execute("DELETE FROM campaigns WHERE id = ?", (campaign_id,))
        except sqlite3.IntegrityError as error:
            raise ValueError("Không thể xóa hợp đồng đang có dữ liệu liên quan.") from error

    def build_report(self, month: int, year: int) -> ReportPayload:
        start_date = date(year, month, 1)
        end_date = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)

        campaign_rows = self.database.fetch_all(
            """
            SELECT
                cp.code AS contract_code,
                cp.name AS service_name,
                cp.platform,
                IFNULL(sp.name, '') AS package_name,
                cp.budget,
                cp.spent,
                cp.workflow_step,
                cp.ctr,
                cp.roi,
                cp.cpc,
                c.name AS client_name,
                IFNULL(c.company, '') AS client_company,
                COALESCE(SUM(CASE WHEN t.type = 'Thu' THEN t.amount ELSE 0 END), 0) AS wallet_in,
                COALESCE(SUM(CASE WHEN t.type = 'Chi' THEN t.amount ELSE 0 END), 0) AS wallet_out
            FROM campaigns cp
            INNER JOIN customers c ON c.id = cp.customer_id
            LEFT JOIN service_packages sp ON sp.id = cp.package_id
            LEFT JOIN transactions t
                ON t.campaign_id = cp.id
                AND t.transaction_date >= ?
                AND t.transaction_date < ?
            GROUP BY cp.id
            ORDER BY wallet_out DESC, cp.start_date DESC
            """,
            (start_date.isoformat(), end_date.isoformat()),
        )
        for row in campaign_rows:
            row["efficiency_score"] = self.efficiency_score(row["ctr"], row["roi"], row["cpc"])

        detail = pd.DataFrame(campaign_rows)
        if detail.empty:
            detail = pd.DataFrame(
                columns=[
                    "contract_code",
                    "service_name",
                    "platform",
                    "package_name",
                    "budget",
                    "spent",
                    "workflow_step",
                    "ctr",
                    "roi",
                    "cpc",
                    "client_name",
                    "client_company",
                    "wallet_in",
                    "wallet_out",
                    "efficiency_score",
                ]
            )
        detail.rename(
            columns={
                "contract_code": "Mã hợp đồng",
                "service_name": "Dịch vụ",
                "platform": "Nền tảng",
                "package_name": "Gói",
                "budget": "Ngân sách",
                "spent": "Đã chi",
                "workflow_step": "Quy trình",
                "ctr": "Tỷ lệ nhấp (%)",
                "roi": "Lợi tức",
                "cpc": "Giá mỗi nhấp",
                "client_name": "Khách hàng",
                "client_company": "Doanh nghiệp",
                "wallet_in": "Nạp ví",
                "wallet_out": "Trừ ví",
                "efficiency_score": "Chỉ số hiệu quả",
            },
            inplace=True,
        )

        summary = pd.DataFrame(columns=["Nền tảng", "Ngân sách", "Đã chi", "Trừ ví", "Chỉ số hiệu quả"])
        if not detail.empty:
            summary = (
                detail.groupby("Nền tảng")
                .agg(
                    {
                        "Ngân sách": "sum",
                        "Đã chi": "sum",
                        "Trừ ví": "sum",
                        "Chỉ số hiệu quả": "mean",
                    }
                )
                .reset_index()
                .sort_values("Chỉ số hiệu quả", ascending=False)
            )

        transaction_rows = self.database.fetch_all(
            """
            SELECT
                t.transaction_date AS date_key,
                t.code AS tx_code,
                c.name AS client_name,
                IFNULL(cp.name, '') AS service_name,
                t.type,
                t.category,
                t.amount,
                t.payment_method,
                t.payment_status,
                IFNULL(t.note, '') AS note
            FROM transactions t
            INNER JOIN customers c ON c.id = t.customer_id
            LEFT JOIN campaigns cp ON cp.id = t.campaign_id
            WHERE t.transaction_date >= ? AND t.transaction_date < ?
            ORDER BY t.transaction_date DESC, t.created_at DESC
            """,
            (start_date.isoformat(), end_date.isoformat()),
        )
        transactions = pd.DataFrame(transaction_rows)
        if transactions.empty:
            transactions = pd.DataFrame(
                columns=[
                    "Ngày",
                    "Mã giao dịch",
                    "Khách hàng",
                    "Dịch vụ",
                    "Loại",
                    "Danh mục",
                    "Số tiền",
                    "Phương thức",
                    "Thanh toán",
                    "Ghi chú",
                ]
            )
        else:
            transactions.rename(
                columns={
                    "date_key": "Ngày",
                    "tx_code": "Mã giao dịch",
                    "client_name": "Khách hàng",
                    "service_name": "Dịch vụ",
                    "type": "Loại",
                    "category": "Danh mục",
                    "amount": "Số tiền",
                    "payment_method": "Phương thức",
                    "payment_status": "Thanh toán",
                    "note": "Ghi chú",
                },
                inplace=True,
            )

        return ReportPayload(detail=detail, summary=summary, transactions=transactions)

    def export_report(self, destination: Path, month: int, year: int) -> Path:
        payload = self.build_report(month, year)
        return export_report_bundle(destination, payload.detail, payload.summary, payload.transactions)

    def _normalize_package(self, row: dict[str, Any]) -> dict[str, Any]:
        normalized = dict(row)
        normalized["price"] = float(normalized.get("price") or 0)
        normalized["duration_days"] = int(normalized.get("duration_days") or 30)
        normalized["management_fee_percent"] = float(normalized.get("management_fee_percent") or 0)
        normalized["max_budget"] = float(normalized.get("max_budget") or 0)
        normalized["weekly_report"] = bool(normalized.get("weekly_report"))
        normalized["is_active"] = bool(normalized.get("is_active"))
        normalized["channels"] = normalized.get("channels") or normalized.get("platform") or ""
        return normalized

    def _decorate_client(self, row: dict[str, Any]) -> dict[str, Any]:
        client = dict(row)
        client["internal_balance"] = float(client.get("internal_balance") or 0)
        client["campaign_count"] = int(client.get("campaign_count") or 0)
        client["active_campaigns"] = int(client.get("active_campaigns") or 0)
        client["total_budget"] = float(client.get("total_budget") or 0)
        client["total_spent"] = float(client.get("total_spent") or 0)
        client["total_revenue"] = float(client.get("total_revenue") or 0)
        tier = self.tier_for_revenue(client["total_revenue"])
        client["tier"] = tier["name"]
        client["discount_percent"] = tier["discount_percent"]
        return client

    def _client_campaign_rows(self, customer_id: int) -> list[dict[str, Any]]:
        return self.database.fetch_all(
            """
            SELECT
                cp.*,
                IFNULL(sp.name, '') AS package_name,
                IFNULL(sp.management_fee_percent, 0) AS package_fee_percent,
                IFNULL(sp.kpi_commitment, '') AS kpi_commitment
            FROM campaigns cp
            LEFT JOIN service_packages sp ON sp.id = cp.package_id
            WHERE cp.customer_id = ?
            ORDER BY
                CASE COALESCE(cp.workflow_step, cp.status)
                    WHEN 'Cảnh báo' THEN 0
                    WHEN 'Đang chạy' THEN 1
                    WHEN 'Lên chiến dịch' THEN 2
                    WHEN 'Tiếp nhận' THEN 3
                    WHEN 'Nghiệm thu' THEN 4
                    ELSE 5
                END,
                cp.start_date DESC
            """,
            (customer_id,),
        )

    def _decorate_campaign(self, row: dict[str, Any]) -> dict[str, Any]:
        campaign = dict(row)
        campaign["budget"] = float(campaign.get("budget") or 0)
        campaign["spent"] = float(campaign.get("spent") or 0)
        campaign["ctr"] = float(campaign.get("ctr") or 0)
        campaign["roi"] = float(campaign.get("roi") or 0)
        campaign["cpc"] = float(campaign.get("cpc") or 0)
        campaign["budget_usage"] = round((campaign["spent"] / campaign["budget"]) * 100, 1) if campaign["budget"] else 0
        campaign["efficiency_score"] = self.efficiency_score(campaign["ctr"], campaign["roi"], campaign["cpc"])
        workflow_step = campaign.get("workflow_step") or campaign.get("status") or "Tiếp nhận"
        alert_reason = campaign.get("alert_reason") or ""
        if campaign["budget_usage"] >= 85 and workflow_step != "Nghiệm thu":
            workflow_step = "Cảnh báo"
            alert_reason = alert_reason or "Ngân sách đã sử dụng trên 85%."
        elif campaign["ctr"] and campaign["ctr"] < 1.2 and workflow_step != "Nghiệm thu":
            workflow_step = "Cảnh báo"
            alert_reason = alert_reason or "Tỷ lệ nhấp thấp hơn ngưỡng 1.2%."
        campaign["workflow_step"] = workflow_step
        campaign["alert_reason"] = alert_reason
        return campaign

    def _platform_distribution(self, customer_id: int) -> list[dict[str, Any]]:
        rows = self.database.fetch_all(
            """
            SELECT platform, COALESCE(SUM(CASE WHEN spent > 0 THEN spent ELSE budget END), 0) AS amount
            FROM campaigns
            WHERE customer_id = ?
            GROUP BY platform
            HAVING amount > 0
            ORDER BY amount DESC
            """,
            (customer_id,),
        )
        total = sum(float(row["amount"] or 0) for row in rows)
        for row in rows:
            row["amount"] = float(row["amount"] or 0)
            row["percent"] = round(row["amount"] * 100 / total, 1) if total else 0
        return rows

    def _wallet_history(self, customer_id: int) -> list[dict[str, Any]]:
        return self.database.fetch_all(
            """
            SELECT id, code, transaction_date, type, category, amount, payment_method, payment_status, note
            FROM transactions
            WHERE customer_id = ?
            ORDER BY transaction_date DESC, created_at DESC
            LIMIT 12
            """,
            (customer_id,),
        )

    def _client_suggestions(self, client: dict[str, Any], campaigns: list[dict[str, Any]]) -> list[str]:
        suggestions: list[str] = []
        active_campaigns = [row for row in campaigns if row["workflow_step"] in {"Đang chạy", "Cảnh báo"}]
        remaining_budget = sum(max(row["budget"] - row["spent"], 0) for row in active_campaigns)
        if active_campaigns and client["internal_balance"] < remaining_budget * 0.2:
            suggestions.append("Số dư ví thấp so với ngân sách còn lại. Nên nạp thêm trước khi mở rộng chiến dịch.")

        alerts = [row for row in campaigns if row["workflow_step"] == "Cảnh báo"]
        if alerts:
            suggestions.append(f"{len(alerts)} dịch vụ đang ở trạng thái cảnh báo. Ưu tiên kiểm tra ngân sách và tỷ lệ nhấp.")

        platform_cpc: dict[str, list[float]] = {}
        for row in campaigns:
            if row["cpc"] > 0:
                platform_cpc.setdefault(row["platform"], []).append(row["cpc"])
        facebook_avg = self._avg(platform_cpc.get("Facebook", []))
        tiktok_avg = self._avg(platform_cpc.get("TikTok", []))
        if facebook_avg and tiktok_avg and tiktok_avg <= facebook_avg * 0.8:
            suggestions.append(
                "Dựa trên dữ liệu 7 ngày gần nhất, TikTok đang rẻ hơn Facebook ít nhất 20%. "
                "Đề xuất chuyển một phần ngân sách thử nghiệm sang TikTok."
            )

        scored = [row for row in campaigns if row["efficiency_score"] != 0]
        if scored:
            best = max(scored, key=lambda row: row["efficiency_score"])
            suggestions.append(
                f"Nền tảng hiệu quả nhất hiện tại là {best['platform']} "
                f"với chỉ số hiệu quả {best['efficiency_score']}."
            )

        budget_remaining = max(client["total_budget"] - client["total_spent"], 0)
        if budget_remaining > 0 and client["active_campaigns"] > 0:
            suggestions.append(
                f"Ngân sách còn lại {budget_remaining:,.0f} VNĐ. "
                f"Cân nhắc bổ sung chiến dịch hoặc gia hạn các dịch vụ đang chạy tốt."
            )

        completed = [row for row in campaigns if row["workflow_step"] == "Nghiệm thu"]
        if completed:
            avg_roi = sum(row["roi"] for row in completed) / len(completed)
            if avg_roi > 1.5:
                suggestions.append(
                    f"Các dịch vụ đã nghiệm thu đạt lợi tức trung bình {avg_roi:.2f}x. "
                    f"Nên đề xuất khách hàng tái ký hợp đồng với ngân sách cao hơn."
                )

        if not suggestions:
            suggestions.append("Hồ sơ đang ổn định. Tiếp tục theo dõi tỷ lệ nhấp, lợi tức và giá mỗi nhấp trước kỳ báo cáo kế tiếp.")
        return suggestions[:5]

    def _calculate_earnings(self, spent: float, roi: float) -> float:
        roi = float(roi or 0)
        spent = float(spent or 0)
        if roi > 1 and spent > 0:
            return round(spent * (roi - 1), 0)
        return 0.0

    def _create_earnings(self, campaign_id: int, customer_id: int, amount: float) -> int:
        return self.database.execute(
            """
            INSERT INTO earnings (campaign_id, customer_id, amount, status, created_at)
            VALUES (?, ?, ?, 'pending', datetime('now'))
            """,
            (campaign_id, customer_id, amount),
        )

    def _earnings_summary(self, customer_id: int) -> dict[str, Any]:
        rows = self.database.fetch_all(
            """
            SELECT
                COALESCE(SUM(CASE WHEN status = 'pending' THEN amount ELSE 0 END), 0) AS pending_amount,
                COALESCE(SUM(CASE WHEN status = 'withdrawn' THEN amount ELSE 0 END), 0) AS withdrawn_amount,
                COUNT(*) AS total_count,
                COALESCE(SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END), 0) AS pending_count
            FROM earnings
            WHERE customer_id = ?
            """,
            (customer_id,),
        )
        if rows:
            return {
                "pending_amount": float(rows[0]["pending_amount"]),
                "withdrawn_amount": float(rows[0]["withdrawn_amount"]),
                "total_count": int(rows[0]["total_count"]),
                "pending_count": int(rows[0]["pending_count"]),
            }
        return {"pending_amount": 0, "withdrawn_amount": 0, "total_count": 0, "pending_count": 0}

    def withdraw_all_earnings(self, customer_id: int) -> float:
        pending = self.database.fetch_all(
            "SELECT id, amount FROM earnings WHERE customer_id = ? AND status = 'pending'",
            (customer_id,),
        )
        if not pending:
            raise ValueError("Không có thu hoạch nào để rút.")

        total_amount = sum(float(row["amount"]) for row in pending)
        count = len(pending)

        with self.database.session() as connection:
            connection.execute(
                "UPDATE earnings SET status = 'withdrawn', withdrawn_at = datetime('now') WHERE customer_id = ? AND status = 'pending'",
                (customer_id,),
            )
            connection.execute(
                "UPDATE customers SET internal_balance = internal_balance + ? WHERE id = ?",
                (total_amount, customer_id),
            )
            connection.execute(
                """
                INSERT INTO transactions (
                    code, customer_id, campaign_id, transaction_date, type, category, amount,
                    payment_method, payment_status, note, created_at
                )
                VALUES (?, ?, NULL, ?, 'Thu', 'Rút thu hoạch từ chiến dịch', ?, 'Ví điện tử', 'Đã thanh toán', ?, datetime('now'))
                """,
                (
                    self.generate_code("TX"),
                    customer_id,
                    date.today().isoformat(),
                    total_amount,
                    f"Rút {count} khoản thu hoạch, tổng {total_amount:,.0f} VNĐ",
                ),
            )

        return total_amount

    def _avg(self, values: list[float]) -> float:
        return sum(values) / len(values) if values else 0
