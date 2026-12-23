# Master Data Hub

One customer, one product, one record everyone agrees on.

Billing, the CRM and the ordering app each keep their own list of customers, and they never quite match. The ERP knows the legal entity and the RFC, the sales rep typed the store's trade name, the owner signed up on the app with a mobile number. Products have the same problem across the material master, the PIM and a wholesaler's catalog. This project shows how to turn those lists into golden records that Finance, Sales and Supply can all use, and how to keep them right: matching rules an owner can read, survivorship with lineage for every value, stable IDs, a steward queue for the cases rules shouldn't decide, and quality rules that send problems back to the system that caused them.

```
$ python -m mdh.pipeline

customer  2,532 records -> 1,479 golden  precision 100.0%  recall 92.8%  review queue 11
product     160 records ->    66 golden  precision 100.0%  recall 100.0%  review queue 0
quality    10 of 16 rules pass, run certified
  warning erp_customer_rfc_valid: 961 of 1,046 tax_id values are valid
  warning crm_customer_email_present: 746 of 971 records have email
  ...
```

Any golden record can be explained:

```
$ python explain.py CUS-000204

CUS-000204  (3 records from crm, erp, match confidence 0.98)

Golden record
  legal_name    DISTRIBUIDORA LA VICTORIA SA DE CV   erp:1001631     source priority (erp)
  trade_name    Restaurante La Victoria              crm:001A001153  source priority (crm, app)
  tax_id        DLV191101B89                         crm:001A001151  most frequent (1 of 1 records), valid values only
  street        C. Allende 2416                      crm:001A001153  most recent update
  postal_code   37570                                crm:001A001153  same record as the rest of the address
  phone         5587162316                           crm:001A001153  most frequent (3 of 3 records), valid values only

Why they were merged
  crm:001A001153 = erp:1001631  [scored] score 0.98  name 0.95, phone 1.00, street 1.00, postal_code 1.00
  crm:001A001151 = crm:001A001153  [steward: Same restaurant opened twice in the CRM; ...]
```

## How it works

```
 sources: ERP, CRM, ordering app / ERP materials, PIM, wholesaler catalog
   │
 raw → std           one shape per domain, values cleaned, invalid values flagged (never dropped)
   │
 match               blocking → shared identifiers → weighted comparison → conflicts → steward decisions
   │
 registry            golden IDs that stay the same from run to run
   │
 mdm                 golden records, cross-reference, lineage of every attribute
   │
 stewardship, audit  review queue, quality results, match quality
```

1. **Standardization.** Names lose legal suffixes and abbreviations, phones become ten digits, RFCs and barcodes are validated, streets get one spelling per street type, a lost leading zero in a postal code comes back. Reference lists are in `config/standardization.yml`.
2. **Matching.** A shared valid RFC or GTIN is a match on its own. Everything else is scored on name, phone, email, street and postal code, averaging only over what both records have, so a missing phone is not evidence against a pair. The generic RFC, an accountant's email shared by several clients, and two different valid RFCs are handled explicitly. Clear cases merge, unclear ones go to a steward.
3. **Survivorship.** Each attribute comes from the source best placed to know it: legal name from billing, trade name from the CRM, the most recent complete address taken as a whole, product attributes from the PIM. Every value records its source and rule.
4. **Governance.** Each domain has an owner and a steward (`config/domains.yml`). Steward decisions are kept in `config/steward_decisions.yml` and applied on every run. Quality rules separate source warnings, which go to the system owner, from golden-record errors, which block certification.
5. **Measurement.** The synthetic data comes with the true entity behind each record, so precision and recall are measured, not assumed.

The full explanation, including the rules as configured and the design decisions, is in the project book under [`book/`](book/src/SUMMARY.md). The rule chapters are generated from `config/`, so the documentation can't drift from what the pipeline does. The current results are in [`reports/scorecard.md`](reports/scorecard.md) and `reports/dashboard.html`.

DMBOK map: [how this project maps to the DAMA-DMBOK knowledge areas](https://github.com/RVITE9/RVITE9/blob/main/dmbok-alignment.md), next to the other reference project.

## Run it

```bash
pip install -r requirements.txt
python -m mdh.pipeline                      # builds everything and writes reports/
python -m pytest                            # 30 tests
python explain.py --search "la esperanza"   # find golden records
python explain.py CUS-000204                # explain one
```

## Project layout

```
config/       domains and owners, standardization lists, match rules, survivorship, quality rules, steward decisions
mdh/          generator, standardization, matching, survivorship, stewardship, quality, evaluation, reports
explain.py    lineage and match evidence for any golden record
reports/      scorecard, HTML dashboard, review queue
tests/        rule tests and end-to-end tests
book/         project book (mdBook); rule chapters generated from config/
```

## About the data

All data is synthetic and generated by `mdh/generate.py` with a fixed seed. Businesses, people, RFCs, phones, emails and barcodes are invented, and email addresses use reserved example domains. Nothing here comes from any employer or client.
