# Running the project

Requires Python 3.11 or later.

```bash
pip install -r requirements.txt
python -m mdh.pipeline          # generates the sources if needed, builds everything, writes reports/
python -m pytest                # rule tests and end-to-end tests
```

Explore the results:

```bash
python explain.py --search "la victoria"      # find golden records by name
python explain.py CUS-000204                  # where each value came from, why records merged
python explain.py --record erp:1001631        # the golden record behind a source record
```

The database is `data/mdh.duckdb`. Useful tables:

| Table | What it holds |
|---|---|
| `mdm.golden_customer`, `mdm.golden_product` | Golden records |
| `mdm.customer_xref`, `mdm.product_xref` | Source record to golden ID |
| `mdm.customer_lineage`, `mdm.product_lineage` | Source and rule of every golden attribute |
| `match.customer_pairs`, `match.product_pairs` | Every compared pair, its score, features and decision |
| `stewardship.customer_queue` | Pairs waiting for a steward |
| `registry.golden_ids`, `registry.id_events` | Stable IDs and their history |
| `audit.dq_results`, `audit.match_quality` | Quality and match results by run |

## Changing a rule

1. Edit the file in `config/`.
2. Run `python -m mdh.pipeline` and compare the new scorecard with the committed one: precision, recall and the size of the review queue.
3. Run `python book/generate.py` so the book shows the new rule.
4. Commit the rule, the scorecard and the book together, so the review shows the change and its effect side by side.

## Building the book

```bash
python book/generate.py
mdbook build book      # https://rust-lang.github.io/mdBook/
```
