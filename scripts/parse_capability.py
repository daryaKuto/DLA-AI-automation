#!/usr/bin/env python3
"""
Extract structured data from a capability statement PDF.
Outputs JSON to stdout for consumption by Claude Code subagents.

Works with any company's capability statement — extracts company info,
certifications, NAICS codes, and past performance dynamically from PDF text.

Usage: python3 scripts/parse_capability.py "capability statement/your-capability-statement.pdf"
"""

import json
import re
import sys
from pathlib import Path

import pdfplumber


def parse_capability_statement(pdf_path: str) -> dict:
    """Extract structured data from capability statement PDF."""
    with pdfplumber.open(pdf_path) as pdf:
        full_text = ""
        for page in pdf.pages:
            full_text += (page.extract_text() or "") + "\n"

    result = {
        "source_file": str(Path(pdf_path).name),
        "company": extract_company_info(full_text),
        "certifications": extract_certifications(full_text),
        "naics_codes": extract_naics_codes(full_text),
        "unspsc_codes": extract_unspsc_codes(full_text),
        "core_competencies": extract_core_competencies(full_text),
        "past_performance": extract_past_performance(full_text),
        "services": extract_services(full_text),
        "differentiators": extract_differentiators(full_text),
        "raw_text": full_text,
    }

    return result


def extract_company_info(text: str) -> dict:
    """Extract company information dynamically from PDF text."""
    info = {}

    # Try to extract company name from first few lines (usually prominent)
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    if lines:
        # First non-empty line is often the company name
        info["name"] = lines[0]

    # Look for CEO/President/Owner titles
    for pattern in [
        r"(\w[\w\s]+?),?\s*(?:CEO|Chief Executive|President|Owner)",
        r"(?:CEO|Chief Executive|President|Owner)[:\s]+(\w[\w\s]+?)(?:\n|,)",
    ]:
        m = re.search(pattern, text)
        if m:
            info["ceo"] = m.group(1).strip()
            break

    # Phone numbers
    phones = re.findall(r"\+[\d-]+", text)
    if phones:
        info["phone"] = phones[0]
    if len(phones) > 1:
        info["secondary_phone"] = phones[1]

    # Email
    m = re.search(r"[\w.]+@[\w.]+\.\w+", text)
    if m:
        info["email"] = m.group(0)

    # Website (look for common patterns)
    m = re.search(r"(?:www\.)?(\w+\.(?:com|net|org|solutions|gov|io|co))", text)
    if m:
        info["website"] = m.group(0)

    # Address — look for street address patterns
    m = re.search(r"(\d+\s+[\w\s]+(?:Ave|St|Blvd|Dr|Rd|Way|Ln|Ct|Pl)[\w\s,]*\d{5}(?:-\d{4})?)", text)
    if m:
        info["address"] = re.sub(r"\s+", " ", m.group(1)).strip()

    return info


def extract_certifications(text: str) -> list:
    """Extract certifications from the capability statement."""
    certs = []

    cert_patterns = [
        ("SDVOSB", "Service-Disabled Veteran-Owned Small Business", "SBA",
         [r"SDVOSB", r"Service.?Disabled Veteran"]),
        ("SBEDVBE", "Small Business Enterprise / Disabled Veteran Business Enterprise", "State",
         [r"SBEDVBE", r"Disabled Veteran Business Enterprise"]),
        ("8(a)", "8(a) Business Development Program", "SBA",
         [r"8\(a\)\s*(?:certified|program|participant)"]),
        ("HUBZone", "Historically Underutilized Business Zone", "SBA",
         [r"HUBZone"]),
        ("WOSB", "Women-Owned Small Business", "SBA",
         [r"WOSB", r"Women.?Owned Small Business"]),
        ("EDWOSB", "Economically Disadvantaged Women-Owned Small Business", "SBA",
         [r"EDWOSB"]),
        ("ISO 9001", "Quality Management System", "ISO",
         [r"ISO\s*9001"]),
        ("AS9100", "Aerospace Quality Management System", "SAE",
         [r"AS\s*9100"]),
        ("AS9120", "Aerospace Quality Management for Distributors", "SAE",
         [r"AS\s*9120"]),
        ("CMMC", "Cybersecurity Maturity Model Certification", "DoD",
         [r"CMMC"]),
    ]

    for name, full_name, issuer, patterns in cert_patterns:
        for pattern in patterns:
            if re.search(pattern, text, re.IGNORECASE):
                certs.append({
                    "name": name,
                    "full_name": full_name,
                    "issuer": issuer,
                })
                break

    return certs


def extract_naics_codes(text: str) -> dict:
    """Extract NAICS codes (6-digit numbers) from the text."""
    naics = {}

    # Extract all 6-digit numbers that could be NAICS codes
    all_codes = list(set(re.findall(r"\b(\d{6})\b", text)))
    naics["all_codes"] = sorted(all_codes)

    return naics


def extract_unspsc_codes(text: str) -> dict:
    """Extract UNSPSC codes (8-digit numbers) from the text."""
    # Extract all 8-digit numbers that could be UNSPSC codes
    all_codes = list(set(re.findall(r"\b(\d{8})\b", text)))
    return {"all_codes": sorted(all_codes)}


def extract_core_competencies(text: str) -> list:
    """Extract core competency areas."""
    competencies = []

    # Look for "Core Competencies" section
    m = re.search(r"Core Competencies\n(.*?)(?=Past Performance|NAICS|Services|Differentiator|\Z)", text, re.DOTALL)
    if m:
        block = m.group(1)
        # Extract subsection headers (lines that look like titles)
        for line in block.split("\n"):
            line = line.strip()
            # Skip short lines, pure numbers, and obvious non-headers
            if line and len(line) > 10 and not line[0].isdigit() and ":" not in line:
                competencies.append(line)

    return competencies


def extract_past_performance(text: str) -> list:
    """Extract past performance entries."""
    performances = []

    # Split on "Overview:" markers
    blocks = re.split(r"\n(?=[A-Z][\w\s]+\nOverview:)", text)

    for block in blocks:
        if "Overview:" not in block:
            continue

        lines = block.strip().split("\n")
        title = lines[0].strip() if lines else ""

        m = re.search(r"Overview:\s*(.*?)(?=Capabilities Demonstrated:|$)", block, re.DOTALL)
        overview = m.group(1).strip() if m else ""

        m = re.search(r"Capabilities Demonstrated:\s*(.*?)(?=Achievements:|$)", block, re.DOTALL)
        capabilities = m.group(1).strip() if m else ""

        m = re.search(r"Achievements:\s*(.*?)(?=\n[A-Z][\w\s]+\nOverview:|\nProcurement for|\nServices List|$)", block, re.DOTALL)
        achievements = m.group(1).strip() if m else ""

        if title and overview:
            performances.append({
                "title": title,
                "overview": overview,
                "capabilities_demonstrated": capabilities,
                "achievements": achievements,
            })

    return performances


def extract_services(text: str) -> list:
    """Extract services list."""
    services = []
    m = re.search(r"Services List\n(.*?)(?=$|\nPast Performance|\nUNSPSC)", text, re.DOTALL)
    if m:
        for line in m.group(1).strip().split("\n"):
            line = line.strip()
            if line and len(line) > 5:
                services.append(line)
    return services


def extract_differentiators(text: str) -> list:
    """Extract differentiators."""
    diffs = []
    m = re.search(r"Differentiators\n(.*?)(?=Core Competencies|NAICS)", text, re.DOTALL)
    if m:
        for line in m.group(1).strip().split("\n"):
            line = line.strip()
            if line and len(line) > 10:
                diffs.append(line)
    return diffs


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 parse_capability.py <path_to_pdf>", file=sys.stderr)
        sys.exit(1)

    pdf_path = sys.argv[1]
    if not Path(pdf_path).exists():
        print(f"Error: File not found: {pdf_path}", file=sys.stderr)
        sys.exit(1)

    result = parse_capability_statement(pdf_path)
    print(json.dumps(result, indent=2, default=str))


if __name__ == "__main__":
    main()
