# Vendor Outreach Email Template

## To: {{ vendor_email }}
## Subject: RFQ for P/N {{ part_number }} - DLA Solicitation {{ solicitation_number }}

Dear {{ contact_name | default("Sales Team") }},

My name is {{ ceo_name }}, {{ ceo_title | default("CEO") }} of {{ company_name }}, an SBA-certified {{ certifications }} based in {{ company_city }}.

We are preparing a quotation for DLA solicitation **{{ solicitation_number }}** for **{{ quantity }} units** of **{{ item_description }}** (NSN: {{ nsn }}, P/N: {{ part_number }}).

The solicitation is set aside for {{ set_aside_type }}, with a submission deadline of **{{ due_date }}** via DIBBS. Delivery is required within **{{ delivery_days }} days** to {{ delivery_destination }}.

Under **FAR 19.505 (Non-Manufacturer Rule)**, {{ company_name }} is qualified to provide your products as an authorized reseller to the Department of Defense while maintaining small business set-aside eligibility.

We respectfully request the following information:

- **Unit pricing** for {{ quantity }} units of P/N {{ part_number }}
- **Current lead time** and availability
- **Delivery confirmation** — ability to deliver to {{ delivery_destination }} within {{ delivery_days }} days
- **Minimum order quantity** (if applicable)

We look forward to partnering with {{ vendor_name }} on this opportunity. Please feel free to reach out with any questions.

Best regards,

**{{ ceo_name }}, {{ ceo_title | default("CEO") }}**
{{ company_name }}
{{ certifications }}
{{ company_phone }} | {{ company_email }} | {{ company_website }}
{{ company_address }}
