"""Shared fixtures for the gov-contracts test suite."""

import sys
from pathlib import Path

import pytest

# Add scripts directory to Python path so tests can import directly
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))


@pytest.fixture
def solicitation_header_text():
    """Realistic SF-18 page 1 text with all header fields."""
    return (
        "1. REQUEST NO.\n"
        "SPE7L426T2872\n"
        "2. DATE ISSUED\n"
        "2024 June 15\n"
        "3. REQUISITION/PURCHASE REQUEST NO.\n"
        "0123456789\n"
        "DO-C9\n"
        "FOB DESTINATION\n"
        "45 DAYS ADO\n"
        "5. ISSUED BY\n"
        "DLA Aviation\n"
        "Philadelphia PA 19111\n"
        "Name: Jane Doe Buyer Code: S0512A Tel: 215-737-3456\n"
        "Email: jane.doe@dla.mil\n"
        "BEFORE CLOSE OF BUSINESS (Date)\n"
        "2024 July 15\n"
    )


@pytest.fixture
def solicitation_full_text():
    """Multi-page solicitation text with Section A, Section B, and procurement history."""
    return (
        "NORTH AMERICAN INDUSTRY CLASSIFICATION SYSTEM 335931\n"
        "Service-Disabled Veteran-Owned Small Business\n"
        "The Non-Manufacturer rule is not waived for this acquisition.\n"
        "Nonmanufacturer Rule applies.\n"
        "DIBBS\n"
        "Berry Amendment applies to this acquisition.\n"
        "BUY AMERICAN ACT applies.\n"
        "SAE AS9100\n"
        "Items offered may not include parts or supplies made using the additive manufacturing process.\n"
        "Fast Pay does not apply to this acquisition.\n"
        "CMMC Level 2 is required.\n"
        "\n"
        "NSN/MATERIAL:5961014739028\n"
        "ITEM DESCRIPTION\n"
        "FUSE,CARTRIDGE\n"
        "RA001: First requirement code description\n"
        "RB002: Second requirement code description\n"
        "RA001: Duplicate of first requirement\n"
        "CLIN PR PRLI UI QUANTITY\n"
        "0001 1234567890 001 EA 50.0\n"
        "DELIVERY (IN DAYS):45\n"
        "DELIVER FOB: DESTINATION\n"
        "INSPECTION POINT: DESTINATION\n"
        "ACCEPTANCE POINT: DESTINATION\n"
        "ACME DEFENSE INC ABC12 P/N 123-456-789\n"
        "BETA ELECTRONICS DEF34 P/N 987-654-321\n"
        "SECTION B REFERENCE X1234 P/N REF01\n"
        "EXPORT CONTROL WARNING\n"
        "CRITICAL SAFETY ITEM\n"
        "JCP certification is required for this item\n"
        "DOES NOT HAVE A SHELF LIFE REQUIREMENT\n"
        "PKGING DATA - MIL-STD-2073-1E\n"
        "MIL-STD-129\n"
        "PARCEL POST ADDRESS:\n"
        "SW1234\n"
        "123 WAREHOUSE RD\n"
        "RICHMOND VA 23297\n"
        "FOR TRANSPORTATION\n"
        "Need Ship Date:12/01/2024\n"
        "Original Required Delivery Date:01/15/2025\n"
        "First Destination Transportation\n"
        "\n"
        "Procurement History for NSN 5961014739028\n"
        "CAGE Contract Quantity UnitCost Date Surplus\n"
        "ABC12 SPE7L424D1234 100 25.50 20230615 N\n"
        "DEF34 SPE7L424D5678 200 30.00 20230101 N\n"
        "GHI56 SPE7L424D9012 50 45.00 20220601 Y\n"
        "This solicitation is issued as a Request for Quotation.\n"
    )


@pytest.fixture
def solicitation_full_text_nmr_waived(solicitation_full_text):
    """Variant with NMR waived — Non-Manufacturer rule IS waived."""
    return (
        solicitation_full_text.replace(
            "The Non-Manufacturer rule is not waived",
            "The Non-Manufacturer rule is waived",
        )
        + "NMR Waived\n"
    )


@pytest.fixture
def capability_text():
    """Sample capability statement text with company info and certifications."""
    return (
        "BLS Defense Solutions\n"
        "---\n"
        "John Smith, CEO\n"
        "+786-555-1234\n"
        "+786-555-5678\n"
        "www.blsdefense.com\n"
        "info@blsdefense.com\n"
        "1234 Main Ave Suite 200 Miami FL 33101\n"
        "\n"
        "Certifications\n"
        "SDVOSB\n"
        "CMMC Level 2\n"
        "\n"
        "NAICS 335931 and 541512\n"
        "\n"
        "UNSPSC 42131602\n"
        "\n"
        "Differentiators\n"
        "Full-service defense supply chain solutions with rapid delivery\n"
        "Veteran-owned commitment to excellence and mission readiness\n"
        "\n"
        "Core Competencies\n"
        "Government Supply Chain Management and Distribution\n"
        "Defense Parts Sourcing and Technical Procurement Support\n"
        "Quality Assurance and Compliance Management Services\n"
        "\n"
        "Past Performance\n"
        "Defense Logistics Agency Parts Supply\n"
        "Overview: Provided critical parts to DLA Aviation\n"
        "Capabilities Demonstrated: Rapid sourcing and delivery of NSN-tracked items\n"
        "Achievements: 98% on-time delivery rate over 24-month period\n"
        "\n"
        "Services List\n"
        "Defense Parts Sourcing\n"
        "Supply Chain Management\n"
        "Technical Procurement\n"
    )


@pytest.fixture
def pricing_data():
    """Dict matching generate_excel.py input format."""
    return {
        "procurement_history": [
            {"cage_code": "A1234", "contract_number": "SPE7L424D0001", "quantity": 100, "unit_cost": 100.0, "award_date": "20240101", "surplus_material": False},
            {"cage_code": "B5678", "contract_number": "SPE7L424D0002", "quantity": 200, "unit_cost": 80.0, "award_date": "20230601", "surplus_material": False},
            {"cage_code": "C9012", "contract_number": "SPE7L424D0003", "quantity": 150, "unit_cost": 60.0, "award_date": "20230101", "surplus_material": False},
            {"cage_code": "D3456", "contract_number": "SPE7L424D0004", "quantity": 300, "unit_cost": 60.0, "award_date": "20220601", "surplus_material": False},
            {"cage_code": "E7890", "contract_number": "SPE7L424D0005", "quantity": 50, "unit_cost": 50.0, "award_date": "20220101", "surplus_material": False},
            {"cage_code": "F1111", "contract_number": "SPE7L424D0006", "quantity": 75, "unit_cost": 99.0, "award_date": "20210601", "surplus_material": True},
        ],
        "solicitation": {
            "solicitation_number": "SPE7L426T2872",
            "nsn": "5961014739028",
            "item_description": "FUSE,CARTRIDGE",
            "quantity": 100,
        },
        "markup_percentage": 12.0,
    }


@pytest.fixture
def quote_data():
    """Dict matching generate_quote_docx.py input format."""
    return {
        "bls_company": {
            "name": "BLS Defense Solutions",
            "address": "1234 Main Ave, Miami FL 33101",
            "phone": "+786-555-1234",
            "email": "info@blsdefense.com",
            "website": "www.blsdefense.com",
            "certifications": ["SDVOSB"],
            "ceo": "John Smith",
        },
        "solicitation": {
            "header": {
                "solicitation_number": "SPE7L426T2872",
                "buyer_name": "Jane Doe",
                "issuing_office": "DLA Aviation",
                "buyer_email": "jane.doe@dla.mil",
                "buyer_phone": "215-737-3456",
            },
            "section_a": {
                "set_aside_type": "SDVOSB",
                "naics_code": "335931",
                "berry_amendment": True,
                "buy_american": True,
            },
            "section_b": {
                "nsn": "5961014739028",
                "clin": "0001",
                "item_description": "FUSE,CARTRIDGE",
                "quantity": 100,
            },
        },
        "manufacturer": {
            "name": "Acme Defense Inc",
            "cage_code": "ABC12",
            "part_number": "123-456-789",
            "contact_name": "Bob Johnson",
            "lead_time": "30 days",
            "domestic_manufacture": True,
            "ships_from": "Richmond, VA",
        },
        "pricing": {
            "bid_unit_price": 44.80,
            "extended_price": 4480.00,
            "quantity": 100,
            "base_unit_price": 40.00,
            "markup_percentage": 12.0,
            "markup_amount": 4.80,
        },
        "compliance": {
            "berry_amendment": True,
            "buy_american": True,
            "cmmc_status": "In Progress",
            "additive_manufacturing_prohibited": False,
            "overall_status": "COMPLIANT",
        },
        "quote_metadata": {
            "quote_reference": "BLS-2024-001",
            "quote_date": "2024-06-15",
            "valid_until": "2024-07-15",
        },
    }
