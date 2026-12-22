# Match rules

Matching answers one question for each pair of records: same entity, different entities, or not sure. The rules are in `config/match_rules.yml` and run in four steps.

## 1. Blocking

Comparing every record with every other one doesn't scale and isn't needed. Records are only compared when they share a blocking key: the same valid RFC, email, phone or postal code, or the first letters of the core name in the same state. For 2,532 customer records this produces about 5,800 pairs instead of more than three million.

A blocking key that is too broad costs time. One that is too narrow loses real duplicates that never get compared. The [evaluation](evaluation.md) tells you which is happening.

## 2. Deterministic rules

A shared strong identifier is a match on its own: the same valid RFC for customers, the same valid GTIN for products. The generic RFC never counts, because thousands of unrelated customers share it.

## 3. The scored comparison

For everything else, each feature gives a similarity between 0 and 1:

- **Name.** For two store names, the best of the overall similarity and the share of core words in common, allowing small typos within a word. If the names describe different kinds of business ("Bar La Providencia" and "Cremería La Providencia") the core counts for less. If one side is a person's legal name, the name is not compared at all.
- **Phone, email, postal code.** Equal or not.
- **Street.** Similar spelling, but only if the house numbers are the same.

The score is the weighted average **over the features both records have**. A missing phone is not evidence against a pair; it just isn't evidence. This matters because the ordering app never has a street and the ERP never has an email.

The score alone doesn't merge anything. A pair is merged when the score is high enough, at least two features agree, and there is enough evidence behind it. It goes to the steward queue when the score is in the middle band and the evidence isn't contradictory. Everything else stays apart.

Two examples:

- The ERP has *Laura Vázquez López*, the app has *Tienda El Sol*. The names can't be compared, but the phone and the postal code agree: merged.
- The CRM has *Doña Lupe* in one town and the app has *doña lupe* in another, with nothing else in common: same name, no other evidence, so it goes to a steward.

## 4. Conflicts

Some combinations are never allowed, whatever the score: two different valid RFCs in one golden record, or two different valid GTINs. When clustering would join them, the link is refused and recorded in `match.customer_blocked`. This protects against the chain effect, where A matches B and B matches C and suddenly two companies share a golden record.

Clustering adds the strongest links first (steward decisions, then shared identifiers, then the highest scores), so when a conflict appears it is the weakest link that gets refused.

## Shared contacts

An email or phone used by several differently named businesses says nothing about identity. In the synthetic data, an accountant's email appears on four unrelated clients. Those values are listed in `match.customer_shared_contacts` and left out of blocking and scoring.

## The rules as configured

This section is generated from `config/match_rules.yml`.

{{#include generated/match_rules.md}}
