# DLA Solicitation Analysis Pipeline

Multi-agent automation for analyzing DLA (Defense Logistics Agency) solicitations against your company's capability statement. Extracts key data, cross-references capabilities, calculates pricing, researches vendors, and drafts outreach messages.

## Quick Start

### Prerequisites

- Python 3.10+
- [Claude Code](https://claude.com/claude-code) CLI

### Setup

```bash
# Create virtual environment and install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Add Your Company Data

1. Drop your **capability statement PDF** into the `capability statement/` folder
2. Drop your **solicitation PDFs** into the `solicitations/` folder

### Usage

Run the analysis from Claude Code:

```
/analyze-solicitation
```

The pipeline will auto-detect your PDFs and generate all output files in `results/<solicitation_number>/`.

## What It Does

The `/analyze-solicitation` skill runs specialized AI agents:

| Agent | Model | Purpose |
|-------|-------|---------|
| Extraction | Sonnet | Pulls all key data from the solicitation PDF into structured markdown |
| Capability Analysis | Opus | Cross-references solicitation requirements against your capability statement |
| Pricing | Sonnet | Analyzes procurement history, calculates 12% markup, generates Excel spreadsheet |
| Vendor Research | Opus | Finds manufacturer contact info (emails, phones, RFQ portals) via web search |
| Outreach | Opus | Drafts tailored vendor messages with your company intro, FAR 19.505 explanation, RFQ details |

## Output Files

Each analysis generates a folder in `results/` with 6 files:

```
results/<solicitation_number>/
├── 01_solicitation_summary.md      # All key points from the solicitation
├── 02_capability_analysis.md       # Gap analysis, go/no-go recommendation, cert instructions
├── 03_pricing_analysis.md          # Pricing narrative and bid recommendation
├── 03_pricing_analysis.xlsx        # Formatted spreadsheet (3 sheets: history, analysis, bid)
├── 04_vendor_contacts.md           # Manufacturer contact info table
├── 05_outreach_messages.md         # Tailored emails per vendor
└── 06_full_report.md               # Combined Notion-ready summary
```

## Key Features

- **NMR Waiver Detection**: Automatically flags when the Non-Manufacturer Rule is waived (source from any manufacturer regardless of size)
- **NAICS Cross-Reference**: Checks if your NAICS codes match the solicitation; explains Non-Manufacturer Rule (FAR 19.505) eligibility when they don't
- **Certification Gap Analysis**: Identifies missing certifications (JCP, CMMC, AS9120, NIST 800-171) and generates step-by-step instructions for obtaining each one
- **Surplus Filtering**: Automatically excludes surplus material entries from pricing analysis to avoid skewed bid calculations
- **Procurement History Trends**: Analyzes price trends over time to inform bid strategy
- **Generic Design**: Works with any company's capability statement — company info is extracted dynamically from your PDF

## Project Structure

```
gov-contracts/
├── solicitations/              # Input: DLA solicitation PDFs (gitignored)
├── capability statement/       # Input: Your capability statement PDF (gitignored)
├── results/                    # Output: per-solicitation analysis folders (gitignored)
├── scripts/
│   ├── parse_solicitation.py   # PDF → JSON extraction (pdfplumber)
│   ├── parse_capability.py     # Capability statement PDF → JSON
│   └── generate_excel.py       # Pricing data → formatted Excel workbook
├── templates/
│   ├── outreach_email.md       # Vendor outreach message template
│   └── certification_guide.md  # Missing certification step-by-step guide
├── .claude/commands/
│   └── analyze-solicitation.md # Claude Code skill definition
├── requirements.txt            # Python dependencies
└── CLAUDE.md                   # Agent workflow guidelines
```

## Running Scripts Standalone

The Python scripts can also be run independently:

```bash
source .venv/bin/activate

# Parse a solicitation PDF → JSON
python3 scripts/parse_solicitation.py solicitations/YOUR_SOLICITATION.PDF > output.json

# Parse capability statement → JSON
python3 scripts/parse_capability.py "capability statement/your-capability-statement.pdf" > cap.json

# Generate pricing Excel (pipe pricing JSON)
echo '{"procurement_history": [...], "solicitation": {...}, "markup_percentage": 12.0}' | \
  python3 scripts/generate_excel.py results/pricing.xlsx
```

## Supported Solicitation Formats

- DLA SF-18 (Standard Form 18 — Request for Quotations)
- Adobe XML Form Module PDFs (standard for all DLA solicitations)
