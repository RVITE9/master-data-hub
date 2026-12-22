# Owners and stewards

Rules don't maintain themselves. Each domain has two roles, set in `config/domains.yml`:

- **The owner** is accountable. They approve the definitions and the rules, and they decide when a quality problem is serious enough to stop a run. For customers that is Commercial Finance, because the customer master exists first of all to invoice and collect. For products it is Category Management, which owns the PIM.
- **The steward** does the daily work: reviews the queue, records decisions, and raises with each source owner the defects that keep coming back.

Each source also has its own owner. When the ERP sends malformed RFCs, the scorecard sends that to Credit and Collections, not to the data team. MDM can clean data on the way in, but the lasting fix is at the source.

{{#include generated/domains.md}}
