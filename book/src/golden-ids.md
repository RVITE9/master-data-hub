# Stable golden IDs

Other systems will store the golden ID: the data warehouse, the pricing engine, the credit system. If the ID of a customer changes every time the hub runs, all of them break. So IDs are kept in `registry.golden_ids`, which is never rebuilt, and assigned like this on each run:

1. Each new cluster looks at the IDs its records had in the previous run.
2. It keeps the ID most of its records had. Larger clusters choose first, so when a golden record splits, the larger part keeps the ID.
3. If two old IDs end up in one cluster, one survives and the other is recorded as **merged into** it.
4. A cluster with no previous ID gets a new one. IDs are never reused.

Every merge, split and retirement goes to `registry.id_events`, which is what a downstream system needs to repoint its references. The tests run the pipeline twice and check that every record keeps its ID.
