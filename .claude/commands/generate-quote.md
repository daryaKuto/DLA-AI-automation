---
name: generate-quote
description: Generate a DLA quote DOCX from analyzed solicitation results. Checks compliance, asks for manufacturer quote details interactively, calculates pricing with markup, and produces a ready-to-submit quote.
user_invocable: true
arguments:
  - name: results_dir
    description: Path to the solicitation results directory (e.g., results/SPE7L4-26-T-2872/)
    required: true
  - name: markup_percentage
    description: Markup percentage to apply to manufacturer unit price (default 12)
    required: false
---

# DLA Quote Generation

Generate a ready-to-submit quote DOCX from an analyzed solicitation. No subagents — handle everything directly.

## Step 0: Read & Validate

Read these files from `$ARGUMENTS.results_dir`:
- `solicitation.json` — parsed solicitation data
- `capability.json` — parsed company capability data
- `02_capability_analysis.md` — certification gap analysis

If any file is missing, stop and tell the user to run `/analyze-solicitation` first.

Set markup percentage to `$ARGUMENTS.markup_percentage` or default to `12` if not provided.

## Step 1: Compliance Check

Read `02_capability_analysis.md` and check for issues:

1. **Overall Recommendation**: Find the recommendation (PURSUE / PURSUE WITH CAVEATS / DO NOT PURSUE).
   - If **DO NOT PURSUE**: Use `AskUserQuestion` to warn the user with the reasons from the analysis. Ask if they want to proceed anyway. If no, stop.

2. **Certification Blockers**: Check `solicitation.json` for required certifications and cross-reference with the capability analysis:
   - `jcp_certification_required` — if true and company doesn't hold it, warn as BLOCKER
   - `section_a` references to SAE AS9100/AS9120 — if required and company doesn't hold it, warn as BLOCKER
   - `cmmc_level` — if present and company doesn't have SPRS score, note as WARNING (not a blocker)

   For any BLOCKERs: Use `AskUserQuestion`: "This solicitation requires [cert] which your company does not currently hold. Proceed with a caveat in the quote, or stop?"

3. **Show the user a brief compliance summary** before continuing:
   - Set-aside match (SDVOSB)
   - NMR waiver status
   - Certification gaps (if any)
   - Berry Amendment / Buy American requirements
   - CMMC status

## Step 2: Collect Manufacturer Quote

The solicitation JSON contains the approved manufacturers list at `section_b.approved_manufacturers`. Each entry has `name`, `cage_code`, and `part_number`.

Use `AskUserQuestion` to ask the user to provide the manufacturer's quote. Offer two input methods:

**Option A: "Paste the manufacturer's email/quote"** — The user pastes the raw email or quote text from the manufacturer. You then extract all relevant data from it:
- Which manufacturer (match against `section_b.approved_manufacturers` by name or CAGE code)
- Unit price quoted
- Lead time / delivery schedule
- Domestic manufacture confirmation (if mentioned)
- Price validity / expiration
- Any conditions or notes

**Option B: "I'll answer a few questions"** — Fall back to interactive questions if the user prefers:
- Which manufacturer? (list from approved_manufacturers)
- Unit price and lead time?
- Domestic manufacture? (only if Berry/Buy American applies)
- Price validity?

### After receiving input (either method):

Confirm the extracted data with the user before proceeding. Show a brief summary:
```
Manufacturer: [name] (CAGE: [code])
Part Number: [from approved list]
Unit Price: $X,XXX.XX
Lead Time: [X days]
Domestic: Yes/No
Valid Until: [date]
```

If anything is missing or unclear from the pasted email, ask a targeted follow-up question for just that field.

Parse the final confirmed values:
- Manufacturer name, CAGE code, and part number (from approved_manufacturers match or user input)
- Unit price as float (strip `$`, commas)
- Lead time as string
- Domestic manufacture as boolean
- Price validity date as string

## Step 3: Calculate Pricing

```
base_unit_price = manufacturer's quoted unit price
markup_percentage = provided or 12.0
markup_amount = base_unit_price * (markup_percentage / 100)
bid_unit_price = base_unit_price + markup_amount
quantity = solicitation.section_b.quantity
extended_price = bid_unit_price * quantity
```

Round all dollar amounts to 2 decimal places.

**Quick sanity check**: Compare bid_unit_price against the pricing analysis from `03_pricing_analysis.md` if it exists. If the bid price is significantly above or below historical prices, mention it to the user but don't block.

## Step 4: Generate DOCX

Assemble the JSON payload for the DOCX generator script. Use this exact structure:

```json
{
  "bls_company": {
    "name": "<from capability.json company.name>",
    "ceo": "<from capability.json company.ceo>",
    "phone": "<from capability.json company.phone>",
    "email": "<from capability.json company.email>",
    "website": "<from capability.json company.website>",
    "address": "<from capability.json company.address>",
    "certifications": "<from capability.json certifications list>"
  },
  "solicitation": {
    "header": "<copy header object from solicitation.json>",
    "section_a": "<copy section_a object from solicitation.json>",
    "section_b": "<copy section_b object from solicitation.json>"
  },
  "manufacturer": {
    "name": "<selected manufacturer name>",
    "cage_code": "<selected CAGE code>",
    "contact_name": "<from 04_vendor_contacts.md if available, else 'Sales Department'>",
    "contact_email": "<from 04_vendor_contacts.md if available, else ''>",
    "part_number": "<from approved_manufacturers list>",
    "lead_time": "<user's answer>",
    "ships_from": "<'United States' if domestic confirmed, else 'TBD'>",
    "domestic_manufacture": "<true/false from user's answer>"
  },
  "pricing": {
    "base_unit_price": "<calculated>",
    "markup_percentage": "<provided or 12.0>",
    "markup_amount": "<calculated>",
    "bid_unit_price": "<calculated>",
    "quantity": "<from solicitation.json>",
    "extended_price": "<calculated>"
  },
  "compliance": {
    "berry_amendment": "<true if required AND domestic confirmed>",
    "buy_american": "<true if required AND domestic confirmed>",
    "domestic_manufacture": "<from user's answer>",
    "sdvosb_certified": true,
    "cmmc_status": "<'Not required' if no cmmc_level, 'Certified' if company has it, 'Self-assessment pending' if gap>",
    "additive_manufacturing_prohibited": "<from section_a.additive_manufacturing_prohibited>",
    "overall_status": "<CLEAR if no issues, WARNING if soft gaps, BLOCKED if hard gaps>"
  },
  "quote_metadata": {
    "quote_date": "<today's date YYYY-MM-DD>",
    "quote_reference": "<company_abbreviation>-<solicitation_number>-<YYYYMMDD>",
    "valid_until": "<user's price validity answer>"
  }
}
```

For the `manufacturer.contact_name` and `manufacturer.contact_email` fields: If `04_vendor_contacts.md` exists in the results directory, read it and find the contact info for the selected manufacturer. Otherwise use defaults.

Run the DOCX generator:

```bash
source .venv/bin/activate
python3 scripts/generate_quote_docx.py "$ARGUMENTS.results_dir/08_quote.docx" <<< '<assembled_json>'
```

**IMPORTANT**: The JSON must be valid. Escape special characters. Use a heredoc with single-quoted delimiter if the JSON contains characters that could be expanded by the shell:

```bash
python3 scripts/generate_quote_docx.py "$ARGUMENTS.results_dir/08_quote.docx" <<'QUOTEJSON'
{ ... }
QUOTEJSON
```

If the script fails, read the error and fix the JSON before retrying.

## Step 5: Present Results

After the DOCX generates, show the user:

- **Quote file**: Path to `08_quote.docx`
- **Quote reference**: [company]-[solicitation_number]-[date]
- **Pricing**:
  - Manufacturer price: $X/unit ([manufacturer name])
  - Markup: Y%
  - Bid price: $X/unit
  - Total: $X (quantity units)
- **Compliance**: Any warnings (CMMC, Berry, etc.)
- **Submission**: Due date and method (DIBBS / email to buyer)
- **Next step**: "Open the DOCX to review, then submit via DIBBS or email to [buyer name] at [buyer email]"
