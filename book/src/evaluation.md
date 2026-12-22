# Measuring match quality

Most MDM projects can't say how good their matching is. They see the duplicates they found, not the ones they missed, and not the wrong merges until a customer complains. This project can, because the generator knows the true entity behind each record.

Two numbers, counted over pairs of records:

- **Precision.** Of the pairs the hub put in the same golden record, how many really are the same entity. A wrong merge is the expensive mistake: two customers share a credit limit, one gets the other's invoices.
- **Recall.** Of the pairs that really are the same entity, how many the hub merged without a steward. A missed duplicate is cheaper, but it is what keeps reports from tying out.

On the current synthetic data:

| Domain | Precision | Recall | Review queue | Real duplicates in the queue |
|---|---:|---:|---:|---:|
| Customer | 100% | 92.8% | 11 pairs | 10 |
| Product | 100% | 100% | 0 pairs | 0 |

These numbers say the rules behave as intended on data whose defects are known. They don't predict performance on a real customer base, where the defects are messier. What carries over is the method: in production, the stewards label a random sample of pairs every month and the same two numbers are calculated on it. When a rule changes, both are compared before and after.

## What is still missed

The missed customer duplicates fall into three groups:

- **Stores that moved.** The old ERP record has the previous address, the newer record the new one, and only the phone agrees. One strong feature against two contradicting ones is not enough to merge or to queue. Lowering the bar would catch them, and would also start merging different businesses that happen to share a number. That trade-off belongs to the domain owner, and this evaluation is what lets them make it with numbers.
- **Too little in common.** An owner's legal name in the ERP and a store in the app that share only a postal code. Merging on that would be a guess.
- **Never compared.** Records that share no blocking key at all, usually an old ERP address with no phone. A wider blocking key would find some of them at the cost of many more comparisons.

A handful more are records where a typo turned an RFC into a different valid-looking RFC. The conflict rule keeps the two copies apart, which is the right behavior: two RFCs need a person to decide.
