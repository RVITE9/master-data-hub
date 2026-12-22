# The review queue

Pairs scored in the middle band go to `stewardship.customer_queue` and `reports/review_queue.csv`, strongest first, unless their records already ended up in the same golden record through other links. On the current data the customer queue holds 11 pairs, and 10 of them are real duplicates. A queue where most items are real is a queue people will keep working; one full of obvious non-matches gets ignored.

Typical items:

- A store in the CRM and the owner's legal name in the ERP with the same phone and street, but where the street was typed with a typo.
- A company's legal name and a trade name that share the core name and the postal code, with nothing else to confirm it.
- Two records with the same name and nothing else in common.

## Decisions are kept

The steward records each decision in `config/steward_decisions.yml` with the reason, who decided and when. The pipeline applies them on every run, so a pair decided once never comes back. A `match` decision is still subject to the conflict rules: the steward can't put two different RFCs in one golden record by accident.

In a production setup the decisions would be captured in a stewardship screen rather than a YAML file, but the principle is the same: decisions are data, versioned, with an author and a date.

{{#include generated/decisions.md}}
