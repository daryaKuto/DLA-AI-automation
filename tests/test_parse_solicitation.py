"""Tests for scripts/parse_solicitation.py — 14 tests."""

from parse_solicitation import (
    parse_page1_header,
    parse_procurement_history,
    parse_section_a,
    parse_section_b,
)


# ─── parse_page1_header ─────────────────────────────────────────────────────


def test_header_parses_solicitation_number(solicitation_header_text):
    header = parse_page1_header(solicitation_header_text)
    assert header["solicitation_number"] == "SPE7L426T2872"


def test_header_parses_buyer_info(solicitation_header_text):
    header = parse_page1_header(solicitation_header_text)
    assert header["buyer_name"] == "Jane Doe"
    assert header["buyer_code"] == "S0512A"
    assert header["buyer_phone"] == "215-737-3456"
    assert header["buyer_email"] == "jane.doe@dla.mil"


def test_header_parses_dates(solicitation_header_text):
    header = parse_page1_header(solicitation_header_text)
    assert header["date_issued"] == "2024 June 15"
    assert header["submission_due_date"] == "2024 July 15"


def test_header_missing_fields_returns_sparse_dict():
    header = parse_page1_header("")
    assert header == {}


# ─── parse_section_a ────────────────────────────────────────────────────────


def test_section_a_detects_sdvosb_set_aside(solicitation_full_text):
    section_a = parse_section_a(solicitation_full_text)
    assert section_a["set_aside_type"] == "SDVOSB"


def test_section_a_nmr_waived(solicitation_full_text_nmr_waived):
    section_a = parse_section_a(solicitation_full_text_nmr_waived)
    assert section_a["non_manufacturer_rule_waived"] is True
    assert section_a["bid_advantage_nmr_waived"] is True


def test_section_a_nmr_not_waived(solicitation_full_text):
    section_a = parse_section_a(solicitation_full_text)
    assert section_a["non_manufacturer_rule_waived"] is False
    assert "bid_advantage_nmr_waived" not in section_a


def test_section_a_compliance_flags(solicitation_full_text):
    section_a = parse_section_a(solicitation_full_text)
    assert section_a["berry_amendment"] is True
    assert section_a["buy_american"] is True
    assert section_a["additive_manufacturing_prohibited"] is True


# ─── parse_section_b ────────────────────────────────────────────────────────


def test_section_b_parses_nsn_and_clin(solicitation_full_text):
    section_b = parse_section_b(solicitation_full_text)
    assert section_b["nsn"] == "5961014739028"
    assert section_b["clin"] == "0001"
    assert section_b["quantity"] == 50
    assert section_b["unit_of_issue"] == "EA"


def test_section_b_extracts_manufacturers(solicitation_full_text):
    section_b = parse_section_b(solicitation_full_text)
    mfrs = section_b["approved_manufacturers"]
    names = [m["name"] for m in mfrs]
    assert "ACME DEFENSE INC" in names
    assert "BETA ELECTRONICS" in names
    # Boilerplate line with "SECTION" should be filtered out
    assert all("SECTION" not in m["name"] for m in mfrs)
    # Verify CAGE codes and part numbers
    acme = next(m for m in mfrs if "ACME" in m["name"])
    assert acme["cage_code"] == "ABC12"
    assert acme["part_number"] == "123-456-789"


def test_section_b_requirement_codes_deduped(solicitation_full_text):
    section_b = parse_section_b(solicitation_full_text)
    codes = section_b["requirement_codes"]
    assert codes == ["RA001", "RB002"]  # RA001 appears once despite duplicate in text


# ─── parse_procurement_history ───────────────────────────────────────────────


def test_procurement_history_basic(solicitation_full_text):
    history = parse_procurement_history(solicitation_full_text)
    assert len(history) == 3
    assert history[0]["cage_code"] == "ABC12"
    assert history[0]["contract_number"] == "SPE7L424D1234"
    assert history[0]["quantity"] == 100.0
    assert history[0]["unit_cost"] == 25.50
    assert history[0]["award_date"] == "20230615"


def test_procurement_history_surplus_flag(solicitation_full_text):
    history = parse_procurement_history(solicitation_full_text)
    assert history[0]["surplus_material"] is False  # "N"
    assert history[2]["surplus_material"] is True  # "Y"


def test_procurement_history_skips_malformed():
    text = (
        "Procurement History for NSN 1234567890\n"
        "CAGE Contract Quantity UnitCost Date Surplus\n"
        "short line\n"
        "ABC12 SPE7L424D1234 100 not_a_number 20230615 N\n"
        "DEF34 SPE7L424D5678 200 30.00 20230101 N\n"
        "XY too few\n"
        "This solicitation ends here.\n"
    )
    history = parse_procurement_history(text)
    assert len(history) == 1
    assert history[0]["cage_code"] == "DEF34"
    assert history[0]["unit_cost"] == 30.00
