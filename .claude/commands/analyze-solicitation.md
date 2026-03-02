---
name: analyze-solicitation
description: Analyze a DLA solicitation PDF against your capability statement. Extracts key points, cross-references capabilities, calculates pricing, researches vendors, and drafts outreach messages.
user_invocable: true
arguments:
  - name: solicitation_pdf
    description: Path to the solicitation PDF (e.g., solicitations/SPE4A626T849Z.PDF)
    required: true
---

# DLA Solicitation Analysis Pipeline

You are running a multi-agent pipeline to analyze a DLA solicitation against your company's capability statement.

## Global Agent Rules

Every subagent launched by this pipeline MUST follow these rules. Include them in every agent prompt:

### Context Protection
- You are given ONE specific task. Do ONLY that task. Do NOT explore tangential topics.
- Do NOT summarize or restate the full input data. Reference it, extract from it, but don't echo it back.
- Keep your output focused and structured. Use markdown tables and bullet points, not walls of text.

### Anti-Laziness Rules
- NEVER say "I couldn't find..." and stop. If the first search doesn't work, try 3+ different search queries.
- NEVER give placeholder text like "TBD", "[insert here]", or "research needed". Either find the answer or explicitly document what you tried and why it failed.
- NEVER skip items in a list. If there are 4 manufacturers, research ALL 4. If there are 18 procurement history entries, analyze ALL 18.
- EVERY field in your output must have a real value or a documented "NOT FOUND after searching: [list what you tried]".

### Stay On Task
- Do NOT offer general advice, opinions, or commentary outside your assigned task.
- Do NOT modify files other than your assigned output file(s).
- Complete your ENTIRE assigned task before stopping. Partial output is unacceptable.

---

## Setup

**Solicitation PDF**: `$ARGUMENTS.solicitation_pdf`
**Capability Statement**: Auto-detect from `capability statement/` directory
**Output Directory**: `results/<solicitation_number>/`
**Venv**: `.venv` (activate with `source .venv/bin/activate`)

## Step 0: Parse PDFs

Run both parsers to extract structured data:

```bash
source .venv/bin/activate
python3 scripts/parse_solicitation.py "$ARGUMENTS.solicitation_pdf"
python3 scripts/parse_capability.py "capability statement/<auto-detect PDF in this directory>"
```

Save the JSON outputs — they feed every subsequent step. Create the output directory: `results/<solicitation_number>/` (extract solicitation_number from the parser output).

Save the solicitation JSON to `results/<solicitation_number>/solicitation.json` and the capability JSON to `results/<solicitation_number>/capability.json`.

## Step 1: Write Solicitation Summary (Inline — No Agent)

Read the parsed `solicitation.json` and write `results/<solicitation_number>/01_solicitation_summary.md` directly using the Write tool. This is pure formatting — no LLM reasoning needed.

Use this exact structure:

```markdown
# Solicitation Summary: <solicitation_number>

---

## 1. Solicitation Overview

| Field | Value |
|---|---|
| **Solicitation Number** | <from header> |
| **Date Issued** | <from header> |
| **Submission Due Date** | <from header> |
| **Requisition Number** | <from header> |
| **Issuing Office** | DLA Land and Maritime — <from header or section_a> |
| **Buyer Name** | <from header> |
| **Buyer Code** | <from header> |
| **Buyer Phone** | <from header> |
| **Buyer Email** | <from header> |
| **Master Solicitation** | DLA Master Solicitation for Automated Simplified Acquisitions |

---

## 2. Item Details

| Field | Value |
|---|---|
| **NSN** | <formatted with dashes: XXXX-XX-XXX-XXXX> |
| **CLIN** | <from section_b> |
| **Item Description** | <from section_b> |
| **Quantity** | <from section_b> |
| **Unit of Issue** | <from section_b> (Each) |
| **Delivery Days** | <delivery_days> days After Date of Order (ADO) |
| **Need Ship Date** | <from delivery_destination> |
| **Original Delivery Date** | <from delivery_destination> |
| **FOB** | <from section_b> |
| **Inspection Point** | <from section_b> |
| **Acceptance Point** | <from section_b> |
| **Delivery Destination** | <from delivery_destination address_lines joined> |
| **DoDAAC (Ship-to)** | <from delivery_destination> |

---

## 3. Set-Aside & Classification

| Field | Value |
|---|---|
| **Set-Aside Type** | <set_aside_type> — 100% |
| **NAICS Code** | <naics_code> |
| **Priority Rating** | <priority_rating> |
| **Non-Manufacturer Rule (NMR)** | <APPLIES — WAIVED if bid_advantage_nmr_waived, else APPLIES> |
| **Critical Safety Item (CSI)** | <YES/NO from critical_safety_item> |
| **Export Controlled** | <YES/NO from export_controlled> |
| **JCP Certification Required** | <YES/NO from jcp_certification_required> |
| **SAE AS9100 Required** | <YES/NO — check section_a for references> |

If bid_advantage_nmr_waived is true, add this callout:

> [!IMPORTANT]
> **NMR WAIVED — SIGNIFICANT BIDDING ADVANTAGE**
>
> The Non-Manufacturer Rule is waived for this solicitation. You can source from ANY manufacturer (large or small business) and still qualify as the small business prime.

---

## 4. Approved Manufacturers

Table with columns: Manufacturer Name | CAGE Code | Part Number

If NMR waived, add note about expanded sourcing.

---

## 5. Procurement History

Table with ALL entries — every single row. Columns: # | Award Date | Contract Number | CAGE Code | Qty | Unit Cost | Surplus

Format award dates as YYYY-MM-DD. Flag surplus rows with ⚠️. Add summary below the table:
- Total historical quantity
- Price range
- Most recent award details
- Trend description
- Surplus count
- Sourcing diversity (distinct CAGE codes)

---

## 6. Compliance Requirements

### Requirement Codes (Section B)
Table of all requirement_codes with descriptions.

### Cybersecurity
CMMC level, SPRS requirements.

### Domestic Sourcing Requirements
Berry Amendment, Buy American status.

### Packaging & Marking Standards
packaging_standard, marking_standard, shelf_life_required.

### Additive Manufacturing
Status of additive_manufacturing_prohibited.

### Items NOT Required
Table of items that are false/not applicable (CSI, export control, JCP, SAE AS9100, etc.).

---

## 7. Submission
Table with submission method, due date, DIBBS URL, special instructions.

---

## 8. Special Notes
FDT program, additive manufacturing restrictions, CSI designation, shelf life, FOB/inspection details, regulatory framework references.
```

Add a footer: `*Summary generated: <today's date> | Source: Parsed JSON from <solicitation_number>*`

## Step 2: Launch 3 Parallel Agents

Launch ALL THREE agents simultaneously in a single message using multiple Task tool calls. They have no dependencies on each other.

### Agent A: Capability Analysis (Opus)

Launch a Task subagent (model: **opus**, max_turns: 10) for cross-reference analysis. Provide both the solicitation JSON and capability JSON in the prompt.

**Agent prompt**:

You are the Capability Analysis Agent. Follow the Global Agent Rules above.

Cross-reference the DLA solicitation against the company's capability statement. The solicitation JSON and capability JSON are provided below.

Analyze and write to `results/<solicitation_number>/02_capability_analysis.md`:

1. **NAICS Match & Non-Manufacturer Rule**: Does the company have the solicitation's NAICS code? List the company's NAICS codes and compare. If no match, explain FAR 19.505 — the company can quote as a reseller if under 500 employees. **CRITICAL**: If `bid_advantage_nmr_waived` is true, put this at the TOP in a callout block — the NMR waiver means the company can source from ANY manufacturer (large or small).

2. **Set-Aside Eligibility**: Does the company's certification match the set-aside type? Confirm with specific cert details from capability.json.

3. **Certification Gaps**: Create a table: Certification | Required by Solicitation | Company Has It | Status. Check for: JCP, CMMC Level 2 (self-assessment AND C3PAO), NIST SP 800-171, SAE AS9100, SAE AS9120. For each MISSING cert, provide: what it is, steps to obtain, URLs, estimated timeline, estimated cost.

4. **Experience Relevance**: How do the company's past performance areas relate to this product category? Be specific.

5. **Compliance Assessment**: Table for EACH requirement code: Code | Requirement | Company Status | Action Needed.

6. **Overall Recommendation**: PURSUE / PURSUE WITH CAVEATS / DO NOT PURSUE with rationale.

**IMPORTANT**: Ask the user about any certifications not shown in the capability statement. Use the AskUserQuestion tool to confirm: "Do you currently have [certification]? This is required for this solicitation."

Provide the full solicitation JSON and capability JSON after the prompt.

### Agent B: Pricing Analysis (Sonnet)

Launch a Task subagent (model: **sonnet**, max_turns: 5) for pricing analysis.

**Agent prompt**:

You are the Pricing Analysis Agent. Follow the Global Agent Rules above.

Analyze the procurement history and calculate bid pricing. Write to `results/<solicitation_number>/03_pricing_analysis.md`:

1. List ALL procurement history entries in a table (do not skip any)
2. Filter out surplus material entries — flag them but keep them visible
3. Identify the most recent non-surplus price and the most common recurring price
4. Calculate statistics: mean, median, mode, min, max (excluding surplus)
5. Calculate 12% markup on both the most recent and most common prices
6. Calculate total contract values: (markup unit price) × quantity
7. Note any outlier prices and explain why
8. Describe the price trend over time
9. Recommend a bid price with rationale

Then run the Excel generator:

```bash
source .venv/bin/activate
python3 scripts/generate_excel.py "results/<solicitation_number>/03_pricing_analysis.xlsx" <<'PRICEJSON'
<pricing_json>
PRICEJSON
```

The pricing JSON should have this structure:
```json
{
  "procurement_history": [...],
  "solicitation": {"solicitation_number": "...", "nsn": "...", "item_description": "...", "quantity": N},
  "markup_percentage": 12.0
}
```

Provide the full solicitation JSON after the prompt.

### Agent C: Vendor Research + Outreach (Sonnet)

Launch a Task subagent (model: **sonnet**, max_turns: 20) for vendor contact research AND outreach drafting. This agent MUST use WebSearch extensively.

**Agent prompt**:

You are the Vendor Research & Outreach Agent. Follow the Global Agent Rules above.

You have TWO tasks:
1. Research real contacts at each approved manufacturer
2. Draft personalized outreach emails for each manufacturer

### TASK 1: Vendor Contact Research

For EACH approved manufacturer, complete ALL of these steps:

**Step A — Identify the company**
1. Search: "[company name] CAGE code [cage_code]" to confirm the entity
2. Search: "[company name] parent company subsidiary" to map corporate relationships

**Step B — Find individual sales contacts**
1. Search: "[company name] government sales representative"
2. Search: "[company name] defense sales contact email"
3. Search: "[company name] quoting department [product category]"
4. Search: "site:linkedin.com [company name] government sales"
5. Search: "[company name] RFQ submit quote"
6. If no individual found: search "[company name] sales team directory"

**Step C — Verify contacts via LinkedIn**
For each individual found:
1. Search: "site:linkedin.com/in [person name] [company name]"
2. Verify CURRENTLY employed. If they left, note "FORMER EMPLOYEE" and search for replacement.
3. Record: full name, title, LinkedIn URL, verification status.

**Step D — Find direct contact info**
1. Search for email pattern (firstname.lastname@company.com, etc.)
2. Check company website contact page
3. Find main sales phone number and RFQ web form URL

### Output format for EACH manufacturer in `results/<solicitation_number>/04_vendor_contacts.md`:

```markdown
### [Company Name] (CAGE: [code])

**Corporate Structure**: [Parent company info]

**Primary Contact**:
- Name: [Full Name]
- Title: [Title]
- Email: [email]
- LinkedIn: [URL] (Verified: [status])
- Phone: [number]

**Alternate Contact** (if found):
- Name: [Full Name]
- Title: [Title]
- Email: [email]

**RFQ Portal**: [URL or "None found"]
**General Sales Email**: [as fallback only]
**General Sales Phone**: [number]
**Confidence**: HIGH / MEDIUM / LOW
**Search Notes**: [What you searched, what worked, what didn't]
```

### TASK 2: Outreach Messages

After completing vendor research, draft a personalized outreach email for EACH manufacturer. Write ALL messages to `results/<solicitation_number>/05_outreach_messages.md`.

For each manufacturer, use this structure:

**Header block**:
```
TO: [specific person name and email from your research]
CC: [general sales email as backup, if different]
SUBJECT: RFQ for P/N [part_number] - DLA Solicitation [solicitation_number]
```

**Message body**:
- If named contact: "Dear [Name]," — reference their role
- If generic inbox: "Dear [Company Name] Sales Team,"
- Introduce the company CEO (from capability.json) and the company name with certifications
- Solicitation details: RFQ number, NSN, item description, quantity, delivery timeline, due date, set-aside type
- Explain the company is submitting as non-manufacturer reseller under FAR 19.505
- If NMR is waived, mention it
- Request: unit pricing, lead time, delivery confirmation, MOQ
- Tailor to each manufacturer: reference their history with the part number, their corporate structure, relevant division
- Professional close:

```
<CEO name from capability.json>, <title>
<Company name from capability.json>
<Certifications from capability.json>
<Phone> | <Email> | <Website from capability.json>
<Address from capability.json>
```

### CRITICAL RULES:
- You MUST research EVERY manufacturer. Do not skip any.
- Try at least 5 different web searches per manufacturer before concluding info is unavailable.
- NEVER fabricate email addresses or phone numbers. If unverified, mark as "UNVERIFIED".
- If a company is defunct or acquired, trace to successor entity.
- Note subsidiaries of the same parent company.
- Draft ALL outreach messages after ALL research is complete — so you can cross-reference contacts.

Provide the full solicitation JSON after the prompt.

## Step 3: Compile Full Report (Inline — No Agent)

After all 3 agents complete, read `results/<solicitation_number>/01_solicitation_summary.md` through `05_outreach_messages.md` and compile `results/<solicitation_number>/06_full_report.md` directly using the Write tool.

Use this structure:

```markdown
# Full Report: DLA Solicitation <solicitation_number>

**Compiled:** <today's date>
**Prepared for:** <Company name from capability.json>
**Report Status:** Notion-Ready

---

## 1. Solicitation Overview
Compact markdown table with key fields from 01_solicitation_summary.md — single table combining overview, item details, set-aside, and submission info.

---

## 2. Recommendation: <PURSUE / PURSUE WITH CAVEATS / DO NOT PURSUE>
Copy the overall recommendation and rationale from 02_capability_analysis.md. Include NMR waiver callout, set-aside match, compliance burden summary, delivery timeline, contract value, and the caveat details.

---

## 3. Pricing Analysis
Copy the recent awards table, bid scenarios, and recommended bid from 03_pricing_analysis.md.

---

## 4. Key Compliance Requirements
Checklist format from 02_capability_analysis.md:
- [x] items that are satisfied
- [ ] items that need action
Include "Items NOT Required" table.

---

## 5. Capability Assessment
Match/gap summary table from 02_capability_analysis.md with columns: Factor | Solicitation Requirement | Company Status | Assessment

---

## 6. Approved Manufacturers
Table with: # | Manufacturer | CAGE Code | Part Number | Business Type | Best Contact | Confidence
Include sourcing priority notes from 04_vendor_contacts.md.

---

## 7. Vendor Outreach
For each vendor: contact info header, then the exact outreach message from 05_outreach_messages.md.

---

## 8. Action Items
Checkbox list (- [ ]) of what the company needs to do next — certifications, DIBBS submission, contact vendors, etc. Ordered by priority/urgency.

---

## Reference Information
Table of useful URLs: DIBBS, SPRS, SAM.gov, DLA CAGE Search, WAWF, FAR, buyer contact info.

---

*Report compiled <today's date>. Source documents: 01-05 analysis files. Solicitation source: <solicitation_number>.*
```

## Final Step: Present Results

After the report is compiled, present a summary to the user:
- List all generated files with their paths
- Highlight the overall recommendation (PURSUE / DO NOT PURSUE)
- Note any missing certifications that need attention
- Show the recommended bid price
- List the vendor contacts found (names + emails)
- Mention any action items that need immediate attention (e.g., submission due date)
