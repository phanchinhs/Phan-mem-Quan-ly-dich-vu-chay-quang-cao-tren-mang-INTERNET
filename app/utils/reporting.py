from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

CURRENCY_LABEL = "VNĐ"


def format_currency(value: float | int | None) -> str:
    numeric = float(value or 0)
    return f"{numeric:,.0f} {CURRENCY_LABEL}"


def _formatted_excel_width(value: object, is_money: bool) -> int:
    if value is None:
        return 0
    if is_money:
        try:
            return len(f"{float(value):,.0f} {CURRENCY_LABEL}")
        except (TypeError, ValueError):
            return len(str(value))
    return len(str(value))


def export_report_bundle(
    destination: Path,
    detail_df: pd.DataFrame,
    summary_df: pd.DataFrame,
    transaction_df: pd.DataFrame,
) -> Path:
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    with pd.ExcelWriter(destination, engine="openpyxl") as writer:
        detail_df.to_excel(writer, sheet_name="Báo cáo dịch vụ", index=False)
        summary_df.to_excel(writer, sheet_name="Tổng hợp nền tảng", index=False)
        transaction_df.to_excel(writer, sheet_name="Giao dịch ví", index=False)

    workbook = load_workbook(destination)
    money_columns = {
        "Báo cáo dịch vụ": {"Ngân sách", "Đã chi", "Nạp ví", "Trừ ví", "Giá mỗi nhấp"},
        "Tổng hợp nền tảng": {"Ngân sách", "Đã chi", "Trừ ví"},
        "Giao dịch ví": {"Số tiền"},
    }

    header_fill = PatternFill("solid", fgColor="123B5D")
    header_font = Font(color="FFFFFF", bold=True)
    centered = Alignment(horizontal="center", vertical="center")

    for sheet_name in workbook.sheetnames:
        sheet = workbook[sheet_name]
        if sheet.max_row == 0:
            continue
        money_headers = money_columns.get(sheet_name, set())

        for cell in sheet[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = centered

        headers = {sheet.cell(row=1, column=index).value: index for index in range(1, sheet.max_column + 1)}
        for header, index in headers.items():
            max_length = len(str(header))
            for row in sheet.iter_rows(min_row=2, min_col=index, max_col=index):
                cell = row[0]
                cell.alignment = Alignment(vertical="center")
                is_money_column = header in money_headers
                if is_money_column and cell.value is not None:
                    cell.number_format = f'#,##0 "{CURRENCY_LABEL}"'
                    cell.alignment = Alignment(horizontal="right", vertical="center")
                max_length = max(max_length, _formatted_excel_width(cell.value, is_money_column))
            padding = 6 if header in money_headers else 4
            min_width = 18 if header in money_headers else 0
            sheet.column_dimensions[get_column_letter(index)].width = max(min(max_length + padding, 40), min_width)

        sheet.freeze_panes = "A2"

    workbook.save(destination)
    return destination
