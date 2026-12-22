# Data quality

The rules in `config/quality_rules.yml` measure two different things.

**Source rules** say how fit each system's records are: how many ERP customers have a valid RFC, how many CRM accounts have an email, how many wholesaler items have a barcode. They are warnings. Failing one doesn't make the golden records wrong; it tells the owner of that source what to fix.

**Golden rules** protect the master data itself: every source record belongs to exactly one golden record, no RFC or GTIN is used by two golden records, every golden customer has a name, every product has a net content. These are errors. If one fails, the run is not certified, and nothing downstream should take that run as the reference.

Results are appended to `audit.dq_results` on every run, so the trend is there for anyone who wants to see whether a source is getting better.

{{#include generated/quality.md}}
