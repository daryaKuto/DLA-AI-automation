#!/usr/bin/env python3
"""
Extract structured data from DLA solicitation PDFs (SF-18 format).
Outputs JSON to stdout for consumption by Claude Code subagents.

Usage: python3 scripts/parse_solicitation.py solicitations/SPE4A626T849Z.PDF
"""

import json
import re
import sys
from pathlib import Path

import pdfplumber


def extract_all_text(pdf_path: str) -> dict:
    """Extract text and tables from each page of the PDF."""
    pages = []
    all_text = ""

    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text() or ""
            tables = page.extract_tables() or []
            pages.append({
                "page_number": i + 1,
                "text": text,
                "tables": tables,
            })
            all_text += text + "\n"

    return {"pages": pages, "full_text": all_text}


def parse_page1_header(text: str) -> dict:
    """Parse SF-18 Page 1 header fields."""
    header = {}

    # Solicitation number
    m = re.search(r"1\.\s*REQUEST NO\..*?\n(SPE[\w-]+)", text)
    if m:
        header["solicitation_number"] = m.group(1).strip()

    # Date issued
    m = re.search(r"2\.\s*DATE ISSUED.*?\n.*?(20\d{2}\s+\w+\s+\d{1,2})", text)
    if m:
        header["date_issued"] = m.group(1).strip()

    # Requisition number
    m = re.search(r"3\.\s*REQUISITION.*?\n.*?(\d{10})", text)
    if m:
        header["requisition_number"] = m.group(1).strip()

    # Priority rating
    m = re.search(r"DO-[A-Z]\d+", text)
    if m:
        header["priority_rating"] = m.group(0)

    # Issuing office
    m = re.search(r"5\.\s*ISSUED BY\s*\n(.*?)(?=Name:)", text, re.DOTALL)
    if m:
        lines = [l.strip() for l in m.group(1).strip().split("\n") if l.strip() and "DELIVER" not in l and "DELIVERY" not in l and "FOB" not in l and "OTHER" not in l and "DAYS" not in l]
        header["issuing_office"] = " ".join(lines)

    # Delivery days
    m = re.search(r"(\d+)\s*DAYS\s*ADO", text)
    if m:
        header["delivery_days"] = int(m.group(1))

    # FOB
    if "FOB DESTINATION" in text:
        header["fob"] = "DESTINATION"
    elif "FOB ORIGIN" in text:
        header["fob"] = "ORIGIN"

    # Buyer info
    m = re.search(r"Name:\s*(.+?)\s+Buyer Code:\s*(\S+)\s+Tel:\s*([\d-]+)", text)
    if m:
        header["buyer_name"] = m.group(1).strip()
        header["buyer_code"] = m.group(2).strip()
        header["buyer_phone"] = m.group(3).strip()

    m = re.search(r"Email:\s*(\S+@\S+)", text)
    if m:
        header["buyer_email"] = m.group(1).strip()

    # Due date
    m = re.search(r"BEFORE CLOSE OF BUSINESS \(Date\).*?\n(20\d{2}\s+\w+\s+\d{1,2})", text, re.DOTALL)
    if m:
        header["submission_due_date"] = m.group(1).strip()

    return header


def parse_section_a(full_text: str) -> dict:
    """Parse Section A for set-aside, NAICS, compliance info."""
    section_a = {}

    # Set-aside type
    if "Service-Disabled Veteran-Owned Small Business" in full_text or "SDVOSB" in full_text:
        section_a["set_aside_type"] = "SDVOSB"
    elif "HUBZone" in full_text:
        section_a["set_aside_type"] = "HUBZone"
    elif "8(a)" in full_text:
        section_a["set_aside_type"] = "8(a)"
    elif "SMALL BUSINESS SET-ASIDE" in full_text:
        section_a["set_aside_type"] = "Small Business"

    # NAICS
    m = re.search(r"CLASSIFICATION SYSTEM\s+(\d{6})", full_text)
    if m:
        section_a["naics_code"] = m.group(1)

    # Non-manufacturer rule — detect waiver status precisely
    # "The Non-Manufacturer rule is waived" (without "not") = waiver granted = easier to bid
    # "The Non-Manufacturer rule is not waived" = standard NMR applies
    # Also check for "NMR Waived" in set-aside cascade instructions
    has_not_waived = bool(re.search(r"Non-Manufacturer rule is not waived", full_text, re.IGNORECASE))
    has_waived = bool(re.search(r"Non-Manufacturer rule is waived", full_text, re.IGNORECASE)) and not has_not_waived
    has_nmr_waived = bool(re.search(r"NMR Waived", full_text, re.IGNORECASE))

    section_a["non_manufacturer_rule_waived"] = has_waived or has_nmr_waived
    section_a["non_manufacturer_rule_applies"] = "Nonmanufacturer Rule" in full_text or "Non-Manufacturer" in full_text

    # BID ADVANTAGE: When NMR is waived, BLS doesn't need to source from a small business
    # manufacturer — can source from ANY manufacturer. This is a significant advantage.
    if has_waived or has_nmr_waived:
        section_a["bid_advantage_nmr_waived"] = True
        section_a["bid_advantage_note"] = (
            "NMR WAIVED: The Non-Manufacturer Rule is waived for this solicitation. "
            "BLS can source from ANY manufacturer (large or small business) and still "
            "qualify as the small business prime. This significantly expands sourcing "
            "options and makes this solicitation easier to bid."
        )

    # Submission method
    if "DIBBS" in full_text:
        section_a["submission_method"] = "DIBBS (https://www.dibbs.bsm.dla.mil)"

    # Berry Amendment
    section_a["berry_amendment"] = "Berry Amendment" in full_text

    # Buy American
    section_a["buy_american"] = "BUY AMERICAN" in full_text or "Buy American" in full_text

    # Quality system
    if "SAE AS9100" in full_text:
        section_a["quality_system"] = "SAE AS9100"

    # Additive manufacturing
    section_a["additive_manufacturing_prohibited"] = "may not include parts or supplies made using the additive" in full_text

    # Fast pay
    section_a["fast_pay"] = "Fast Pay does not apply" not in full_text

    return section_a


def parse_procurement_history(full_text: str) -> list:
    """Extract procurement history table entries."""
    history = []

    # Find the procurement history section
    m = re.search(r"Procurement History for NSN.*?\n(?:CAGE.*?\n)?(.*?)(?:This solicitation|CONTINUED ON NEXT PAGE|\n---)", full_text, re.DOTALL)
    if not m:
        return history

    block = m.group(1).strip()
    # Each line: CAGE Contract Quantity UnitCost Date SurplusMaterial
    for line in block.split("\n"):
        line = line.strip()
        if not line or line.startswith(".") or line.startswith("CAGE"):
            continue
        parts = line.split()
        if len(parts) >= 6:
            try:
                entry = {
                    "cage_code": parts[0],
                    "contract_number": parts[1],
                    "quantity": float(parts[2]),
                    "unit_cost": float(parts[3]),
                    "award_date": parts[4],
                    "surplus_material": parts[5] == "Y",
                }
                history.append(entry)
            except (ValueError, IndexError):
                continue

    return history


def parse_section_b(full_text: str) -> dict:
    """Parse Section B for NSN, item description, requirements, manufacturers."""
    section_b = {}

    # NSN
    m = re.search(r"NSN/MATERIAL:(\d+)", full_text)
    if m:
        section_b["nsn"] = m.group(1)

    # Item description
    m = re.search(r"ITEM DESCRIPTION\n(\S.*?)(?:\n[A-Z]{2}\d{3}:|\nRA001)", full_text, re.DOTALL)
    if m:
        lines = [l.strip() for l in m.group(1).strip().split("\n") if l.strip()]
        section_b["item_description"] = " / ".join(lines)

    # CLIN info
    m = re.search(r"CLIN\s+PR\s+PRLI\s+UI\s+QUANTITY.*?\n(\d+\s+\d+\s+\d+\s+\S+\s+[\d.]+)", full_text)
    if m:
        parts = m.group(1).split()
        if len(parts) >= 5:
            section_b["clin"] = parts[0]
            section_b["unit_of_issue"] = parts[3]
            section_b["quantity"] = int(float(parts[4]))

    # Delivery info
    m = re.search(r"DELIVERY \(IN DAYS\):(\d+)", full_text)
    if m:
        section_b["delivery_days"] = int(m.group(1))

    m = re.search(r"DELIVER FOB:\s*(\S+)", full_text)
    if m:
        section_b["deliver_fob"] = m.group(1)

    m = re.search(r"INSPECTION POINT:\s*(\S+)", full_text)
    if m:
        section_b["inspection_point"] = m.group(1)

    m = re.search(r"ACCEPTANCE POINT:\s*(\S+)", full_text)
    if m:
        section_b["acceptance_point"] = m.group(1)

    # Requirement codes
    req_codes = re.findall(r"(R[A-Z]\d{3}):", full_text)
    section_b["requirement_codes"] = list(dict.fromkeys(req_codes))  # dedupe preserving order

    # Critical safety item
    section_b["critical_safety_item"] = "CRITICAL SAFETY" in full_text.upper()

    # Export control
    section_b["export_controlled"] = "EXPORT CONTROL" in full_text.upper() or "RQ032" in full_text

    # JCP certification required
    section_b["jcp_certification_required"] = "JCP certification" in full_text

    # CMMC
    cmmc_levels = re.findall(r"CMMC.*?Level\s*(\d)", full_text)
    if cmmc_levels:
        section_b["cmmc_level"] = max(cmmc_levels)

    # Shelf life
    section_b["shelf_life_required"] = "DOES NOT HAVE A SHELF LIFE REQUIREMENT" not in full_text

    # Packaging
    m = re.search(r"PKGING DATA - (MIL-STD-[\w-]+)", full_text)
    if m:
        section_b["packaging_standard"] = m.group(1)

    # Marking
    section_b["marking_standard"] = "MIL-STD-129" if "MIL-STD-129" in full_text else None

    # Approved manufacturers
    manufacturers = []
    # Pattern: match each line with NAME CAGE(5chars) P/N PART_NUMBER
    # First find all lines that end with "CAGE P/N PART" pattern
    for match in re.finditer(r"^(.+?)\s+(\w{5})\s+P/N\s+(\S+)\s*$", full_text, re.MULTILINE):
        raw_name = match.group(1).strip()
        cage = match.group(2)
        pn = match.group(3)

        # The name might be just the last part of a longer line; extract the actual company name
        # by taking only the last line of multi-line captured text
        name_lines = raw_name.split("\n")
        name = name_lines[-1].strip()

        # Filter out boilerplate and non-manufacturer lines
        skip_words = ["SECTION", "CLAUSE", "DFARS", "CONTINUED", "REFERENCE", "DLA issues",
                       "EVALUATION", "INSPECTION", "CONTRACTING"]
        if any(skip in name.upper() for skip in skip_words):
            continue

        # Clean up: remove leading labels like "CRITICAL APPLICATION ITEM"
        name = re.sub(r"^(CRITICAL APPLICATION ITEM|CRITICAL SAFETY ITEM)\s*", "", name).strip()
        if not name or len(name) < 3:
            continue

        manufacturers.append({
            "name": name,
            "cage_code": cage,
            "part_number": pn,
        })
    section_b["approved_manufacturers"] = manufacturers

    # Delivery destination
    destination = {}
    m = re.search(r"PARCEL POST ADDRESS:\n(\w+)\n(.*?)(?=FOR TRANSPORTATION|FREIGHT)", full_text, re.DOTALL)
    if m:
        destination["dodaac"] = m.group(1).strip()
        addr_lines = [l.strip() for l in m.group(2).strip().split("\n") if l.strip()]
        destination["address_lines"] = addr_lines

    m = re.search(r"Need Ship Date:([\d/]+)", full_text)
    if m:
        destination["need_ship_date"] = m.group(1)

    m = re.search(r"Original Required Delivery Date:([\d/]+)", full_text)
    if m:
        destination["original_delivery_date"] = m.group(1)

    section_b["delivery_destination"] = destination

    # FDT program
    section_b["fdt_program"] = "First Destination Transportation" in full_text

    return section_b


def parse_solicitation(pdf_path: str) -> dict:
    """Main parser: extract all structured data from a DLA solicitation PDF."""
    data = extract_all_text(pdf_path)
    full_text = data["full_text"]
    page1_text = data["pages"][0]["text"] if data["pages"] else ""

    result = {
        "source_file": str(Path(pdf_path).name),
        "total_pages": len(data["pages"]),
        "header": parse_page1_header(page1_text),
        "section_a": parse_section_a(full_text),
        "section_b": parse_section_b(full_text),
        "procurement_history": parse_procurement_history(full_text),
        "raw_text_by_page": {
            p["page_number"]: p["text"] for p in data["pages"]
        },
    }

    return result


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 parse_solicitation.py <path_to_pdf>", file=sys.stderr)
        sys.exit(1)

    pdf_path = sys.argv[1]
    if not Path(pdf_path).exists():
        print(f"Error: File not found: {pdf_path}", file=sys.stderr)
        sys.exit(1)

    result = parse_solicitation(pdf_path)
    print(json.dumps(result, indent=2, default=str))


if __name__ == "__main__":
    main()
