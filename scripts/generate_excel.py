#!/usr/bin/env python3
"""
Generate a formatted Excel pricing analysis spreadsheet.
Reads pricing JSON from stdin, writes .xlsx to the specified output path.

Usage: echo '{"procurement_history": [...], ...}' | python3 scripts/generate_excel.py output.xlsx
  Or:  python3 scripts/generate_excel.py output.xlsx pricing_data.json
"""

import json
import sys
from datetime import datetime
from pathlib import Path
from statistics import mean, median

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side, numbers
from openpyxl.utils import get_column_letter


# Styles
HEADER_FONT = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
HEADER_FILL = PatternFill(start_color="2F5496", end_color="2F5496", fill_type="solid")
SURPLUS_FILL = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
HIGHLIGHT_FILL = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
CURRENCY_FORMAT = '#,##0.00'
QUANTITY_FORMAT = '#,##0'
THIN_BORDER = Border(
    left=Side(style="thin"),
    right=Side(style="thin"),
    top=Side(style="thin"),
    bottom=Side(style="thin"),
)


def format_award_date(date_str: str) -> str:
    """Convert YYYYMMDD to readable date."""
    try:
        dt = datetime.strptime(str(date_str), "%Y%m%d")
        return dt.strftime("%Y-%m-%d")
    except ValueError:
        return str(date_str)


def apply_header_style(ws, row, num_cols):
    """Apply header styling to a row."""
    for col in range(1, num_cols + 1):
        cell = ws.cell(row=row, column=col)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = THIN_BORDER


def auto_column_width(ws):
    """Auto-adjust column widths."""
    for col in ws.columns:
        max_length = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.value:
                max_length = max(max_length, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = min(max_length + 3, 30)


def generate_pricing_excel(data: dict, output_path: str):
    """Generate the pricing analysis Excel workbook."""
    procurement_history = data.get("procurement_history", [])
    solicitation = data.get("solicitation", {})
    markup_pct = data.get("markup_percentage", 12.0)

    # Calculate pricing statistics (exclude surplus)
    non_surplus = [e for e in procurement_history if not e.get("surplus_material", False)]
    prices = [e["unit_cost"] for e in non_surplus]

    if not prices:
        print("Error: No non-surplus pricing data found", file=sys.stderr)
        sys.exit(1)

    most_recent_price = non_surplus[0]["unit_cost"]  # sorted by date desc
    avg_price = mean(prices)
    median_price = median(prices)

    # Most common price (mode-ish: most frequent)
    price_counts = {}
    for p in prices:
        price_counts[p] = price_counts.get(p, 0) + 1
    most_common_price = max(price_counts, key=price_counts.get)

    quantity = solicitation.get("quantity", 0)
    markup_multiplier = 1 + (markup_pct / 100)

    wb = Workbook()

    # ─── Sheet 1: Procurement History ───
    ws1 = wb.active
    ws1.title = "Procurement History"

    headers = ["CAGE Code", "Contract Number", "Quantity", "Unit Cost", "Award Date", "Surplus", "Total Value"]
    for col, h in enumerate(headers, 1):
        ws1.cell(row=1, column=col, value=h)
    apply_header_style(ws1, 1, len(headers))

    for row_idx, entry in enumerate(procurement_history, 2):
        ws1.cell(row=row_idx, column=1, value=entry["cage_code"]).border = THIN_BORDER
        ws1.cell(row=row_idx, column=2, value=entry["contract_number"]).border = THIN_BORDER

        qty_cell = ws1.cell(row=row_idx, column=3, value=entry["quantity"])
        qty_cell.number_format = QUANTITY_FORMAT
        qty_cell.border = THIN_BORDER

        cost_cell = ws1.cell(row=row_idx, column=4, value=entry["unit_cost"])
        cost_cell.number_format = CURRENCY_FORMAT
        cost_cell.border = THIN_BORDER

        ws1.cell(row=row_idx, column=5, value=format_award_date(entry["award_date"])).border = THIN_BORDER

        surplus_cell = ws1.cell(row=row_idx, column=6, value="Yes" if entry.get("surplus_material") else "No")
        surplus_cell.border = THIN_BORDER

        total = entry["quantity"] * entry["unit_cost"]
        total_cell = ws1.cell(row=row_idx, column=7, value=total)
        total_cell.number_format = CURRENCY_FORMAT
        total_cell.border = THIN_BORDER

        # Highlight surplus rows
        if entry.get("surplus_material"):
            for col in range(1, len(headers) + 1):
                ws1.cell(row=row_idx, column=col).fill = SURPLUS_FILL

    auto_column_width(ws1)

    # ─── Sheet 2: Price Analysis ───
    ws2 = wb.create_sheet("Price Analysis")

    # Solicitation info section
    info_rows = [
        ("Solicitation Number", solicitation.get("solicitation_number", "N/A")),
        ("NSN", solicitation.get("nsn", "N/A")),
        ("Item Description", solicitation.get("item_description", "N/A")),
        ("Quantity Required", quantity),
        ("Markup Percentage", f"{markup_pct}%"),
        ("", ""),
        ("PRICING STATISTICS (Excluding Surplus)", ""),
    ]

    for row_idx, (label, value) in enumerate(info_rows, 1):
        label_cell = ws2.cell(row=row_idx, column=1, value=label)
        label_cell.font = Font(bold=True)
        label_cell.border = THIN_BORDER
        val_cell = ws2.cell(row=row_idx, column=2, value=value)
        val_cell.border = THIN_BORDER

    # Statistics table
    stats_start = len(info_rows) + 1
    stat_headers = ["Metric", "Unit Price", f"Total ({quantity} EA)", f"With {markup_pct}% Markup (Unit)", f"With {markup_pct}% Markup (Total)"]
    for col, h in enumerate(stat_headers, 1):
        ws2.cell(row=stats_start, column=col, value=h)
    apply_header_style(ws2, stats_start, len(stat_headers))

    stats_data = [
        ("Most Recent Price", most_recent_price),
        ("Most Common Price", most_common_price),
        ("Average Price", avg_price),
        ("Median Price", median_price),
        ("Lowest Price", min(prices)),
        ("Highest Price", max(prices)),
    ]

    for row_idx, (label, price) in enumerate(stats_data, stats_start + 1):
        ws2.cell(row=row_idx, column=1, value=label).border = THIN_BORDER

        unit_cell = ws2.cell(row=row_idx, column=2, value=price)
        unit_cell.number_format = CURRENCY_FORMAT
        unit_cell.border = THIN_BORDER

        total_cell = ws2.cell(row=row_idx, column=3, value=price * quantity)
        total_cell.number_format = CURRENCY_FORMAT
        total_cell.border = THIN_BORDER

        markup_unit = ws2.cell(row=row_idx, column=4, value=price * markup_multiplier)
        markup_unit.number_format = CURRENCY_FORMAT
        markup_unit.border = THIN_BORDER

        markup_total = ws2.cell(row=row_idx, column=5, value=price * markup_multiplier * quantity)
        markup_total.number_format = CURRENCY_FORMAT
        markup_total.border = THIN_BORDER

        # Highlight most recent and most common rows
        if label in ("Most Recent Price", "Most Common Price"):
            for col in range(1, len(stat_headers) + 1):
                ws2.cell(row=row_idx, column=col).fill = HIGHLIGHT_FILL

    auto_column_width(ws2)

    # ─── Sheet 3: Bid Recommendation ───
    ws3 = wb.create_sheet("Bid Recommendation")

    bid_rows = [
        ("RECOMMENDED BID PRICING", "", ""),
        ("", "", ""),
        ("Based on Most Recent Price", "", ""),
        ("Base Unit Price", most_recent_price, ""),
        ("Markup", f"{markup_pct}%", ""),
        ("Bid Unit Price", most_recent_price * markup_multiplier, ""),
        ("Quantity", quantity, ""),
        ("Total Bid Value", most_recent_price * markup_multiplier * quantity, ""),
        ("", "", ""),
        ("Based on Most Common Price", "", ""),
        ("Base Unit Price", most_common_price, ""),
        ("Markup", f"{markup_pct}%", ""),
        ("Bid Unit Price", most_common_price * markup_multiplier, ""),
        ("Quantity", quantity, ""),
        ("Total Bid Value", most_common_price * markup_multiplier * quantity, ""),
        ("", "", ""),
        ("NOTES", "", ""),
        ("Surplus entries excluded from analysis", "", ""),
        (f"Total non-surplus history entries: {len(non_surplus)}", "", ""),
        (f"Date range: {format_award_date(non_surplus[-1]['award_date'])} to {format_award_date(non_surplus[0]['award_date'])}", "", ""),
    ]

    for row_idx, (label, value, _) in enumerate(bid_rows, 1):
        label_cell = ws3.cell(row=row_idx, column=1, value=label)
        label_cell.border = THIN_BORDER
        if label in ("RECOMMENDED BID PRICING", "Based on Most Recent Price", "Based on Most Common Price", "NOTES"):
            label_cell.font = Font(bold=True, size=12)

        val_cell = ws3.cell(row=row_idx, column=2, value=value)
        val_cell.border = THIN_BORDER
        if isinstance(value, float):
            val_cell.number_format = CURRENCY_FORMAT
        if label in ("Total Bid Value", "Bid Unit Price"):
            val_cell.font = Font(bold=True, color="2F5496", size=12)
            val_cell.fill = HIGHLIGHT_FILL

    auto_column_width(ws3)

    # Save
    wb.save(output_path)
    print(f"Excel file generated: {output_path}")

    # Also output summary JSON to stderr for the pipeline
    summary = {
        "most_recent_price": round(most_recent_price, 5),
        "most_common_price": round(most_common_price, 5),
        "average_price": round(avg_price, 5),
        "median_price": round(median_price, 5),
        "lowest_price": round(min(prices), 5),
        "highest_price": round(max(prices), 5),
        "bid_unit_from_recent": round(most_recent_price * markup_multiplier, 2),
        "bid_total_from_recent": round(most_recent_price * markup_multiplier * quantity, 2),
        "bid_unit_from_common": round(most_common_price * markup_multiplier, 2),
        "bid_total_from_common": round(most_common_price * markup_multiplier * quantity, 2),
        "non_surplus_entries": len(non_surplus),
        "surplus_entries_excluded": len(procurement_history) - len(non_surplus),
        "price_trend": "INCREASING" if prices[0] > prices[-1] else "DECREASING" if prices[0] < prices[-1] else "STABLE",
    }
    print(json.dumps(summary, indent=2), file=sys.stderr)


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 generate_excel.py <output_path> [input_json_path]", file=sys.stderr)
        print("  Reads pricing JSON from stdin or from input_json_path", file=sys.stderr)
        sys.exit(1)

    output_path = sys.argv[1]

    if len(sys.argv) > 2:
        with open(sys.argv[2]) as f:
            data = json.load(f)
    else:
        data = json.load(sys.stdin)

    generate_pricing_excel(data, output_path)


if __name__ == "__main__":
    main()
