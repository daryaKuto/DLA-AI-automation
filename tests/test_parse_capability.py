"""Tests for scripts/parse_capability.py — 10 tests."""

import pytest

from parse_capability import (
    extract_certifications,
    extract_company_info,
    extract_core_competencies,
    extract_naics_codes,
    extract_past_performance,
    extract_unspsc_codes,
)


# ─── extract_company_info ───────────────────────────────────────────────────


def test_company_name_from_first_line(capability_text):
    info = extract_company_info(capability_text)
    assert info["name"] == "BLS Defense Solutions"


def test_ceo_extraction(capability_text):
    info = extract_company_info(capability_text)
    assert info["ceo"] == "John Smith"


def test_contact_info(capability_text):
    info = extract_company_info(capability_text)
    assert info["phone"] == "+786-555-1234"
    assert info["email"] == "info@blsdefense.com"
    assert info["website"] == "www.blsdefense.com"
    assert "1234 Main Ave" in info["address"]
    assert "33101" in info["address"]


# ─── extract_certifications ─────────────────────────────────────────────────


def test_certifications_found(capability_text):
    certs = extract_certifications(capability_text)
    cert_names = [c["name"] for c in certs]
    assert "SDVOSB" in cert_names
    assert "CMMC" in cert_names
    sdvosb = next(c for c in certs if c["name"] == "SDVOSB")
    assert sdvosb["full_name"] == "Service-Disabled Veteran-Owned Small Business"
    assert sdvosb["issuer"] == "SBA"


@pytest.mark.parametrize(
    "keyword,expected_name,expected_issuer",
    [
        ("SDVOSB certified vendor", "SDVOSB", "SBA"),
        ("SBEDVBE program participant", "SBEDVBE", "State"),
        ("8(a) certified small business", "8(a)", "SBA"),
        ("HUBZone qualified", "HUBZone", "SBA"),
        ("WOSB registered firm", "WOSB", "SBA"),
        ("EDWOSB designated", "EDWOSB", "SBA"),
        ("ISO 9001 compliant", "ISO 9001", "ISO"),
        ("AS9100 aerospace certified", "AS9100", "SAE"),
        ("AS9120 distributor quality", "AS9120", "SAE"),
        ("CMMC Level 2 assessed", "CMMC", "DoD"),
    ],
)
def test_all_cert_patterns(keyword, expected_name, expected_issuer):
    certs = extract_certifications(keyword)
    assert any(c["name"] == expected_name and c["issuer"] == expected_issuer for c in certs)


def test_no_certifications():
    certs = extract_certifications("This company has no relevant certifications listed.")
    assert certs == []


# ─── extract_naics_codes / extract_unspsc_codes ─────────────────────────────


def test_naics_extracts_6_digit(capability_text):
    result = extract_naics_codes(capability_text)
    assert "335931" in result["all_codes"]
    assert "541512" in result["all_codes"]
    # 8-digit UNSPSC code should not be captured as NAICS
    assert all(len(c) == 6 for c in result["all_codes"])


def test_unspsc_extracts_8_digit(capability_text):
    result = extract_unspsc_codes(capability_text)
    assert "42131602" in result["all_codes"]


# ─── Section extraction ─────────────────────────────────────────────────────


def test_core_competencies_extraction(capability_text):
    competencies = extract_core_competencies(capability_text)
    assert len(competencies) >= 3
    assert any("Supply Chain" in c for c in competencies)
    assert any("Procurement" in c for c in competencies)


def test_past_performance_extraction(capability_text):
    performances = extract_past_performance(capability_text)
    assert len(performances) >= 1
    entry = performances[0]
    assert entry["title"] == "Defense Logistics Agency Parts Supply"
    assert "DLA Aviation" in entry["overview"]
    assert "NSN-tracked" in entry["capabilities_demonstrated"]
    assert "98%" in entry["achievements"]
