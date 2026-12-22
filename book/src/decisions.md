# Design decisions

The choices that shape the project, and why.

**Rules in configuration, not in code.** The people who own master data are rarely the people who write Python. Keeping match rules, survivorship and quality thresholds in YAML lets an owner read and approve them, lets changes go through review like any other change, and lets the book show the rules exactly as they run.

**Precision before recall.** A wrong merge is far more expensive than a missed one. It mixes invoices and credit between two businesses, and undoing it means unpicking everything that was posted against the merged record. A missed duplicate costs a less tidy report. So the automatic threshold is strict, contradictory evidence keeps pairs apart, and anything in between goes to a person.

**Weighted rules instead of a trained model.** A probabilistic model (Fellegi–Sunter, or a classifier on labeled pairs) can squeeze out more recall. Weighted rules are easier for a domain owner to understand and sign off, and the evaluation shows they are good enough here. The structure doesn't prevent a model later: the pairs table with its features is exactly the training set one would need, and the steward decisions are the labels.

**Missing is not different.** The score averages over the features both records have. The ordering app never has a street, and penalizing that would make every app record look like a stranger.

**Conflicts are hard rules.** Two different valid RFCs are two legal entities, full stop. Clustering refuses those links, even from a steward, because a chain of reasonable-looking matches is the classic way two companies end up merged.

**Groups in survivorship.** An address built from the street of one record and the postal code of another is worse than either. Attributes that belong together are chosen together.

**Stable IDs over clean rebuilds.** Rebuilding everything from scratch is simpler, but it renumbers the golden records and breaks every system that stored an ID. The registry costs a little logic and saves a lot of downstream pain.

**Fix at the source.** The hub cleans what it receives, but the quality rules report each defect to the owner of the system that produced it. An MDM program that only cleans downstream ends up cleaning the same records forever.

**Synthetic data with known truth.** Real customer data can't go in a public repository, and synthetic data has one big advantage: the right answer is known, so match quality can be measured instead of assumed.
