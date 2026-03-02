"""Tests for scripts/generate_quote_docx.py — 7 tests."""

import copy

from docx import Document

from generate_quote_docx import format_currency, generate_quote_docx


def _extract_all_text(doc_path):
    """Helper: extract all text from a DOCX file (paragraphs + table cells)."""
    doc = Document(doc_path)
    parts = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                parts.append(cell.text)
    return "\n".join(parts)


# ─── format_currency ────────────────────────────────────────────────────────


def test_format_currency():
    assert format_currency(1234.5) == "$1,234.50"
    assert format_currency(0) == "$0.00"
    assert format_currency(99.999) == "$100.00"


# ─── generate_quote_docx ────────────────────────────────────────────────────


def test_docx_creates_file(tmp_path, quote_data):
    out = tmp_path / "quote.docx"
    generate_quote_docx(quote_data, str(out))
    assert out.exists()


def test_docx_contains_quotation_title(tmp_path, quote_data):
    out = tmp_path / "quote.docx"
    generate_quote_docx(quote_data, str(out))
    text = _extract_all_text(str(out))
    assert "QUOTATION" in text


def test_docx_contains_company_name(tmp_path, quote_data):
    out = tmp_path / "quote.docx"
    generate_quote_docx(quote_data, str(out))
    text = _extract_all_text(str(out))
    assert "BLS Defense Solutions" in text


def test_docx_contains_far_statement(tmp_path, quote_data):
    out = tmp_path / "quote.docx"
    generate_quote_docx(quote_data, str(out))
    text = _extract_all_text(str(out))
    assert "FAR 19.505" in text


def test_docx_pricing_values(tmp_path, quote_data):
    out = tmp_path / "quote.docx"
    generate_quote_docx(quote_data, str(out))
    text = _extract_all_text(str(out))
    assert "$44.80" in text  # bid_unit_price
    assert "$4,480.00" in text  # extended_price


def test_docx_conditional_berry_amendment(tmp_path, quote_data):
    # Berry Amendment should appear when section_a.berry_amendment is True
    out_with = tmp_path / "with_berry.docx"
    generate_quote_docx(quote_data, str(out_with))
    text_with = _extract_all_text(str(out_with))
    assert "Berry Amendment" in text_with

    # Berry Amendment should NOT appear when section_a.berry_amendment is False
    data_no_berry = copy.deepcopy(quote_data)
    data_no_berry["solicitation"]["section_a"]["berry_amendment"] = False
    out_without = tmp_path / "without_berry.docx"
    generate_quote_docx(data_no_berry, str(out_without))
    text_without = _extract_all_text(str(out_without))
    assert "Berry Amendment" not in text_without
