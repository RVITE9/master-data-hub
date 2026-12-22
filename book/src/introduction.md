# Introduction

Ask three systems how many customers the company has and you get three answers. Billing counts legal entities, the CRM counts the accounts the sales reps opened, and the ordering app counts whoever signed up. None of them is wrong. They just don't agree on who is who, and every report that crosses them inherits the disagreement: sales by customer that don't tie to invoicing, credit limits set on a duplicate, a promotion sent twice to the same store.

Master data management is the discipline of fixing that once, in one place. This project is a small but complete version of it, built on synthetic data for a consumer goods distributor in Mexico:

- **Two domains.** Customers from the ERP, the CRM and a B2B ordering app. Products from the ERP material master, the PIM and a wholesaler's catalog.
- **One golden record per real entity**, with a stable ID, a cross-reference to every source record behind it, and the source of every attribute.
- **Rules written down, not buried in code.** Standardization lists, match rules, survivorship, quality rules, owners and steward decisions all live in `config/` and the chapters that describe them are generated from those files.
- **People in the loop where the rules are not sure.** Pairs the rules can't decide go to a review queue, and what the steward decides is kept and applied on every run.
- **Numbers you can check.** Because the data is synthetic, the true entity behind every record is known, so the project can say exactly how often it merged correctly and how many duplicates it missed.

## Who this is for

- **Business and data leaders** deciding what an MDM program needs before buying a platform. Start with [Architecture](architecture.md), [Owners and stewards](ownership.md) and [Design decisions](decisions.md).
- **Data engineers** who want to see how matching and survivorship work in practice. Read the chapters in order.
- **Data owners and stewards**, who will sign off on the rules and work the queue. Go to [Match rules](matching.md) and [The review queue](stewardship.md).

## What is in the repository

| Folder | What it holds |
|---|---|
| `config/` | Domains and owners, standardization lists, match rules, survivorship, quality rules, steward decisions. |
| `mdh/` | Generator, standardization, matching, survivorship, quality, evaluation and reports. |
| `explain.py` | Shows any golden record with the source of each value and the evidence behind each merge. |
| `reports/` | The current scorecard, an HTML dashboard and the review queue. |
| `tests/` | Rule tests and end-to-end tests. |
| `book/` | This book. Rule chapters are generated from `config/`. |

All data is synthetic and generated with a fixed seed. Businesses, people, tax IDs, phones, emails and barcodes are invented.
