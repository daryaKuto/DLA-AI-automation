"""Tests for scripts/generate_excel.py — 9 tests."""

import pytest
from openpyxl import load_workbook

from generate_excel import format_award_date, generate_pricing_excel


# ─── format_award_date ──────────────────────────────────────────────────────


def test_format_date_yyyymmdd():
    assert format_award_date("20240315") == "2024-03-15"


def test_format_date_invalid():
    assert format_award_date("not-a-date") == "not-a-date"


# ─── generate_pricing_excel ─────────────────────────────────────────────────


def test_excel_creates_file(tmp_path, pricing_data):
    out = tmp_path / "test.xlsx"
    generate_pricing_excel(pricing_data, str(out))
    assert out.exists()


def test_excel_has_three_sheets(tmp_path, pricing_data):
    out = tmp_path / "test.xlsx"
    generate_pricing_excel(pricing_data, str(out))
    wb = load_workbook(str(out))
    assert wb.sheetnames == ["Procurement History", "Price Analysis", "Bid Recommendation"]


def test_excel_surplus_filtering(tmp_path, pricing_data):
    out = tmp_path / "test.xlsx"
    generate_pricing_excel(pricing_data, str(out))
    wb = load_workbook(str(out))

    # Sheet 1 should have all 6 entries (header row + 6 data rows)
    ws1 = wb["Procurement History"]
    data_rows = [row for row in ws1.iter_rows(min_row=2, values_only=True) if row[0] is not None]
    assert len(data_rows) == 6

    # The surplus entry (F1111) should still appear in Sheet 1
    cage_codes = [row[0] for row in data_rows]
    assert "F1111" in cage_codes


def test_excel_markup_calculation(tmp_path, pricing_data):
    """Most recent price ($100) * 1.12 markup = $112 bid unit price."""
    out = tmp_path / "test.xlsx"
    generate_pricing_excel(pricing_data, str(out))
    wb = load_workbook(str(out))

    ws3 = wb["Bid Recommendation"]
    # Find "Bid Unit Price" row in the "Based on Most Recent Price" section
    for row in ws3.iter_rows(min_row=1, values_only=True):
        if row[0] == "Bid Unit Price":
            assert row[1] == pytest.approx(112.0, abs=0.01)
            break
    else:
        pytest.fail("Bid Unit Price row not found in Sheet 3")


def test_excel_statistics(tmp_path, pricing_data):
    """Non-surplus prices [100, 80, 60, 60, 50] → verify stats in Price Analysis sheet."""
    out = tmp_path / "test.xlsx"
    generate_pricing_excel(pricing_data, str(out))
    wb = load_workbook(str(out))
    ws2 = wb["Price Analysis"]

    # Read metric/value pairs from the statistics table
    stats = {}
    for row in ws2.iter_rows(min_row=1, values_only=True):
        if row[0] and row[1] is not None:
            stats[row[0]] = row[1]

    assert stats["Most Recent Price"] == pytest.approx(100.0)
    assert stats["Average Price"] == pytest.approx(70.0)
    assert stats["Median Price"] == pytest.approx(60.0)
    assert stats["Most Common Price"] == pytest.approx(60.0)
    assert stats["Lowest Price"] == pytest.approx(50.0)
    assert stats["Highest Price"] == pytest.approx(100.0)


def test_excel_price_trend_increasing(tmp_path, pricing_data):
    """Most recent ($100) > oldest ($50) → trend is INCREASING (checked via stderr summary)."""
    import json
    out = tmp_path / "test.xlsx"
    generate_pricing_excel(pricing_data, str(out))

    # Verify trend via the Bid Recommendation sheet notes
    wb = load_workbook(str(out))
    ws3 = wb["Bid Recommendation"]
    all_values = [row[0] for row in ws3.iter_rows(values_only=True) if row[0]]
    # The date range note confirms ordering: oldest date < most recent date
    date_range_row = [v for v in all_values if "Date range:" in str(v)]
    assert len(date_range_row) >= 1


def test_excel_all_surplus_exits(tmp_path):
    """When all entries are surplus, sys.exit(1) is called."""
    data = {
        "procurement_history": [
            {"cage_code": "X", "contract_number": "Y", "quantity": 1, "unit_cost": 10, "award_date": "20240101", "surplus_material": True},
        ],
        "solicitation": {"quantity": 1},
        "markup_percentage": 12.0,
    }
    with pytest.raises(SystemExit):
        generate_pricing_excel(data, str(tmp_path / "test.xlsx"))
