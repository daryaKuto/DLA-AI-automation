#!/usr/bin/env python3
"""
Generate a formatted DOCX quote document for DLA solicitation submission.
Reads quote JSON from stdin, writes .docx to the specified output path.

Usage: echo '{"bls_company": {...}, ...}' | python3 scripts/generate_quote_docx.py output.docx
       Company info is read from the bls_company field in the JSON — no hardcoded defaults.
  Or:  python3 scripts/generate_quote_docx.py output.docx quote_data.json
"""

import json
import sys
from datetime import datetime
from pathlib import Path

from docx import Document
from docx.shared import Inches, Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


# ─── Styling Constants ───
BRAND_BLUE = RGBColor(0x2F, 0x54, 0x96)
DARK_GRAY = RGBColor(0x33, 0x33, 0x33)
BODY_FONT = "Calibri"
HEADER_SIZE = Pt(14)
TITLE_SIZE = Pt(20)
BODY_SIZE = Pt(11)
SMALL_SIZE = Pt(9)
TABLE_HEADER_HEX = "2F5496"
HIGHLIGHT_HEX = "C6EFCE"


def set_cell_shading(cell, color_hex):
    """Apply background shading to a table cell."""
    shading_elm = OxmlElement("w:shd")
    shading_elm.set(qn("w:fill"), color_hex)
    shading_elm.set(qn("w:val"), "clear")
    cell._tc.get_or_add_tcPr().append(shading_elm)


def set_cell_border(cell, **kwargs):
    """Set borders on a table cell. kwargs: top, bottom, left, right with dict of sz, val, color."""
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcBorders = OxmlElement("w:tcBorders")
    for edge, attrs in kwargs.items():
        element = OxmlElement(f"w:{edge}")
        for attr, value in attrs.items():
            element.set(qn(f"w:{attr}"), str(value))
        tcBorders.append(element)
    tcPr.append(tcBorders)


def style_table_header(row):
    """Apply blue header styling to a table row."""
    for cell in row.cells:
        set_cell_shading(cell, TABLE_HEADER_HEX)
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                run.font.bold = True
                run.font.size = BODY_SIZE
                run.font.name = BODY_FONT


def add_table_row(table, values, bold_first=False, highlight=False):
    """Add a row to a table with optional formatting."""
    row = table.add_row()
    for i, value in enumerate(values):
        cell = row.cells[i]
        cell.text = str(value)
        for paragraph in cell.paragraphs:
            paragraph.style.font.name = BODY_FONT
            paragraph.style.font.size = BODY_SIZE
            for run in paragraph.runs:
                run.font.name = BODY_FONT
                run.font.size = BODY_SIZE
                if bold_first and i == 0:
                    run.font.bold = True
        if highlight:
            set_cell_shading(cell, HIGHLIGHT_HEX)
    return row


def format_currency(amount):
    """Format a number as USD currency string."""
    return f"${amount:,.2f}"


def add_horizontal_rule(doc):
    """Add a horizontal line separator."""
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "2F5496")
    pBdr.append(bottom)
    pPr.append(pBdr)


def create_header(doc, bls_company):
    """Add company letterhead at top of document."""
    # Company name
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = p.add_run(bls_company.get("name", "Your Company Name"))
    run.font.size = HEADER_SIZE
    run.font.bold = True
    run.font.color.rgb = BRAND_BLUE
    run.font.name = BODY_FONT

    # Contact info
    contact_lines = [
        bls_company.get("address", ""),
        f"Phone: {bls_company.get('phone', '')}  |  Email: {bls_company.get('email', '')}",
        f"Web: {bls_company.get('website', '')}",
    ]

    for line in contact_lines:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(line)
        run.font.size = SMALL_SIZE
        run.font.name = BODY_FONT
        run.font.color.rgb = DARK_GRAY

    # Certifications line
    certs = bls_company.get("certifications", [])
    if isinstance(certs, list):
        cert_text = " | ".join(certs)
    else:
        cert_text = str(certs)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run(f"SBA-Certified {cert_text}")
    run.font.size = SMALL_SIZE
    run.font.bold = True
    run.font.name = BODY_FONT
    run.font.color.rgb = BRAND_BLUE

    add_horizontal_rule(doc)


def add_quote_title(doc, quote_metadata):
    """Add the QUOTATION title block."""
    # Title
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run("QUOTATION")
    run.font.size = TITLE_SIZE
    run.font.bold = True
    run.font.color.rgb = BRAND_BLUE
    run.font.name = BODY_FONT

    # Quote metadata
    meta_lines = [
        f"Quote Reference: {quote_metadata.get('quote_reference', 'N/A')}",
        f"Date: {quote_metadata.get('quote_date', datetime.now().strftime('%Y-%m-%d'))}",
        f"Valid Until: {quote_metadata.get('valid_until', 'N/A')}",
    ]
    for line in meta_lines:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(line)
        run.font.size = BODY_SIZE
        run.font.name = BODY_FONT
        run.font.color.rgb = DARK_GRAY

    doc.add_paragraph()  # spacer


def add_addressee(doc, solicitation):
    """Add the SUBMITTED TO section with DLA buyer info."""
    header = solicitation.get("header", {})

    p = doc.add_paragraph()
    run = p.add_run("SUBMITTED TO:")
    run.font.size = BODY_SIZE
    run.font.bold = True
    run.font.name = BODY_FONT
    run.font.color.rgb = BRAND_BLUE

    buyer_lines = [
        header.get("buyer_name", "N/A"),
        header.get("issuing_office", "N/A"),
    ]
    # Add buyer contact if available
    if header.get("buyer_email"):
        buyer_lines.append(f"Email: {header['buyer_email']}")
    if header.get("buyer_phone"):
        buyer_lines.append(f"Phone: {header['buyer_phone']}")

    for line in buyer_lines:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(1)
        run = p.add_run(line)
        run.font.size = BODY_SIZE
        run.font.name = BODY_FONT

    doc.add_paragraph()  # spacer


def add_solicitation_reference(doc, solicitation):
    """Add the solicitation reference table."""
    header = solicitation.get("header", {})
    section_a = solicitation.get("section_a", {})
    section_b = solicitation.get("section_b", {})

    p = doc.add_paragraph()
    run = p.add_run("SOLICITATION REFERENCE")
    run.font.size = Pt(13)
    run.font.bold = True
    run.font.name = BODY_FONT
    run.font.color.rgb = BRAND_BLUE

    table = doc.add_table(rows=1, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    hdr_cells = table.rows[0].cells
    hdr_cells[0].text = "Field"
    hdr_cells[1].text = "Value"
    style_table_header(table.rows[0])

    ref_data = [
        ("Solicitation Number", header.get("solicitation_number", "N/A")),
        ("NSN", section_b.get("nsn", "N/A")),
        ("Item Description", section_b.get("item_description", "N/A")),
        ("NAICS Code", section_a.get("naics_code", "N/A")),
        ("Set-Aside Type", section_a.get("set_aside_type", "N/A")),
        ("Submission Deadline", header.get("due_date", "N/A")),
    ]

    for label, value in ref_data:
        add_table_row(table, [label, str(value)], bold_first=True)

    doc.add_paragraph()  # spacer


def add_pricing_table(doc, solicitation, pricing):
    """Add the pricing table with CLIN, description, unit price, extended price."""
    section_b = solicitation.get("section_b", {})

    p = doc.add_paragraph()
    run = p.add_run("PRICING")
    run.font.size = Pt(13)
    run.font.bold = True
    run.font.name = BODY_FONT
    run.font.color.rgb = BRAND_BLUE

    table = doc.add_table(rows=1, cols=6)
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    headers = ["CLIN", "Description", "NSN", "Qty", "Unit Price", "Extended Price"]
    for i, h in enumerate(headers):
        table.rows[0].cells[i].text = h
    style_table_header(table.rows[0])

    bid_unit = pricing.get("bid_unit_price", 0)
    extended = pricing.get("extended_price", 0)
    quantity = pricing.get("quantity", 0)

    row_data = [
        section_b.get("clin", "0001"),
        section_b.get("item_description", "N/A"),
        section_b.get("nsn", "N/A"),
        str(quantity),
        format_currency(bid_unit),
        format_currency(extended),
    ]
    add_table_row(table, row_data, highlight=True)

    # Pricing breakdown below table
    doc.add_paragraph()
    breakdown_items = [
        ("Manufacturer Unit Price", format_currency(pricing.get("base_unit_price", 0))),
        ("Markup", f"{pricing.get('markup_percentage', 12.0)}%"),
        ("Markup Amount", format_currency(pricing.get("markup_amount", 0))),
        ("Bid Unit Price", format_currency(bid_unit)),
        ("Quantity", str(quantity)),
        ("Total Bid Value", format_currency(extended)),
    ]

    breakdown_table = doc.add_table(rows=1, cols=2)
    breakdown_table.alignment = WD_TABLE_ALIGNMENT.LEFT
    breakdown_table.rows[0].cells[0].text = "Pricing Breakdown"
    breakdown_table.rows[0].cells[1].text = ""
    style_table_header(breakdown_table.rows[0])

    for label, value in breakdown_items:
        is_total = label == "Total Bid Value"
        add_table_row(breakdown_table, [label, value], bold_first=True, highlight=is_total)

    doc.add_paragraph()  # spacer


def add_source_info(doc, manufacturer, bls_company=None):
    """Add manufacturer source information and FAR 19.505 statement."""
    p = doc.add_paragraph()
    run = p.add_run("SOURCE INFORMATION")
    run.font.size = Pt(13)
    run.font.bold = True
    run.font.name = BODY_FONT
    run.font.color.rgb = BRAND_BLUE

    source_lines = [
        ("Manufacturer", manufacturer.get("name", "N/A")),
        ("CAGE Code", manufacturer.get("cage_code", "N/A")),
        ("Part Number", manufacturer.get("part_number", "N/A")),
        ("Contact", manufacturer.get("contact_name", "N/A")),
    ]

    for label, value in source_lines:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(1)
        run = p.add_run(f"{label}: ")
        run.font.bold = True
        run.font.size = BODY_SIZE
        run.font.name = BODY_FONT
        run = p.add_run(str(value))
        run.font.size = BODY_SIZE
        run.font.name = BODY_FONT

    # FAR 19.505 statement
    doc.add_paragraph()
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    run = p.add_run("Non-Manufacturer Rule (FAR 19.505): ")
    run.font.bold = True
    run.font.size = BODY_SIZE
    run.font.name = BODY_FONT
    company_name = bls_company.get("name", "The quoter") if bls_company else "The quoter"
    run = p.add_run(
        f"{company_name} is submitting this quotation as a non-manufacturer reseller "
        "in accordance with FAR 19.505. The items quoted are manufactured by the source identified above. "
        f"{company_name} is a certified small business with fewer than "
        "500 employees, and will supply the end item of a small or large business manufacturer."
    )
    run.font.size = BODY_SIZE
    run.font.name = BODY_FONT

    doc.add_paragraph()  # spacer


def add_delivery_terms(doc, solicitation, manufacturer):
    """Add delivery terms table."""
    header = solicitation.get("header", {})
    section_b = solicitation.get("section_b", {})

    p = doc.add_paragraph()
    run = p.add_run("DELIVERY TERMS")
    run.font.size = Pt(13)
    run.font.bold = True
    run.font.name = BODY_FONT
    run.font.color.rgb = BRAND_BLUE

    table = doc.add_table(rows=1, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    table.rows[0].cells[0].text = "Term"
    table.rows[0].cells[1].text = "Detail"
    style_table_header(table.rows[0])

    delivery_data = [
        ("FOB Point", section_b.get("fob", header.get("fob", "ORIGIN"))),
        ("Delivery Days", f"{section_b.get('delivery_days', header.get('delivery_days', 'N/A'))} days ADO"),
        ("Ship-To Address", section_b.get("delivery_destination", "N/A")),
        ("Manufacturer Lead Time", manufacturer.get("lead_time", "N/A")),
        ("Domestic Manufacture", "Yes" if manufacturer.get("domestic_manufacture") else "No"),
        ("Ships From", manufacturer.get("ships_from", "N/A")),
    ]

    for label, value in delivery_data:
        add_table_row(table, [label, str(value)], bold_first=True)

    doc.add_paragraph()  # spacer


def add_compliance_section(doc, compliance, solicitation, bls_company=None):
    """Add compliance representations."""
    section_a = solicitation.get("section_a", {})

    p = doc.add_paragraph()
    run = p.add_run("COMPLIANCE REPRESENTATIONS")
    run.font.size = Pt(13)
    run.font.bold = True
    run.font.name = BODY_FONT
    run.font.color.rgb = BRAND_BLUE

    representations = []

    # Berry Amendment
    if section_a.get("berry_amendment"):
        berry_status = compliance.get("berry_amendment", False)
        representations.append((
            "Berry Amendment (DFARS 252.225-7012)",
            "COMPLIANT" if berry_status else "SEE NOTE",
            "Items are wholly manufactured in the United States with domestic specialty metals." if berry_status
            else "Domestic manufacturing origin to be confirmed with manufacturer upon award."
        ))

    # Buy American
    if section_a.get("buy_american"):
        buy_am = compliance.get("buy_american", False)
        representations.append((
            "Buy American Act (FAR 52.225-1/2)",
            "COMPLIANT" if buy_am else "SEE NOTE",
            "End products are of domestic origin." if buy_am
            else "Domestic origin to be confirmed with manufacturer upon award."
        ))

    # SDVOSB
    company_name = bls_company.get("name", "The quoter") if bls_company else "The quoter"
    representations.append((
        "SDVOSB Certification",
        "CERTIFIED",
        f"{company_name} is SBA-certified as a Service-Disabled Veteran-Owned Small Business."
    ))

    # CMMC
    cmmc_status = compliance.get("cmmc_status", "Not required")
    if cmmc_status != "Not required":
        representations.append((
            "CMMC Level 2 (DFARS 252.204-7021)",
            cmmc_status.upper(),
            f"CMMC Level 2 self-assessment status: {cmmc_status}."
        ))

    # Additive Manufacturing
    if section_a.get("additive_manufacturing_prohibited") or solicitation.get("section_b", {}).get("additive_manufacturing_prohibited"):
        representations.append((
            "Additive Manufacturing",
            "COMPLIANT",
            "Items will not be produced using additive manufacturing (3D printing) processes."
        ))

    table = doc.add_table(rows=1, cols=3)
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    table.rows[0].cells[0].text = "Requirement"
    table.rows[0].cells[1].text = "Status"
    table.rows[0].cells[2].text = "Representation"
    style_table_header(table.rows[0])

    for req, status, statement in representations:
        add_table_row(table, [req, status, statement], bold_first=True)

    doc.add_paragraph()  # spacer


def add_terms_and_conditions(doc):
    """Add standard terms and conditions."""
    p = doc.add_paragraph()
    run = p.add_run("TERMS AND CONDITIONS")
    run.font.size = Pt(13)
    run.font.bold = True
    run.font.name = BODY_FONT
    run.font.color.rgb = BRAND_BLUE

    terms = [
        ("Payment Terms", "Net 30 days from acceptance of supplies and receipt of proper invoice."),
        ("Electronic Invoicing", "Invoices will be submitted electronically via Wide Area WorkFlow (WAWF) at https://wawf.eb.mil/."),
        ("Quote Validity", "This quotation is valid for the period indicated in the quote header."),
        ("Applicable Terms", "This quotation is subject to the terms and conditions of the DLA Master Solicitation for Automated Simplified Acquisitions and all incorporated FAR, DFARS, and DLAD clauses."),
        ("Inspection & Acceptance", "Per solicitation terms. Inspection and acceptance at destination unless otherwise specified."),
        ("Packaging & Marking", "Supplies will be packaged and marked in accordance with MIL-STD-2073-1E and MIL-STD-129, as applicable."),
    ]

    for label, text in terms:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        run = p.add_run(f"{label}: ")
        run.font.bold = True
        run.font.size = BODY_SIZE
        run.font.name = BODY_FONT
        run = p.add_run(text)
        run.font.size = BODY_SIZE
        run.font.name = BODY_FONT

    doc.add_paragraph()  # spacer


def add_signature_block(doc, bls_company):
    """Add signature block with CEO name and date line."""
    add_horizontal_rule(doc)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(24)
    run = p.add_run("AUTHORIZED SIGNATURE")
    run.font.size = Pt(13)
    run.font.bold = True
    run.font.name = BODY_FONT
    run.font.color.rgb = BRAND_BLUE

    # Signature line
    doc.add_paragraph()
    p = doc.add_paragraph()
    run = p.add_run("_" * 50)
    run.font.size = BODY_SIZE
    run.font.name = BODY_FONT

    # Name and title
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run(bls_company.get("ceo", "Authorized Representative") + ", CEO")
    run.font.size = BODY_SIZE
    run.font.bold = True
    run.font.name = BODY_FONT

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run(bls_company.get("name", "Your Company Name"))
    run.font.size = BODY_SIZE
    run.font.name = BODY_FONT

    # Date line
    doc.add_paragraph()
    p = doc.add_paragraph()
    run = p.add_run("Date: _________________________")
    run.font.size = BODY_SIZE
    run.font.name = BODY_FONT


def generate_quote_docx(data: dict, output_path: str):
    """Generate the complete quote DOCX document."""
    bls_company = data.get("bls_company", {})
    solicitation = data.get("solicitation", {})
    manufacturer = data.get("manufacturer", {})
    pricing = data.get("pricing", {})
    compliance = data.get("compliance", {})
    quote_metadata = data.get("quote_metadata", {})

    doc = Document()

    # Set default font
    style = doc.styles["Normal"]
    font = style.font
    font.name = BODY_FONT
    font.size = BODY_SIZE

    # Set narrow margins
    for section in doc.sections:
        section.top_margin = Cm(2)
        section.bottom_margin = Cm(2)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(2.5)

    # Build document sections
    create_header(doc, bls_company)
    add_quote_title(doc, quote_metadata)
    add_addressee(doc, solicitation)
    add_solicitation_reference(doc, solicitation)
    add_pricing_table(doc, solicitation, pricing)
    add_source_info(doc, manufacturer, bls_company)
    add_delivery_terms(doc, solicitation, manufacturer)
    add_compliance_section(doc, compliance, solicitation, bls_company)
    add_terms_and_conditions(doc)
    add_signature_block(doc, bls_company)

    # Save
    doc.save(output_path)
    print(f"Quote DOCX generated: {output_path}")

    # Output summary to stderr for the pipeline
    summary = {
        "solicitation_number": solicitation.get("header", {}).get("solicitation_number", "N/A"),
        "nsn": solicitation.get("section_b", {}).get("nsn", "N/A"),
        "manufacturer": manufacturer.get("name", "N/A"),
        "manufacturer_cage": manufacturer.get("cage_code", "N/A"),
        "base_unit_price": pricing.get("base_unit_price", 0),
        "markup_percentage": pricing.get("markup_percentage", 12.0),
        "bid_unit_price": pricing.get("bid_unit_price", 0),
        "quantity": pricing.get("quantity", 0),
        "total_bid_value": pricing.get("extended_price", 0),
        "quote_reference": quote_metadata.get("quote_reference", "N/A"),
        "valid_until": quote_metadata.get("valid_until", "N/A"),
        "compliance_status": compliance.get("overall_status", "N/A"),
        "output_path": output_path,
    }
    print(json.dumps(summary, indent=2), file=sys.stderr)


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 generate_quote_docx.py <output_path> [input_json_path]", file=sys.stderr)
        print("  Reads quote JSON from stdin or from input_json_path", file=sys.stderr)
        sys.exit(1)

    output_path = sys.argv[1]

    if len(sys.argv) > 2:
        with open(sys.argv[2]) as f:
            data = json.load(f)
    else:
        data = json.load(sys.stdin)

    generate_quote_docx(data, output_path)


if __name__ == "__main__":
    main()
