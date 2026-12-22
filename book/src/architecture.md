# Architecture

The hub is a pipeline of layers in one DuckDB database. Each layer has one job, and nothing is thrown away on the way.

```
 sources (CSV extracts, as each system exports them)
   │
 raw            loaded as received, every column as text
   │  map to one shape per domain, clean values, flag what is invalid
 std            std.customer, std.product
   │  block, compare, score, apply conflicts and steward decisions
 match          candidate pairs with their score, decision and evidence
   │  union the matches into clusters
 registry       golden IDs, kept between runs
   │  pick each attribute from the right source
 mdm            golden records, cross-reference, attribute lineage
   │
 stewardship    pairs waiting for a person
 audit          quality results and match quality, kept as history
```

A few properties matter more than the tools:

1. **Rules are configuration.** Everything a data owner would want to approve is in `config/`. The Python applies the rules; it doesn't contain them.
2. **Invalid is flagged, not deleted.** A malformed RFC stays in `std.customer` with `tax_id_valid = false`. It doesn't take part in matching or survivorship, and the quality rules report it back to the system that produced it.
3. **Every decision leaves evidence.** Each compared pair keeps its score and the similarity of every feature. Each golden attribute keeps the record and the rule it came from. `explain.py` reads both.
4. **IDs outlive runs.** The golden layer is rebuilt every time, but the registry that maps source records to golden IDs is not, so downstream systems can rely on `CUS-000204` meaning the same customer tomorrow.
5. **The run is certified or it isn't.** Error-level quality rules block certification; warnings go to the owner of the source system.

## Why this order

Standardization before matching, because most duplicates are only spelling. "Av. Juárez 120" and "AVENIDA JUAREZ 120" are the same street once both are standardized, and no fuzzy comparison needs to guess.

Matching before survivorship, because you can only choose the best value once you know which records describe the same thing.

Stewardship after matching, not instead of it. The rules handle the clear cases, which are most of them, and people spend their time on the pairs where judgment is needed.
